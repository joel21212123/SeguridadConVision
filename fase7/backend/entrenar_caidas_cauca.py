"""Fall V2: temporal person-box geometry + optional pose. Experimental, no medical diagnosis."""
import argparse, hashlib, json, time, zipfile, tempfile, shutil
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import numpy as np
from entrenar_caidas_pose import digest, metricas, elegir_umbral, iou, guardar_json

SAMPLES=32
FEATURES=40

def resumen_box(rows,pose):
    """Rows: (sample_index, cy, height, width/height, bottom, width).
    Pose rows: (sample_index, torso tilt, mean confidence). No fabricated keypoints."""
    if len(rows)<max(8,SAMPLES//2):return None
    a=np.asarray(rows,float); b=a[:,1:]
    if not np.isfinite(a).all():return None
    k=max(1,len(b)//4)
    # Differences use the elapsed sampled index so skipped frames are not consecutive.
    change=np.abs(np.diff(b,axis=0))/np.maximum(np.diff(a[:,0])[:,None],1)
    g=np.concatenate([b.mean(0),b.std(0),b.min(0),b.max(0),b[-k:].mean(0)-b[:k].mean(0),change.max(0)])
    p=np.asarray(pose,float)
    if len(p):
        vals=p[:,1:]
        q=np.concatenate([vals.mean(0),vals.std(0),vals.max(0),vals[-1]-vals[0]])
    else:q=np.zeros(8)
    return np.concatenate([g,q,[len(rows)/SAMPLES,len(pose)/SAMPLES]]).astype('float32')

def seleccionar(boxes,conf,prev,shape,gap):
    h,w=shape[:2]; wh=np.maximum(boxes[:,2:]-boxes[:,:2],0)
    area=wh[:,0]*wh[:,1]; valid=(area>0)&(conf>=.15)
    if not valid.any():return None
    centers=(boxes[:,:2]+boxes[:,2:])/2
    if prev is None or gap>=3:
        score=area*conf;score[~valid]=-1
    else:
        center=(prev[:2]+prev[2:])/2
        distance=np.linalg.norm((centers-center)/np.array([w,h]),axis=1)
        overlaps=np.array([iou(b,prev) for b in boxes])
        valid&=(overlaps>=.07)|(distance<=.18)
        if not valid.any():return None
        score=.55*overlaps+.35*(1-np.minimum(distance/.25,1))+.1*conf;score[~valid]=-1
    return int(np.argmax(score))

def extraer(video,model,device):
    import cv2
    cap=cv2.VideoCapture(str(video))
    total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not cap.isOpened() or total<SAMPLES:cap.release();raise ValueError(f'Video demasiado corto/no legible: {video.name}')
    indices=list(np.linspace(0,total-1,SAMPLES).round().astype(int));wanted=set(indices);frames=[]
    try:
        for i in range(total):
            ok,f=cap.read()
            if not ok:break
            if i in wanted:frames.append(f)
    finally:cap.release()
    if len(frames)!=SAMPLES:raise ValueError(f'Extracción incompleta: {video.name}, {len(frames)}')
    rows=[];pose=[];prev=None;gap=0;restarts=0
    for j in range(0,SAMPLES,8):
        chunk=frames[j:j+8]
        detections=model.predict(chunk,imgsz=640,device=device,conf=.15,verbose=False)
        if len(detections)!=len(chunk):raise ValueError('Inferencia incompleta')
        for i,result in enumerate(detections,j):
            frame=frames[i];h,w=frame.shape[:2]
            if result.boxes is None or not len(result.boxes):gap+=1;continue
            b=result.boxes.xyxy.cpu().numpy();c=result.boxes.conf.cpu().numpy()
            pos=seleccionar(b,c,prev,frame.shape,gap)
            if pos is None:gap+=1;continue
            if prev is not None and gap>=3:restarts+=1
            # Update the visual track even if pose is unavailable: avoids stale box in a fall.
            prev=b[pos];gap=0
            x1,y1,x2,y2=map(float,prev);hh=y2-y1;ww=x2-x1
            if hh<=0 or ww<=0:continue
            rows.append((i,(y1+y2)/(2*h),hh/h,min(ww/max(hh,1),5.),y2/h,ww/w))
            if result.keypoints is None:continue
            kp=result.keypoints.data.cpu().numpy()
            if len(kp)<=pos or kp[pos].shape!=(17,3):continue
            a=kp[pos]
            if min(a[[5,6,11,12],2])<.25:continue
            shoulders=a[[5,6],:2].mean(0);hips=a[[11,12],:2].mean(0)
            dx,dy=abs(shoulders-hips);angle=np.arctan2(dx,dy+1e-6)/(np.pi/2)
            pose.append((i,float(angle),float(a[:,2].mean())))
    v=resumen_box(rows,pose)
    return {'features':v.tolist() if v is not None else None,'cobertura_caja':len(rows)/SAMPLES,'cobertura_pose':len(pose)/SAMPLES,'reasociaciones':restarts}

def validate(root):
    m=json.loads((root/'manifest.json').read_text());rows=m['videos']
    groups={}
    if len(rows)!=100 or len({r['sha256'] for r in rows})!=100:raise ValueError('Dataset incompleto o duplicado')
    for r in rows:
        p=(root/r['archivo']).resolve()
        if root.resolve() not in p.parents or digest(p)!=r['sha256']:raise ValueError('Hash incorrecto')
        if groups.setdefault(r['grupo'],r['split'])!=r['split']:raise ValueError('Fuga por sujeto')
    actual=Counter((r['split'],r['clase']) for r in rows)
    if actual!={('train',0):30,('train',1):30,('val',0):10,('val',1):10,('test',0):10,('test',1):10}:raise ValueError('Conteos inesperados')
    return rows,groups

def unpack(archive,cache,expected):
    if digest(archive)!=expected:raise ValueError('SHA256 paquete distinto')
    if cache.exists():return cache
    cache.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache.parent) as td:
        tmp=Path(td)/'data';tmp.mkdir()
        with zipfile.ZipFile(archive) as z:
            seen=set();size=0;root=tmp.resolve()
            for item in z.infolist():
                p=(root/item.filename).resolve();size+=item.file_size
                if root not in p.parents or item.filename in seen or size>400_000_000 or (item.external_attr>>16)&0o170000==0o120000:raise ValueError('ZIP no permitido')
                seen.add(item.filename)
            if z.testzip() is not None:raise ValueError('ZIP corrupto')
            z.extractall(root)
        validate(tmp);tmp.rename(cache)
    return cache

def run(archive,drive,expected):
    import torch,ultralytics,sklearn,joblib
    from ultralytics import YOLO
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    start=time.perf_counter();root=unpack(archive,Path('/content/scv_caucafall_v2'),expected);rows,groups=validate(root)
    device=0 if torch.cuda.is_available() else 'cpu'
    model=YOLO('yolo26n-pose.pt');weights=Path(model.ckpt_path)
    signature=hashlib.sha256((digest(root/'manifest.json')+digest(weights)+ultralytics.__version__+'|cauca-box-pose-v2-32|'+str(device)).encode()).hexdigest()
    cache=drive/'cache'/f'cauca_pose_v2_{signature[:12]}.json'
    data=json.loads(cache.read_text()) if cache.exists() else {'firma':signature,'clips':{}}
    if data['firma']!=signature:raise ValueError('Caché alterada')
    for i,r in enumerate(rows,1):
        key=r['archivo']
        if key not in data['clips']:
            data['clips'][key]=extraer(root/key,model,device);guardar_json(cache,data)
        print(f'Caídas CAUCAFall {i}/{len(rows)} · cobertura caja={data["clips"][key]["cobertura_caja"]:.2f}',flush=True)
    x=np.asarray([data['clips'][r['archivo']]['features'] or [np.nan]*FEATURES for r in rows],float);y=np.asarray([r['clase'] for r in rows])
    if x.shape!=(len(rows),FEATURES):raise ValueError('Dimensión del extractor')
    valid=np.isfinite(x).all(axis=1)
    ids={s:np.asarray([r['split']==s for r in rows]) for s in ['train','val','test']}
    fit=ids['train']&valid
    if set(y[fit])!={0,1}:raise ValueError('No hay cobertura suficiente de ambas clases train')
    candidates={'regresion_logistica':make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=1000,random_state=2026)),
                'random_forest':RandomForestClassifier(n_estimators=150,max_depth=5,min_samples_leaf=3,class_weight='balanced',random_state=2026,n_jobs=1)}
    val_results={};choices=[]
    for name,est in candidates.items():
        est.fit(x[fit],y[fit])
        sv=np.full(len(rows),np.nan);iv=ids['val']&valid;sv[iv]=est.predict_proba(x[iv])[:,1]
        t,m=elegir_umbral(y[ids['val']],sv[ids['val']])
        val_results[name]={'umbral':t,'metricas':m}
        choices.append(((m['recall']>=.875,m['balanced_accuracy'] if m['recall']>=.875 else m['recall'],-m['FP'],name=='regresion_logistica'),name,t))
    _,name,t=max(choices,key=lambda e:e[0])
    run_id=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f');out=drive/'resultados_caidas_cauca'/run_id
    out.mkdir(parents=True,exist_ok=False)
    guardar_json(out/'seleccion_validacion.json',{'candidatos':val_results,'elegido':name,'umbral':t})
    est=candidates[name];scores=np.full(len(rows),np.nan);scores[valid]=est.predict_proba(x[valid])[:,1]
    pred=valid&(scores>=t)
    metrics={s:{**metricas(y[i],pred[i]),'sin_cobertura_caja':int((i&~valid).sum()),'n':int(i.sum())} for s,i in ids.items()}
    by_subject={g:metricas(y[np.array([r['grupo']==g for r in rows])],pred[np.array([r['grupo']==g for r in rows])]) for g in groups if groups[g]=='test'}
    by_action={a:{'n':sum(r['actividad']==a and r['split']=='test' for r in rows),'alarmas':sum(bool(pred[i]) for i,r in enumerate(rows) if r['actividad']==a and r['split']=='test')} for a in sorted({r['actividad'] for r in rows})}
    joblib.dump({'modelo':est,'umbral':t,'modelo_pose':'yolo26n-pose.pt','sha256_pose':digest(weights),'extractor':'cauca-box-pose-v2-32'},out/'candidato_caidas_v2.joblib')
    report=dict(estado='experimental_no_integrar',dataset='CAUCAFall v5',modelo=name,umbral=t,validacion_candidatos=val_results,
      minimo_recall_val_cumplido=metrics['val']['recall']>=.875,metricas=metrics,test_por_sujeto=by_subject,test_por_actividad=by_action,
      cobertura={s:{k:float(np.mean([data['clips'][r['archivo']][k] for r in rows if r['split']==s])) for k in ['cobertura_caja','cobertura_pose']} for s in ids},
      particiones_sujeto=groups,manifest_sha256=digest(root/'manifest.json'),sha256_pose=digest(weights),
      versiones=dict(torch=torch.__version__,ultralytics=ultralytics.__version__,sklearn=sklearn.__version__),dispositivo=str(device),segundos=time.perf_counter()-start,
      limitaciones=['Caídas simuladas, no diagnóstico ni confirmación de lesión.','Dos sujetos de test, actividades por clip; no mide latencia de alerta ni falsas alarmas por hora.','Caja como respaldo de pose; sin cobertura suficiente se cuenta como no alarma, no situación segura.','Reasociación del seguimiento puede elegir otra persona; no identifica personas.'])
    guardar_json(out/'informe_caidas_cauca.json',report)
    guardar_json(out/'predicciones_caidas_cauca.json',[dict(archivo=r['archivo'],actividad=r['actividad'],split=r['split'],clase=int(y[i]),pred=bool(pred[i]),score=float(scores[i]) if valid[i] else None,**{k:data['clips'][r['archivo']][k] for k in ['cobertura_caja','cobertura_pose','reasociaciones']}) for i,r in enumerate(rows)])
    print(json.dumps(report,indent=2,ensure_ascii=False),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('drive',type=Path);p.add_argument('sha256');a=p.parse_args();run(a.archive,a.drive,a.sha256)
