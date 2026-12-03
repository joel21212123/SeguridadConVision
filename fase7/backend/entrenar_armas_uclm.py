"""YOLO26 pilot over frames from staged real recordings; subject-disjoint split."""
import argparse,hashlib,json,time,zipfile
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime,timezone

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metrics(rows,threshold):
 tp=fp=tn=fn=0
 for r in rows:
  positive=r['arma'];alarm=r['score']>=threshold
  if positive and alarm:tp+=1
  elif positive:fn+=1
  elif alarm:fp+=1
  else:tn+=1
 return dict(VP=tp,VN=tn,FP=fp,FN=fn,precision=tp/max(tp+fp,1),recall=tp/max(tp+fn,1),especificidad=tn/max(tn+fp,1),f1=2*tp/max(2*tp+fp+fn,1))
def choose_threshold(rows):
 # Predeclared validation target; test is never read by this function.
 candidates=[]
 for t in (i/100 for i in range(5,96,5)):
  m=metrics(rows,t)
  candidates.append((t,m))
 passing=[x for x in candidates if x[1]['recall']>=.875]
 if passing: t,m=max(passing,key=lambda x:(x[1]['especificidad'],x[1]['recall'],x[0]))
 else:t,m=max(candidates,key=lambda x:(x[1]['recall'],x[1]['especificidad'],x[0]))
 return t,m,bool(passing),candidates
def validate(root):
 rows=json.loads((root/'manifest_armas.json').read_text());subjects=defaultdict(set);videos=defaultdict(set);seen=set()
 for r in rows:
  for key,khash in [('archivo','sha256'),('etiqueta','sha256_label')]:
   p=(root/r[key]).resolve()
   if root.resolve() not in p.parents or sha(p)!=r[khash]:raise ValueError('Integridad de dataset')
  if r['sha256'] in seen:raise ValueError('Duplicado exacto')
  seen.add(r['sha256']);subjects[r['subject']].add(r['split']);videos[r['video']].add(r['split'])
 if any(len(v)!=1 for v in [*subjects.values(),*videos.values()]):raise ValueError('Fuga de sujeto o grabación')
 if set(subjects)!=set(['V1','V2','V3','V4']):raise ValueError('Particiones incompletas')
 return rows

def extract_zip(archive,root):
 root=root.resolve()
 with zipfile.ZipFile(archive) as z:
  total=0;seen=set()
  for m in z.infolist():
   p=(root/m.filename).resolve();total+=m.file_size
   if root not in p.parents or m.filename in seen or total>250_000_000 or (m.external_attr>>16)&0o170000==0o120000:raise ValueError('ZIP fuera de límites')
   seen.add(m.filename)
  if z.testzip() is not None:raise ValueError('ZIP corrupto')
  z.extractall(root)
def run(archive,drive,expected_hash,epochs=None):
 import torch,ultralytics
 from ultralytics import YOLO
 if sha(archive)!=expected_hash:raise ValueError('SHA256 de paquete incorrecto')
 cache=Path('/content/scv_uclm_v1')
 if not cache.exists():
  cache.mkdir(parents=True);extract_zip(archive,cache)
 rows=validate(cache)
 # Absolute path, rebuilt after extraction.
 (cache/'data.yaml').write_text(json.dumps({'path':str(cache.resolve()),'train':'images/train','val':'images/val','test':'images/test','names':{0:'arma_de_fuego_visible'}},indent=2))
 device=0 if torch.cuda.is_available() else 'cpu'
 epochs=epochs or (20 if device==0 else 15)
 stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
 project=drive/'resultados_armas_reales';project.mkdir(exist_ok=True);name=stamp;out=project/name
 start=time.perf_counter()
 print(f'Entrenando {epochs} épocas en {device}; {len(rows)} cuadros, {len(set(r["video"] for r in rows))} grabaciones; salida {out}',flush=True)
 model=YOLO('yolo26n.pt');base=sha(Path(model.ckpt_path))
 model.train(data=str(cache/'data.yaml'),epochs=epochs,imgsz=640,batch=8 if device==0 else 4,workers=2,
  device=device,seed=2026,deterministic=True,project=str(project),name=name,exist_ok=False,save=True,save_period=5,plots=True,patience=8)
 best=out/'weights'/'best.pt';model=YOLO(best)

 def scores(split):
  result=[]
  selection=[r for r in rows if r['split']==split]
  # One batch avoids repeatedly initializing the predictor.
  stream=model.predict([str(cache/r['archivo']) for r in selection],imgsz=640,conf=.001,device=device,verbose=False,stream=True)
  for r,p in zip(selection,stream):
   b=p.boxes;score=float(b.conf.max()) if b is not None and len(b) else 0.
   result.append({k:r[k] for k in ['archivo','arma','video','subject','category','split']}|{'score':score})
  if len(result)!=len(selection):raise RuntimeError('Inferencia incompleta')
  return result
 val=scores('val')
 threshold,vm,passing,curve=choose_threshold(val)
 # Persist the threshold before examining test.
 (out/'calibracion.json').write_text(json.dumps(dict(umbral=threshold,metricas=vm,cumple_recall=passing,curva=curve),indent=2))
 test=scores('test')
 maps=model.val(data=str(cache/'data.yaml'),split='test',imgsz=640,batch=4,device=device,plots=True,project=str(out),name='evaluacion_test',exist_ok=False)
 def clip_scores(frames):
  grouped=defaultdict(list)
  for r in frames:grouped[r['video']].append(r)
  return [dict(video=k,subject=g[0]['subject'],category=g[0]['category'],arma=any(x['arma'] for x in g),score=max(x['score'] for x in g),n=len(g)) for k,g in grouped.items()]
 clips=clip_scores(test)
 per_category={c:metrics([r for r in test if r['category']==c],threshold) for c in sorted({r['category'] for r in test})}
 per_subject={s:metrics([r for r in test if r['subject']==s],threshold) for s in sorted({r['subject'] for r in test})}
 report=dict(estado='experimental_no_integrar',modelo='YOLO26n',fuente='10.17632/bbzpxhd22j.2',version=ultralytics.__version__,dispositivo=str(device),epocas=epochs,
  pesos_base_sha256=base,pesos_best_sha256=sha(best),manifest_sha256=sha(cache/'manifest_armas.json'),segundos=time.perf_counter()-start,
  umbral=threshold,validacion=vm,minimo_recall_val_cumplido=passing,test_cuadros=metrics(test,threshold),test_grabaciones_muestreadas=metrics(clips,threshold),
  test_por_categoria=per_category,test_por_sujeto=per_subject,mAP50=float(maps.box.map50),mAP50_95=float(maps.box.map),
  limitaciones=['Grabaciones actuadas; no son delitos reales.','Solo V1 en train, V3 en val y V2/V4 en test; val no contiene pistolas porque el corpus no dispone de pistolas de V3/V4.','Todos los clips elegidos tienen etiqueta de luz alta; no representa CCTV nocturno.','Cuatro cuadros seleccionados por grabación, no video continuo; no estima falsas alarmas/hora.','Licencia CC BY-NC 3.0: investigación no comercial.'])
 (out/'informe_armas_uclm.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
 (out/'predicciones_armas_uclm.json').write_text(json.dumps({'val':val,'test':test,'test_grabaciones':clips},indent=2))
 print(json.dumps(report,indent=2,ensure_ascii=False),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('drive',type=Path);p.add_argument('sha256');p.add_argument('--epochs',type=int);a=p.parse_args();run(a.archive,a.drive,a.sha256,a.epochs)
