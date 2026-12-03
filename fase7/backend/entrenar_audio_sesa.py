"""Clasificador experimental de sonidos de posible disparo para vigilancia."""
import argparse, hashlib, json, time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import stft
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
import sklearn, scipy, joblib

CLASES={'casual','gunshot','explosion','siren'}

def extraer(path):
    sr,raw=wavfile.read(path)
    if sr!=16000 or raw.ndim!=1 or len(raw)<512 or len(raw)>34*sr:raise ValueError(f'Audio fuera de formato: {path.name}')
    if raw.dtype==np.uint8:x=(raw.astype(float)-128)/128
    elif np.issubdtype(raw.dtype,np.signedinteger):x=raw.astype(float)/max(abs(np.iinfo(raw.dtype).min),1)
    else:raise ValueError(f'Formato PCM inesperado: {raw.dtype}')
    pcm=hashlib.sha256(np.ascontiguousarray(raw).tobytes()).hexdigest()
    x=x-x.mean();peak=max(abs(x).max(),1e-8);x=x/peak
    f,t,z=stft(x,fs=sr,nperseg=512,noverlap=352,nfft=512,boundary=None,padded=False)
    power=np.abs(z)**2
    # Espectro relativo, bandas geométricas y percentiles temporales.
    bands=np.geomspace(62.5,8000,25)
    feat=[]
    for a,b in zip(bands[:-1],bands[1:]):
        ix=(f>=a)&(f<b)
        p=power[ix].sum(0)/(power.sum(0)+1e-10)
        feat.extend(np.percentile(np.log(np.maximum(p,1e-7)),[10,50,90,99]))
    rms=np.sqrt(power.sum(0))
    feat.extend(np.percentile(rms,[10,50,90,99]))
    feat.append(float(np.mean(x[:-1]*x[1:]<0)))
    return np.array(feat,dtype='float32'),pcm

def evaluar(y,p):
    y=np.array(y);p=np.array(p,dtype=bool)
    tp=int(((y==1)&p).sum());fn=int(((y==1)&~p).sum());fp=int(((y==0)&p).sum());tn=int(((y==0)&~p).sum())
    recall=tp/max(tp+fn,1);spec=tn/max(tn+fp,1)
    return dict(VP=tp,FN=fn,FP=fp,VN=tn,recall=recall,precision=tp/max(tp+fp,1),
                especificidad=spec,balanced_accuracy=(recall+spec)/2,f1=2*tp/max(2*tp+fp+fn,1))

def entrenar(dataset,out):
    inicio=time.perf_counter();rows=[];seen=set();groups=defaultdict(list)
    for s in ('train','test'):
        for path in sorted((dataset/s).glob('*.wav')):
            c=path.stem.split('_')[0]
            if c not in CLASES:raise ValueError('Clase desconocida')
            v,pcm=extraer(path)
            if pcm in seen:raise ValueError('PCM duplicado; revisar antes de entrenar')
            seen.add(pcm)
            row=dict(path=path.relative_to(dataset).as_posix(),clase=c,split=s,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),pcm_sha256=pcm)
            rows.append((row,v))
            if s=='train':groups[c].append(row)
    if len(rows)!=585 or {k:len(v) for k,v in groups.items()}!={'casual':140,'explosion':170,'gunshot':80,'siren':90}:raise ValueError('Conjunto SESA distinto de la versión fijada')
    for g in groups.values():
        g.sort(key=lambda r:hashlib.sha256(('scv-sesa-v1|'+r['path']).encode()).hexdigest())
        for r in g[:len(g)//5]:r['split']='val'
    X=np.stack([v for _,v in rows]);Y=np.array([int(r['clase']=='gunshot') for r,_ in rows])
    ids={s:np.array([r['split']==s for r,_ in rows]) for s in ('train','val','test')}
    model=make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',random_state=2026,max_iter=1000))
    model.fit(X[ids['train']],Y[ids['train']])
    scores=model.predict_proba(X)[:,1]
    cand=[]
    for t in np.linspace(.05,.95,37):
        m=evaluar(Y[ids['val']],scores[ids['val']]>=t)
        cand.append(((m['recall']>=.875,m['balanced_accuracy'] if m['recall']>=.875 else m['recall'],-m['FP'],-abs(t-.5)),float(t)))
    umbral=max(cand)[1];pred=scores>=umbral
    metrics={s:evaluar(Y[i],pred[i]) for s,i in ids.items()}
    counts={s:dict(Counter(r['clase'] for r,_ in rows if r['split']==s)) for s in ids}
    breakdown={c:{'n':sum(r['clase']==c and r['split']=='test' for r,_ in rows),
                  'alarmas':sum(r['clase']==c and r['split']=='test' and bool(pred[i]) for i,(r,_) in enumerate(rows))} for c in sorted(CLASES)}
    out.mkdir(parents=True,exist_ok=False)
    joblib.dump({'modelo':model,'umbral':umbral},out/'candidato_audio.joblib')
    result=dict(estado='experimental_no_integrar',fuente='https://doi.org/10.5281/zenodo.3519845',
        modelo='STFT bandas logarítmicas + regresión logística',umbral=umbral,particiones=counts,metricas=metrics,
        test_por_categoria=breakdown,versiones={'numpy':np.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__},
        segundos=time.perf_counter()-inicio,limitaciones=['Clips presegmentados; sin latencia ni falsas alarmas por hora de audio continuo.',
        'No se dispone de identificadores de grabación original Freesound; se descartan duplicados PCM exactos, no se garantiza independencia por origen.',
        'Un sonido compatible no prueba un disparo ni su causa; debe verificarse.'])
    (out/'informe_audio.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    (out/'predicciones_audio.json').write_text(json.dumps([dict(**r,score=float(scores[i]),alarma=bool(pred[i])) for i,(r,_) in enumerate(rows)],indent=2))
    print(json.dumps(result,indent=2,ensure_ascii=False),flush=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dataset',type=Path);p.add_argument('out',type=Path);a=p.parse_args();entrenar(a.dataset,a.out)
