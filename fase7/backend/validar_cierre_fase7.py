"""Validation/replay only. Frozen models, no threshold selection on previously viewed tests."""
import argparse,json,time,hashlib,zipfile,tempfile,shutil,math
from pathlib import Path
from collections import Counter
from fractions import Fraction
from datetime import datetime,timezone
import numpy as np
from entrenar_caidas_cauca import resumen_box,seleccionar,SAMPLES
from entrenar_caidas_pose import digest,guardar_json,metricas

MODEL_FALL='resultados_caidas_cauca/20261202_201939_206285/candidato_caidas_v2.joblib'
MODEL_FALL_HASH='9a8e61b523c4d6c5f05dfb905e9af53abea804d8a0169dbb2e94a4a2028f4f56'
MODEL_POSE_HASH='eb3bb8268828aeaf515cec23a4bfafd793944a86fe9af94ba7823609c14522a9'
MODEL_AUDIO='resultados_seguridad_integral/20261202_130615_126292/audio/candidato_audio.joblib'
MODEL_AUDIO_HASH='a4d2448519a1de57bc62221d6a8254d95f7711b8b5a4dae67c14441fc5eb932f'
MODEL_WEAPON='resultados_armas_reales/20261202_134124_307035/weights/best.pt'
MODEL_WEAPON_HASH='cc40dc69b6c9363ddfda6f74fe9403ac3867f910fd42cd6e727931b1ce0f9b61'
CAUCA_HASH='6f2d61d4c36e0999263ea403e54d5c8d012ec8adfa52ae869d59458f9c1c5cf9'
GMDCSA_HASH='c17a2b1a1f04e4e364cd4b21296ba2c54ce04273e87f3caead4820069362937a'
GMDCSA_PARTS=[('gmdcsa_v1.part00','a7b4ff92a76539462c6638704d6af4fb1801b8e7044dd77ec5143593af9db14c'),('gmdcsa_v1.part01','104278557c62c0cf323f3b06b2f1d96d6f6170bc3eb7e24a5a275ad3d60aaf14')]
SESA_HASH='fdc368afb948052933c6a4cb45449ef19dce6bae43aac929111a4daba5d653ec'

def check(p,h):
 if not p.is_file() or digest(p)!=h:raise ValueError(f'Hash incorrecto: {p.name}')
 return p
def assemble(drive,cache,parts,expected,name):
 out=cache/name
 if out.exists():return check(out,expected)
 temp=out.with_suffix('.partial')
 try:
  with temp.open('wb') as dst:
   for fn,h in parts:
    with check(drive/fn,h).open('rb') as src:shutil.copyfileobj(src,dst)
  check(temp,expected).replace(out)
 finally:temp.unlink(missing_ok=True)
 return out
def unzip(archive,expected,cache):
 check(archive,expected)
 if cache.exists():return cache
 with tempfile.TemporaryDirectory(dir=cache.parent) as t:
  dst=Path(t)/'data';dst.mkdir();root=dst.resolve();seen=set();size=0
  with zipfile.ZipFile(archive) as z:
   for item in z.infolist():
    p=(root/item.filename).resolve();size+=item.file_size
    if root not in p.parents or item.filename in seen or size>600_000_000 or (item.external_attr>>16)&0o170000==0o120000:raise ValueError('ZIP no permitido')
    seen.add(item.filename)
   if z.testzip():raise ValueError('ZIP corrupto')
   z.extractall(dst)
  dst.rename(cache)
 return cache
def rows_verified(root,manifest_hash=None):
 p=root/'manifest.json'
 if manifest_hash:check(p,manifest_hash)
 rows=json.loads(p.read_text())['videos']
 seen=set()
 for r in rows:
  f=(root/r['archivo']).resolve()
  if root.resolve() not in f.parents or f in seen:raise ValueError('Ruta inválida')
  seen.add(f);check(f,r['sha256'])
  if r.get('etiqueta'):check(root/r['etiqueta'],r['sha256_etiqueta'])
 return rows
def spans(n,win,step):
 if min(n,win,step)<=0:raise ValueError('Parámetros inválidos')
 if n<=win:return [(0,n)]
 starts=list(range(0,n-win+1,step))
 if starts[-1]!=n-win:starts.append(n-win)
 return [(s,s+win) for s in starts]
def sample32(a,b):
 if b-a<SAMPLES:return None
 return list(np.linspace(a,b-1,SAMPLES).round().astype(int))
def episodes(times,flags,gap):
 events=[]
 for t,flag in zip(times,flags):
  if not flag:continue
  if events and t-events[-1][1]<=gap:events[-1][1]=float(t)
  else:events.append([float(t),float(t)])
 return events
def persistence(flags,n=2):
 count=0;out=[]
 for f in flags:
  count=count+1 if f else 0;out.append(count>=n)
 return out

def read_predictions(video,indices,model,device,conf):
 import cv2
 cap=cv2.VideoCapture(str(video));n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));fps=float(cap.get(cv2.CAP_PROP_FPS))
 if not cap.isOpened() or n<=0 or fps<=0:cap.release();raise ValueError('Video inválido')
 wanted=set(indices);pred={};batch=[];positions=[]
 def flush():
  if not batch:return
  results=model.predict(batch,imgsz=640,device=device,conf=conf,verbose=False)
  if len(results)!=len(batch):raise ValueError('Inferencia incompleta')
  for i,r,f in zip(positions,results,batch):
   if r.boxes is not None and len(r.boxes):
    b=r.boxes.xyxy.cpu().numpy();c=r.boxes.conf.cpu().numpy()
   else:b=np.empty((0,4));c=np.empty(0)
   kp=r.keypoints.data.cpu().numpy() if getattr(r,"keypoints",None) is not None else None
   pred[i]=(b,c,kp,f.shape)
  batch.clear();positions.clear()
 try:
  for i in range(n):
   ok,f=cap.read()
   if not ok:break
   if i not in wanted:continue
   batch.append(f);positions.append(i)
   if len(batch)==8:flush()
  flush()
 finally:cap.release()
 if set(pred)!=wanted:raise ValueError(f'Extracción incompleta {video.name}: {len(pred)}/{len(wanted)}')
 return pred

def fall_features(pred,indices):
 rows=[];pose=[];prev=None;gap=0
 for i,frame in enumerate(indices):
  b,c,kp,shape=pred[frame];h,w=shape[:2]
  if not len(b):gap+=1;continue
  pos=seleccionar(b,c,prev,shape,gap)
  if pos is None:gap+=1;continue
  prev=b[pos];gap=0;x1,y1,x2,y2=map(float,prev);hh=y2-y1;ww=x2-x1
  if min(hh,ww)<=0:continue
  rows.append((i,(y1+y2)/(2*h),hh/h,min(ww/max(hh,1),5.),y2/h,ww/w))
  if kp is None or len(kp)<=pos or kp[pos].shape!=(17,3):continue
  a=kp[pos]
  if min(a[[5,6,11,12],2])<.25:continue
  sh=a[[5,6],:2].mean(0);hip=a[[11,12],:2].mean(0);dx,dy=abs(sh-hip)
  pose.append((i,float(np.arctan2(dx,dy+1e-6)/(np.pi/2)),float(a[:,2].mean())))
 return resumen_box(rows,pose),len(rows)/SAMPLES

def score_model(model,features):
 return None if features is None else float(model.predict_proba(np.asarray(features).reshape(1,-1))[0,1])
def clip_metrics(rows,key):
 return metricas([r['clase'] for r in rows],[r[key] for r in rows])
def negative_rate(rows,episode_key):
 s=sum(r['duracion_s'] for r in rows if not r['clase']);n=sum(len(r[episode_key]) for r in rows if not r['clase'])
 return dict(episodios=n,exposicion_negativa_s=s,extrapolacion_episodios_hora=n*3600/s if s else None)

def evaluate_fall(drive,cache,out,device):
 import joblib
 from ultralytics import YOLO
 data=joblib.load(check(drive/MODEL_FALL,MODEL_FALL_HASH));model=data['modelo'];threshold=float(data['umbral'])
 if threshold!=.9 or data['extractor']!='cauca-box-pose-v2-32':raise ValueError('Candidato distinto')
 pose=YOLO('yolo26n-pose.pt')
 check(Path(pose.ckpt_path),MODEL_POSE_HASH)
 g=unzip(assemble(drive,cache,GMDCSA_PARTS,GMDCSA_HASH,'gmdcsa.zip'),GMDCSA_HASH,cache/'gmdcsa')
 c=unzip(drive/'caucafall_v2.zip',CAUCA_HASH,cache/'cauca')
 corpora=[('cauca_test_consultado',c,[r for r in rows_verified(c,'b9c2e836e60ab04e4700b1b94bd8518c585dc48dc2942cc546740aa698ba5c25') if r['split']=='test']),
          ('gmdcsa_transferencia_consultada',g,rows_verified(g,'ef0b05154ecc637a0ff9f1ba37fc1fc0a9c426833605eea54ecdfa46b06ba044'))]
 summary={};evidence={}
 for name,root,rows in corpora:
  predictions=[]
  for j,r in enumerate(rows,1):
   n=r['final']['cuadros'];fps=float(Fraction(r['final']['fps']));full=sample32(0,n)
   if full is None:raise ValueError('Video corto')
   windows=spans(n,round(fps*6),max(1,round(fps*2)))
   sampled=[sample32(a,b) for a,b in windows]
   wanted=sorted(set(full).union(*(z for z in sampled if z is not None)))
   raw=read_predictions(root/r['archivo'],wanted,pose,device,.15)
   fv,coverage=fall_features(raw,full);fs=score_model(model,fv)
   wr=[]
   for (a,b),ids in zip(windows,sampled):
    v,cov=fall_features(raw,ids) if ids is not None else (None,0);s=score_model(model,v)
    wr.append(dict(inicio_s=a/fps,fin_s=b/fps,score=s,cobertura=cov,alarma=s is not None and s>=threshold))
   alarms=[x['alarma'] for x in wr];times=[x['fin_s'] for x in wr]
   ep=episodes(times,alarms,2.1)
   predictions.append(dict(archivo=r['archivo'],grupo=r['grupo'],clase=r['clase'],duracion_s=r['final']['duracion_s'],score_clip=fs,cobertura_clip=coverage,alarma_clip=fs is not None and fs>=threshold,alarma_ventanas=any(alarms),ventanas=wr,episodios=ep))
   print(f'Caídas {name} {j}/{len(rows)}',flush=True)
  summary[name]=dict(clip=clip_metrics(predictions,'alarma_clip'),ventanas_alguna=clip_metrics(predictions,'alarma_ventanas'),
   sin_cobertura_clip=sum(r['score_clip'] is None for r in predictions),ventanas_sin_cobertura=sum(x['score'] is None for r in predictions for x in r['ventanas']),
   falsas_alarmas=negative_rate(predictions,'episodios'),n=len(predictions))
  evidence[name]=predictions;guardar_json(out/'predicciones_caidas_replay.json',evidence)
 return dict(estado='diagnostico_no_independiente',umbral=threshold,ventana_s=6,paso_s=2,corpus=summary,limitacion='Etiquetas por clip, no instante exacto de caída; corpus consultados, tasa extrapolada de clips negativos breves.')

def evaluate_audio(drive,cache,out,device=None):
 import joblib
 from scipy.io import wavfile
 from entrenar_audio_sesa import extraer
 obj=joblib.load(check(drive/MODEL_AUDIO,MODEL_AUDIO_HASH));model=obj['modelo'];threshold=float(obj['umbral'])
 if abs(threshold-.6)>1e-9:raise ValueError('Umbral distinto')
 root=unzip(drive/'sesa_audio_v1.zip',SESA_HASH,cache/'sesa')
 files=sorted((root/'SESA'/'test').glob('*.wav'))
 if len(files)!=105:raise ValueError('Test distinto')
 rows=[]
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'window.wav'
  for j,f in enumerate(files,1):
   sr,a=wavfile.read(f)
   if sr!=16000 or a.ndim!=1:raise ValueError('Formato SESA distinto')
   win=[]
   for s,e in spans(len(a),4*sr,sr):
    wavfile.write(p,sr,a[s:e]);x,_=extraer(p);score=score_model(model,x)
    win.append(dict(inicio_s=s/sr,fin_s=e/sr,score=score,alarma=score>=threshold))
   flags=[x['alarma'] for x in win];ep=episodes([x['fin_s'] for x in win],flags,1.05)
   rows.append(dict(archivo=f.name,categoria=f.stem.split('_')[0],clase=int(f.stem.startswith('gunshot_')),duracion_s=len(a)/sr,ventanas=win,alarma_ventanas=any(flags),episodios=ep))
   if j%10==0 or j==len(files):print(f'Audio {j}/{len(files)}',flush=True)
 guardar_json(out/'predicciones_audio_replay.json',rows)
 return dict(estado='diagnostico_test_consultado',umbral=threshold,ventana_s=4,paso_s=1,metricas=clip_metrics(rows,'alarma_ventanas'),falsas_alarmas=negative_rate(rows,'episodios'),
  limitacion='Clips presegmentados; reinicio entre archivos, evento exacto no anotado y exposición negativa limitada.')

def visible(frame,intervals):
 return any(a<=frame<=b for a,b in intervals)
def evaluate_weapon(drive,cache,out,device,config):
 from ultralytics import YOLO
 archive=assemble(drive,cache,config['parts'],config['sha256'],'uclm_full.zip') if config['parts'] else check(drive/config['archivo'],config['sha256'])
 root=unzip(archive,config['sha256'],cache/'uclm_full')
 rows=rows_verified(root,config['manifest_sha256'])
 if len(rows)!=26 or sum(r['clase'] for r in rows)!=16:raise ValueError('Test UCLM distinto')
 model=YOLO(str(check(drive/MODEL_WEAPON,MODEL_WEAPON_HASH)));threshold=.05;outrows=[]
 for j,r in enumerate(rows,1):
  fps=float(Fraction(r['final']['fps']));n=r['final']['cuadros']
  indices=sorted(set(round(t*fps/5) for t in range(math.ceil(n*5/fps)) if round(t*fps/5)<n))
  raw=read_predictions(root/r['archivo'],indices,model,device,.001)
  scores=[float(raw[i][1].max()) if len(raw[i][1]) else 0. for i in indices]
  flags=[s>=threshold for s in scores];pers=persistence(flags,2);times=[i/fps for i in indices]
  truth=[visible(i,r['intervalos_visibles_0based']) for i in indices]
  samples=[dict(frame=i,t=t,score=s,visible=v,alarma=f,persistente=p) for i,t,s,v,f,p in zip(indices,times,scores,truth,flags,pers)]
  intervals=[]
  for a,b in r['intervalos_visibles_0based']:
   considered=[x for x in samples if a<=x['frame']<=b]
   for mode in ['alarma','persistente']:
    hits=[x for x in considered if x[mode]]
    intervals.append(dict(inicio_frame=a,fin_frame=b,modo=mode,n_muestras=len(considered),detectado=bool(hits),retraso_s=(hits[0]['frame']-a)/fps if hits else None))
  outrows.append(dict(video=r['video'],categoria=r['categoria'],clase=r['clase'],duracion_s=r['final']['duracion_s'],muestras=samples,
   alarma_alguna=any(flags),alarma_persistente=any(pers),localizada=any(f and v for f,v in zip(flags,truth)),localizada_persistente=any(f and v for f,v in zip(pers,truth)),
   episodios=episodes(times,flags,.21),episodios_persistentes=episodes(times,pers,.21),intervalos=intervals))
  print(f'Armas video completo {j}/26',flush=True)
 guardar_json(out/'predicciones_armas_replay.json',outrows)
 # Non-annotated frames in positive recordings are excluded from sample-level negative metric.
 eligible=[(v,x) for v in outrows for x in v['muestras'] if not v['clase'] or x['visible']]
 evals={}
 for key,local,ep in [('alarma','localizada','episodios'),('persistente','localizada_persistente','episodios_persistentes')]:
  pred=[x[key] for _,x in eligible];truth=[int(x['visible']) for _,x in eligible]
  clip_key='alarma_alguna' if key=='alarma' else 'alarma_persistente'
  # Positive requires alarm within annotated frame, negative any alarm.
  localized_metrics=metricas([v['clase'] for v in outrows],[v[local] if v['clase'] else v[clip_key] for v in outrows])
  ir=[i for v in outrows for i in v['intervalos'] if i['modo']==key];delays=[i['retraso_s'] for i in ir if i['detectado']]
  evals[key]=dict(muestras=metricas(truth,pred),grabacion_localizada=localized_metrics,grabacion_alguna=clip_metrics(outrows,clip_key),falsas_alarmas=negative_rate(outrows,ep),
   intervalos=dict(total=len(ir),sin_muestras=sum(i['n_muestras']==0 for i in ir),detectados=len(delays),retraso_mediano_s=float(np.median(delays)) if delays else None))
 return dict(estado='diagnostico_test_consultado',umbral=threshold,muestras_hz=5,persistencia_muestras=2,resultados=evals,limitacion='Mismos 26 videos test que el piloto de cuatro cuadros; anotación temporal por caja. No delito, ni latencia operativa.')

def main(drive,config,stages):
 import torch
 cache=Path('/content/scv_cierre_cache');cache.mkdir(exist_ok=True)
 run=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f');out=drive/'resultados_cierre_fase7'/run;out.mkdir(parents=True,exist_ok=False)
 device=0 if torch.cuda.is_available() else 'cpu'
 summary={'estado':'experimental_revision_humana','dispositivo':str(device),'etapas':{}}
 for stage in stages:
  start=time.perf_counter();print(f'ETAPA {stage}',flush=True)
  try:
   if stage=='audio':r=evaluate_audio(drive,cache,out)
   elif stage=='caidas':r=evaluate_fall(drive,cache,out,device)
   elif stage=='armas':r=evaluate_weapon(drive,cache,out,device,config)
   r['segundos']=time.perf_counter()-start;summary['etapas'][stage]=r
  except Exception as e:summary['etapas'][stage]=dict(estado='error',detalle=f'{type(e).__name__}: {e}');print(summary['etapas'][stage],flush=True)
  finally:guardar_json(out/'informe_cierre.json',summary)
 print(json.dumps(summary,indent=2,ensure_ascii=False),flush=True);print('Resultados:',out,flush=True)
 if any(r['estado']=='error' for r in summary['etapas'].values()):raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('drive',type=Path);p.add_argument('config',type=Path);p.add_argument('--etapas',nargs='+',choices=['audio','caidas','armas'],default=['audio','caidas','armas']);a=p.parse_args();main(a.drive,json.loads(a.config.read_text()),a.etapas)
