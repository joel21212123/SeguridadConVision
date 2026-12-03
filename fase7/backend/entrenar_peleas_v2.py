"""Entrena una nueva cabeza R3D-18 con dos corpus, sin usar test para el ajuste."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import random
import time

import numpy as np
import torch
from torch import nn
import torchvision

from preparar_videos_nube import sha256, verificar_dataset
from entrenar_peleas_r3d import extraer, metricas


def cargar_corpus(nombre, dataset, cache, device):
    m=verificar_dataset(dataset)
    filas=[f for f in m['videos'] if f['split'] in ('train','val','test')]
    for split in ('train','val','test'):
        if {f['clase'] for f in filas if f['split']==split}!={0,1}:
            raise ValueError(f'{nombre}/{split}: faltan clases')
    firma=hashlib.sha256((sha256(dataset/'manifest.json')+
        '|R3D18_KINETICS400_V1|16_uniforme|171x128_center112|'+torchvision.__version__).encode()).hexdigest()
    if cache.exists():
        with np.load(cache,allow_pickle=False) as z:
            if str(z['firma'])!=firma:
                cache=cache.with_name(f'{cache.stem}_{firma[:8]}.npz')
    print(f'{nombre}: {len(filas)} clips, caché {cache.name}',flush=True)
    x=extraer(dataset,filas,cache,device)
    if x.shape!=(len(filas),512) or not np.isfinite(x).all():raise ValueError('Rasgos inválidos')
    return dict(nombre=nombre,filas=filas,x=x,hash=sha256(dataset/'manifest.json'),cache=cache.name)


def elegir_umbral_macro(y,scores,corpus):
    dominios=sorted(set(corpus))
    opciones=[]
    for t in np.linspace(.05,.95,37):
        m={d:metricas(y[corpus==d],scores[corpus==d]>=t) for d in dominios}
        exact=float(np.mean([k['balanced_accuracy'] for k in m.values()]))
        fpr=float(np.mean([1-k['especificidad'] for k in m.values()]))
        recall=float(np.mean([k['recall'] for k in m.values()]))
        opciones.append(((exact,-fpr,recall,-abs(t-.5)),float(t),m))
    clave,t,m=max(opciones,key=lambda v:v[0]);return clave,t,m


def ajustar(x,y,split,corpus,epochs=200,seed=2026):
    """Normaliza y entrena exclusivamente con train; selecciona únicamente con val."""
    if not 1<=epochs<=2000:raise ValueError('Épocas inválidas')
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    tr,va=np.flatnonzero(split=='train'),np.flatnonzero(split=='val')
    dominios=sorted(set(corpus))
    for d in dominios:
        for i in (tr,va):
            if set(y[i][corpus[i]==d])!={0,1}:raise ValueError('Train/val requiere ambas clases en cada corpus')
    media=x[tr].mean(0);escala=np.maximum(x[tr].std(0),1e-5)
    if not np.isfinite(media).all() or not np.isfinite(escala).all():raise ValueError('Normalización inválida')
    z=torch.tensor((x-media)/escala,dtype=torch.float32)
    head=nn.Linear(z.shape[1],1)
    opt=torch.optim.AdamW(head.parameters(),lr=.001,weight_decay=.01)
    yt=torch.tensor(y[tr],dtype=torch.float32)
    # Cada combinación corpus/clase aporta el mismo peso total al entrenamiento.
    w=np.empty(len(tr),np.float32)
    for d in dominios:
        for c in (0,1):
            mask=(corpus[tr]==d)&(y[tr]==c);w[mask]=1/int(mask.sum())
    w=torch.tensor(w/w.mean())
    loss_fn=nn.BCEWithLogitsLoss(reduction='none')
    hist=[];mejor=None;sin_mejora=0
    for epoch in range(1,epochs+1):
        head.train();opt.zero_grad()
        loss=(loss_fn(head(z[tr]).squeeze(1),yt)*w).mean();loss.backward();opt.step()
        head.eval()
        with torch.no_grad():scores=head(z[va]).squeeze(1).sigmoid().numpy()
        clave,umbral,m=elegir_umbral_macro(y[va],scores,corpus[va])
        hist.append(dict(epoch=epoch,loss=float(loss.detach()),val_por_corpus=m,
                         val_balanced_macro=clave[0],val_fpr_macro=-clave[1],umbral=umbral))
        if mejor is None or clave>mejor['clave']:
            mejor=dict(clave=clave,epoch=epoch,umbral=umbral,state=copy.deepcopy(head.state_dict()))
            sin_mejora=0
        else:sin_mejora+=1
        if epoch%10==0:print(f'Época {epoch}: exactitud equilibrada macro val={clave[0]:.3f}',flush=True)
        if sin_mejora>=30:break
    head.load_state_dict(mejor['state']);head.eval()
    return dict(head=head.state_dict(),mean=torch.tensor(media),scale=torch.tensor(escala),
                threshold=mejor['umbral']),hist,mejor['epoch']


def predecir(pesos,x):
    if pesos['mean'].shape!=(x.shape[1],) or pesos['scale'].shape!=(x.shape[1],):
        raise ValueError('Dimensión de pesos incompatible')
    if not torch.isfinite(pesos['mean']).all() or not torch.isfinite(pesos['scale']).all() or (pesos['scale']<=0).any():
        raise ValueError('Normalización del modelo inválida')
    m=nn.Linear(x.shape[1],1);m.load_state_dict(pesos['head']);m.eval()
    with torch.no_grad():
        z=(torch.tensor(x,dtype=torch.float32)-pesos['mean'])/pesos['scale']
        score=m(z).squeeze(1).sigmoid().numpy()
    return score


def evaluar(pesos,c):
    filas=c['filas'];y=np.asarray([f['clase'] for f in filas]);s=predecir(pesos,c['x'])
    umbral=float(pesos['threshold']);pred=s>=umbral
    grupos={}
    for split in ('train','val','test'):
        mask=np.asarray([f['split']==split for f in filas]);grupos[split]=metricas(y[mask],pred[mask])
    detalle=[dict(archivo=f['archivo'],grupo=f.get('grupo',f['fuente']),camara=f.get('camara'),
        acciones=f.get('acciones',[]),real=int(y[i]),predicho=int(pred[i]),puntaje=float(s[i]),split=f['split'])
        for i,f in enumerate(filas) if f['split']=='test']
    return grupos,detalle


def entrenar(dataset1,dataset2,pesos_v1,salida,cache_dir,epochs=200):
    if salida.exists():raise FileExistsError('Usa otra salida')
    inicio=time.perf_counter();torch.set_num_threads(2)
    device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print('Dispositivo:',device,flush=True)
    c1=cargar_corpus('historico',dataset1,cache_dir/'rasgos_r3d_v1.npz',device)
    c2=cargar_corpus('airtlab',dataset2,cache_dir/'rasgos_airtlab_v1.npz',device)
    if {f['sha256'] for f in c1['filas']}&{f['sha256'] for f in c2['filas']}:
        raise ValueError('Clip idéntico entre corpus')
    corpora=[c1,c2]
    x=np.concatenate([c['x'] for c in corpora]);filas=[f for c in corpora for f in c['filas']]
    y=np.asarray([f['clase'] for f in filas]);split=np.asarray([f['split'] for f in filas]);
    corpus=np.asarray([c['nombre'] for c in corpora for _ in c['filas']])
    # No se consulta ningún resultado test hasta finalizar la selección del nuevo modelo.
    pesos2,hist,ep=ajustar(x,y,split,corpus,epochs)
    pesos1=torch.load(pesos_v1,map_location='cpu',weights_only=True)
    comparacion={};detalles={}
    for c in corpora:
        m1,d1=evaluar(pesos1,c);m2,d2=evaluar(pesos2,c)
        comparacion[c['nombre']]=dict(v1=m1,v2=m2);detalles[c['nombre']]=dict(v1=d1,v2=d2)
    informe=dict(estado='experimental_pendiente_validacion_camaras',modelo='r3d_18_v2',
        pretrained='KINETICS400_V1',extractor_congelado=True,semilla=2026,
        epoch_elegida=ep,epochs_ejecutadas=len(hist),umbral_v1=float(pesos1['threshold']),umbral_v2=pesos2['threshold'],
        pesos_v1_sha256=sha256(pesos_v1),manifiestos={c['nombre']:c['hash'] for c in corpora},
        conteos={c['nombre']:{s:sum(f['split']==s for f in c['filas']) for s in ('train','val','test')} for c in corpora},
        metricas=comparacion,versiones=dict(torch=torch.__version__,torchvision=torchvision.__version__,numpy=np.__version__),
        dispositivo=str(device),segundos=time.perf_counter()-inicio,
        limitaciones=['AIRTLab es un dominio de escenas actuadas en una habitación; las dos vistas de una acción se agrupan, pero puede haber actores compartidos entre particiones.',
            'Test histórico ya utilizado. El test AIRTLab queda apartado de train/val; no usar para escoger umbrales posteriores.',
            'Etiquetas AIRTLab son agresiones físicas simuladas, no necesariamente peleas recíprocas. Se excluyeron acciones con armas.',
            'El resultado es un candidato experimental, no una alerta operativa ni clasificación de delitos.'])
    salida.mkdir(parents=True,exist_ok=False)
    torch.save(pesos2,salida/'candidato_r3d_v2_head.pt')
    for nombre,datos in [('informe_v2.json',informe),('historial_v2.json',hist),('predicciones_test_v2.json',detalles)]:
        (salida/nombre).write_text(json.dumps(datos,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(dict(epoch=ep,umbral_v2=pesos2['threshold'],test={d:{k:m['test'] for k,m in v.items()} for d,v in comparacion.items()}),indent=2),flush=True)
    return informe


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dataset1',type=Path);p.add_argument('dataset2',type=Path)
    p.add_argument('pesos_v1',type=Path);p.add_argument('salida',type=Path);p.add_argument('--cache-dir',type=Path,required=True)
    p.add_argument('--epochs',type=int,default=200);a=p.parse_args()
    entrenar(a.dataset1,a.dataset2,a.pesos_v1,a.salida,a.cache_dir,a.epochs)
