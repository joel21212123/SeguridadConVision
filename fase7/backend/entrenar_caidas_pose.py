"""Ensayo de caída visible: YOLO26 pose congelado + clasificador temporal."""
import argparse, hashlib, json, time
from pathlib import Path
from collections import Counter
import numpy as np

def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def resumen_temporal(observaciones):
    """Columnas: centro Y, h, w/h, inclinación, visibilidad; unidades normalizadas."""
    a=np.array(observaciones,dtype=float)
    if a.ndim!=2 or a.shape[1]!=5 or len(a)<4 or not np.isfinite(a).all():
        return None
    inicio=a[:max(1,len(a)//4)]
    fin=a[-max(1,len(a)//4):]
    return np.concatenate((a.mean(0),a.std(0),a.min(0),a.max(0),
        fin.mean(0)-inicio.mean(0),np.abs(np.diff(a,axis=0)).max(0))).astype('float32')

def medida(box,kpts,shape):
    h,w=shape[:2]
    x1,y1,x2,y2=map(float,box)
    if y2<=y1 or x2<=x1:return None
    # hombros y caderas: si no se ven, no se inventa la orientación del torso.
    if kpts.shape!=(17,3) or min(kpts[[5,6,11,12],2])<.25:return None
    hombros=kpts[[5,6],:2].mean(0);caderas=kpts[[11,12],:2].mean(0)
    dx,dy=abs(hombros-caderas)
    inclinacion=np.arctan2(dx,dy+1e-6)/(np.pi/2)
    return [(y1+y2)/(2*h),(y2-y1)/h,(x2-x1)/max(y2-y1,1),
            inclinacion,float(kpts[:,2].mean())]

def metricas(y,p):
    y=np.asarray(y);p=np.asarray(p,dtype=bool)
    tp=int(((y==1)&p).sum());fp=int(((y==0)&p).sum())
    tn=int(((y==0)&~p).sum());fn=int(((y==1)&~p).sum())
    recall=tp/max(tp+fn,1);spec=tn/max(tn+fp,1)
    return dict(TP=tp,FP=fp,TN=tn,FN=fn,precision=tp/max(tp+fp,1),
        recall=recall,especificidad=spec,balanced_accuracy=(recall+spec)/2,
        f1=2*tp/max(2*tp+fp+fn,1))

def elegir_umbral(y,scores):
    opciones=[]
    for t in np.linspace(.05,.95,37):
        m=metricas(y,np.isfinite(scores)&(scores>=t))
        # Priorizar omisiones; si no existe mínimo, señalar incumplimiento.
        opciones.append(((m['recall']>=.875,m['balanced_accuracy'] if m['recall']>=.875 else m['recall'],
                          -m['FP'],-abs(t-.5)),float(t),m))
    return max(opciones,key=lambda x:x[0])[1:]

def iou(b,c):
    x1,y1=np.maximum(b[:2],c[:2]);x2,y2=np.minimum(b[2:],c[2:])
    inter=max(x2-x1,0)*max(y2-y1,0)
    area=lambda a:max(a[2]-a[0],0)*max(a[3]-a[1],0)
    return inter/max(area(b)+area(c)-inter,1e-8)

def extraer(video,model,device,cuadros=24):
    import cv2
    cap=cv2.VideoCapture(str(video))
    total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not cap.isOpened() or total<4:cap.release();raise ValueError(f'Video inválido: {video.name}')
    indices=set(np.linspace(0,total-1,min(total,cuadros)).round().astype(int))
    obs=[];prev=None
    try:
        for i in range(total):
            ok,frame=cap.read()
            if not ok:break
            if i not in indices:continue
            result=model.predict(frame,imgsz=640,device=device,conf=.25,verbose=False)[0]
            if result.boxes is None or result.keypoints is None or not len(result.boxes):continue
            boxes=result.boxes.xyxy.cpu().numpy()
            kp=result.keypoints.data.cpu().numpy()
            if kp.shape[-1]!=3:continue
            areas=(boxes[:,2]-boxes[:,0])*(boxes[:,3]-boxes[:,1])
            if prev is None:pos=int(np.argmax(areas))
            else:
                overlaps=np.array([iou(b,prev) for b in boxes])
                pos=int(overlaps.argmax())
                if overlaps[pos]<.1:continue # no saltar a otra persona
            m=medida(boxes[pos],kp[pos],frame.shape)
            if m is not None:obs.append(m);prev=boxes[pos]
    finally:cap.release()
    coverage=len(obs)/len(indices)
    return (resumen_temporal(obs) if coverage>=.5 else None),coverage

def guardar_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    t=path.with_suffix('.tmp')
    t.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
    t.replace(path)

def ejecutar(dataset,cache,salida):
    import torch, ultralytics, sklearn, joblib
    from ultralytics import YOLO
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    from preparar_videos_nube import verificar_dataset
    start=time.perf_counter()
    manifest=verificar_dataset(dataset);filas=manifest['videos']
    grupos={}
    for f in filas:
        if grupos.setdefault(f['grupo'],f['split'])!=f['split']:raise ValueError('Fuga por participante')
    device=0 if torch.cuda.is_available() else 'cpu'
    model=YOLO('yolo26n-pose.pt')
    weights=Path(model.ckpt_path)
    if not weights.is_file():raise FileNotFoundError('No se puede identificar el archivo de pesos de YOLO26')
    firma=hashlib.sha256((digest(dataset/'manifest.json')+digest(weights)+ultralytics.__version__+'|pose-v1-24|'+str(device)).encode()).hexdigest()
    if cache.exists():
        data=json.loads(cache.read_text())
        if data['firma']!=firma:raise ValueError('Caché incompatible; cambie nombre, no sobrescriba')
    else:data={'firma':firma,'clips':{}}
    for idx,f in enumerate(filas,1):
        key=f['archivo']
        if key not in data['clips']:
            v,c=extraer(dataset/key,model,device)
            data['clips'][key]={'rasgos':v.tolist() if v is not None else None,'cobertura':c}
            guardar_json(cache,data)
        print(f'Caídas: {idx}/{len(filas)}',flush=True)
    y=np.array([f['clase'] for f in filas])
    x=np.array([data['clips'][f['archivo']]['rasgos'] or [np.nan]*30 for f in filas])
    valid=np.isfinite(x).all(axis=1)
    ids={s:np.array([f['split']==s for f in filas]) for s in ('train','val','test')}
    train=ids['train']&valid
    if set(y[train])!={0,1}:raise ValueError('No hay poses suficientes de ambas clases en train')
    pipeline=make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=1000,random_state=2026))
    pipeline.fit(x[train],y[train])
    scores=np.full(len(y),np.nan);scores[valid]=pipeline.predict_proba(x[valid])[:,1]
    t,m=elegir_umbral(y[ids['val']],scores[ids['val']])
    pred=valid&(scores>=t)
    resultados={s:{**metricas(y[i],pred[i]),'sin_pose_suficiente':int((i&~valid).sum()),'n':int(i.sum())} for s,i in ids.items()}
    salida.mkdir(parents=True,exist_ok=False)
    joblib.dump({'pipeline':pipeline,'umbral':t,'modelo_pose':'yolo26n-pose.pt','sha256_pose':digest(weights)},salida/'candidato_caidas.joblib')
    informe={'estado':'experimental_no_integrar','tarea':'caída visible (no diagnóstico clínico)',
        'modelo':'YOLO26n-pose + regresión logística','umbral':t,'minimo_recall_val_cumplido':m['recall']>=.875,
        'metricas':resultados,'particiones_sujeto':grupos,'sha256_manifest':digest(dataset/'manifest.json'),
        'sha256_pose':digest(weights),'versiones':{'torch':torch.__version__,'ultralytics':ultralytics.__version__,'sklearn':sklearn.__version__},
        'dispositivo':str(device),'segundos':time.perf_counter()-start,
        'limitaciones':['Cuatro adultos; un sujeto de prueba y uno de validación.','Sin pose suficiente se contabiliza como no alarma, también se informa cobertura.',
                        'No identifica infarto, muerte ni accidentes infantiles.','Clips completos; no mide detección continua, tiempo de alarma ni generalización clínica.']}
    guardar_json(salida/'informe_caidas.json',informe)
    guardar_json(salida/'predicciones_caidas.json',[dict(archivo=f['archivo'],split=f['split'],clase=int(y[i]),score=float(scores[i]) if valid[i] else None,pred=int(pred[i]),cobertura=data['clips'][f['archivo']]['cobertura']) for i,f in enumerate(filas)])
    print(json.dumps(informe,indent=2,ensure_ascii=False),flush=True)
    return informe

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dataset',type=Path);p.add_argument('cache',type=Path);p.add_argument('salida',type=Path)
    a=p.parse_args();ejecutar(a.dataset,a.cache,a.salida)
