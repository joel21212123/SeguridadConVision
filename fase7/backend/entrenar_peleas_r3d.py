"""Candidato de video: R3D-18 preentrenado congelado y clasificador entrenable."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import random
import time

import cv2
import numpy as np
import torch
from torch import nn
import torchvision
from torchvision.models.video import r3d_18, R3D_18_Weights

from preparar_videos_nube import sha256, verificar_dataset


def metricas(y, pred):
    y=np.asarray(y);pred=np.asarray(pred,dtype=bool)
    tp=int(sum((y==1)&pred));fp=int(sum((y==0)&pred))
    tn=int(sum((y==0)&~pred));fn=int(sum((y==1)&~pred))
    recall=tp/max(1,tp+fn);especificidad=tn/max(1,tn+fp)
    return dict(TP=tp,FP=fp,TN=tn,FN=fn,precision=tp/max(1,tp+fp),
        recall=recall,especificidad=especificidad,
        balanced_accuracy=(recall+especificidad)/2,f1=2*tp/max(1,2*tp+fp+fn))


def elegir_umbral(y, scores):
    if set(np.asarray(y).tolist())!={0,1}:
        raise ValueError('Validación requiere ejemplos de ambas clases')
    opciones=[]
    for t in np.linspace(.05,.95,37):
        m=metricas(y,np.asarray(scores)>=t)
        # Primero equilibrar positivos y negativos; no favorecer predecir todo pelea.
        opciones.append(((m['balanced_accuracy'],-m['FP'],m['recall'],-abs(t-.5)),float(t),m))
    _,t,m=max(opciones,key=lambda x:x[0])
    return t,m


def leer_clip(path, cuadros=16):
    cap=cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():raise ValueError(f'No se abre {path.name}')
        total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total<2:raise ValueError(f'Clip demasiado corto: {path.name}')
        indices=np.linspace(0,total-1,cuadros).round().astype(int)
        frames=[]
        for indice in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES,int(indice))
            ok,frame=cap.read()
            if not ok:raise ValueError(f'Cuadro ilegible en {path.name}')
            # Dimensiones homogéneas antes de aplicar la transformación oficial.
            frame=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),(171,128))
            frames.append(torch.from_numpy(frame).permute(2,0,1))
        return torch.stack(frames)
    finally:
        cap.release()


def guardar_cache(path, firma, features):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.parcial')
    nombres=sorted(features)
    with temp.open('wb') as f:
        np.savez_compressed(f,firma=np.array(firma),nombres=np.asarray(nombres),
                            features=np.stack([features[n] for n in nombres]))
    temp.replace(path)


def extraer(dataset,filas,cache,device):
    firma=hashlib.sha256((sha256(dataset/'manifest.json')+
        '|R3D18_KINETICS400_V1|16_uniforme|171x128_center112|'+torchvision.__version__).encode()).hexdigest()
    features={}
    if cache.exists():
        with np.load(cache,allow_pickle=False) as z:
            if str(z['firma'])!=firma:raise ValueError('Caché incompatible; usa otra ruta')
            features={str(n):x for n,x in zip(z['nombres'],z['features'])}
    pendientes=[f for f in filas if f['archivo'] not in features]
    if not pendientes:
        print('Rasgos ya calculados; se reutiliza la caché',flush=True)
        return np.stack([features[f['archivo']] for f in filas])
    pesos=R3D_18_Weights.KINETICS400_V1
    modelo=r3d_18(weights=pesos).to(device).eval()
    modelo.fc=nn.Identity()
    modelo.requires_grad_(False)
    transform=pesos.transforms()
    try:
        with torch.inference_mode():
            for i,f in enumerate(pendientes,1):
                entrada=transform(leer_clip(dataset/f['archivo'])).unsqueeze(0).to(device)
                features[f['archivo']]=modelo(entrada)[0].cpu().numpy().astype(np.float32)
                if i%10==0 or i==len(pendientes):
                    guardar_cache(cache,firma,features)
                    print(f'Videos procesados: {len(features)}/{len(filas)}',flush=True)
    finally:
        if features:guardar_cache(cache,firma,features)
        del modelo
        if device.type=='cuda':torch.cuda.empty_cache()
    return np.stack([features[f['archivo']] for f in filas])


def entrenar(dataset,salida,cache,epochs=200,seed=2026):
    if salida.exists():raise FileExistsError('Usa una salida nueva para conservar otros ensayos')
    if not 1<=epochs<=2000:raise ValueError('Épocas fuera del intervalo 1..2000')
    inicio=time.perf_counter()
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    torch.set_num_threads(2)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.benchmark=False
        torch.backends.cudnn.deterministic=True
    device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print('Dispositivo:',torch.cuda.get_device_name(0) if device.type=='cuda' else 'CPU',flush=True)
    manifiesto=verificar_dataset(dataset)
    filas=[f for f in manifiesto['videos'] if f['split'] in ('train','val','test')]
    for s in ('train','val','test'):
        if {f['clase'] for f in filas if f['split']==s}!={0,1}:
            raise ValueError(f'{s} requiere ambas clases')
    x=extraer(dataset,filas,cache,device)
    idx={s:np.asarray([i for i,f in enumerate(filas) if f['split']==s]) for s in ('train','val','test')}
    y=np.asarray([f['clase'] for f in filas])
    media=x[idx['train']].mean(0);escala=np.maximum(x[idx['train']].std(0),1e-5)
    z=torch.tensor((x-media)/escala,dtype=torch.float32)
    head=nn.Linear(z.shape[1],1)
    optim=torch.optim.AdamW(head.parameters(),lr=.001,weight_decay=.01)
    yt=torch.tensor(y[idx['train']],dtype=torch.float32)
    weight=torch.tensor(float((yt==0).sum())/max(1,int((yt==1).sum())),dtype=torch.float32)
    loss_fn=nn.BCEWithLogitsLoss(pos_weight=weight)
    mejor=None;sin_mejora=0;historia=[]
    for epoch in range(1,epochs+1):
        head.train();optim.zero_grad()
        loss=loss_fn(head(z[idx['train']]).squeeze(1),yt)
        loss.backward();optim.step();head.eval()
        with torch.no_grad():scores=head(z[idx['val']]).squeeze(1).sigmoid().numpy()
        t,m=elegir_umbral(y[idx['val']],scores)
        clave=(m['balanced_accuracy'],-m['FP'],m['recall'])
        historia.append(dict(epoch=epoch,loss=float(loss.detach()),val=m,umbral=t))
        if mejor is None or clave>mejor['clave']:
            mejor=dict(clave=clave,state=copy.deepcopy(head.state_dict()),epoch=epoch,umbral=t)
            sin_mejora=0
        else:sin_mejora+=1
        if sin_mejora>=30:break
    head.load_state_dict(mejor['state']);head.eval()
    with torch.no_grad():scores=head(z).squeeze(1).sigmoid().numpy()
    resultados={s:metricas(y[i],scores[i]>=mejor['umbral']) for s,i in idx.items()}
    salida.mkdir(parents=True,exist_ok=False)
    # Sólo se guarda la cabeza; el extractor utiliza los pesos oficiales fijados.
    torch.save(dict(head=head.state_dict(),mean=torch.tensor(media),scale=torch.tensor(escala),
                    threshold=mejor['umbral']),salida/'candidato_r3d_head.pt')
    informe=dict(estado='experimental_pendiente_validacion_externa',modelo='r3d_18',
        pretrained='KINETICS400_V1',extractor_congelado=True,seed=seed,
        epoch_elegida=mejor['epoch'],umbral=mejor['umbral'],metricas=resultados,
        conteos={s:len(i) for s,i in idx.items()},manifiesto_sha256=sha256(dataset/'manifest.json'),
        versiones=dict(torch=torch.__version__,torchvision=torchvision.__version__,numpy=np.__version__),
        dispositivo=str(device),segundos=time.perf_counter()-inicio,
        archivos={s:[filas[j]['archivo'] for j in i] for s,i in idx.items()},
        limitaciones=['Test histórico ya consultado; falta un conjunto externo.',
            'Validación pequeña: 15 clips; puede sobreajustarse.',
            'Muestreo de 16 cuadros y recorte central pueden omitir acciones o bordes.',
            'No entrena armas, caídas ni audio. No confirma delitos.',
            'No activar en Fase 8 sin evaluar falsas alarmas y rendimiento en cámaras reales.'])
    (salida/'informe.json').write_text(json.dumps(informe,indent=2,ensure_ascii=False))
    (salida/'historial.json').write_text(json.dumps(historia,indent=2))
    print(json.dumps(dict(umbral=mejor['umbral'],metricas=resultados),indent=2),flush=True)
    return informe


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset',type=Path);p.add_argument('salida',type=Path)
    p.add_argument('--cache',type=Path,default=Path('backend/datos/fase_07/rasgos_r3d.npz'))
    p.add_argument('--epochs',type=int,default=200)
    a=p.parse_args();entrenar(a.dataset,a.salida,a.cache,a.epochs)
