"""Evaluacion comun por cajas e IoU; no es el benchmark oficial Open Images."""
import argparse
import csv
import gc
import json
import os
import time
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'.config-yolo'))
import cv2
import numpy as np
import torch
from ultralytics import YOLO,YOLOE

from datos_basicos_publicos import NOMBRES,MAPA,iou_normalizada
from especialista_basicos import cargar_detector

ALIAS={
    'person':0,'man':0,'woman':0,'boy':0,'girl':0,
    'cell phone':1,'mobile phone':1,'phone':1,'smartphone':1,'iphone':1,
    'mouse':2,'computer mouse':2,'headphones':3,'headphone':3,'headset':3,
    'fan':4,'mechanical fan':4,'floor fan':4,'electric fan':4,'ceiling fan':4,'table fan':4,'desk fan':4,
    'keyboard':5,'computer keyboard':5,'remote':6,'remote control':6,
}


def coincidencias(predicciones,referencias,umbral_iou=.5):
    usados=set();salida=[]
    for p in sorted(predicciones,key=lambda r:r['confianza'],reverse=True):
        candidatos=[(iou_normalizada(p['xyxy'],b[1:]),i) for i,b in enumerate(referencias)
                    if b[0]==p['clase'] and i not in usados]
        mejor=max(candidatos,default=(0,-1))
        tp=mejor[0]>=umbral_iou
        if tp:
            usados.add(mejor[1])
        salida.append(dict(**p,tp=tp,iou=mejor[0]))
    return salida


def metricas(filas,gt,conf=.4):
    salida={}
    for c,nombre in enumerate(NOMBRES):
        ordenadas=sorted([r for r in filas if r['clase']==c],key=lambda r:r['confianza'],reverse=True)
        n=gt[c];tp=np.cumsum([int(r['tp']) for r in ordenadas]);fp=np.cumsum([int(not r['tp']) for r in ordenadas])
        precision=tp/np.maximum(tp+fp,1);recall=tp/max(n,1)
        ap=float(np.mean([max(precision[recall>=x],default=0) for x in np.linspace(0,1,101)])) if n else None
        aceptadas=[r for r in ordenadas if r['confianza']>=conf]
        correctas=sum(r['tp'] for r in aceptadas);falsas=len(aceptadas)-correctas
        salida[nombre]=dict(referencias=n,TP=correctas,FP=falsas,FN=n-correctas,
            precision=correctas/max(len(aceptadas),1),recall=correctas/max(n,1),AP50=ap)
    return salida


def conocidas_por_imagen(manifest):
    datos=ROOT/'backend/datos/fase_02/openimages'
    clases=dict(csv.reader((datos/'meta/classes.csv').open(encoding='utf-8')))
    mapa={id:MAPA[n] for id,n in clases.items() if n in MAPA}
    conocidas={id:{b[0] for b in r['cajas']} for id,r in manifest['imagenes'].items() if r['particion']=='val'}
    with (datos/'meta/verified.csv').open(encoding='utf-8') as f:
        for r in csv.DictReader(f):
            id=r['ImageID'];mid=r['LabelName']
            if id not in conocidas or mid not in mapa or r['Confidence']!='0':
                continue
            # Que no haya hombres no implica que no haya personas.
            if mapa[mid]==0 and clases[mid]!='Person':
                continue
            conocidas[id].add(mapa[mid])
    return conocidas


def recalcular(informe,manifest):
    conocidas=conocidas_por_imagen(manifest);filas=[];gt=Counter();ignoradas=0
    for caso in informe['casos']:
        gt.update(b[0] for b in caso['referencias'])
        for p in caso['predicciones']:
            p['ignorada_no_verificada']=p['clase'] not in conocidas[caso['id']]
            if p['ignorada_no_verificada']:
                ignoradas+=1
            else:
                filas.append(p)
    informe['por_clase']=metricas(filas,gt)
    informe['AP50_promedio']=float(np.mean([r['AP50'] for r in informe['por_clase'].values() if r['AP50'] is not None]))
    informe['predicciones_ignoradas_sin_referencia']=ignoradas
    informe['protocolo_verificacion']='Se evaluan clases con cajas oficiales o ausencia humana verificada. Otras predicciones se ignoran, incluyendo positivos sin cajas para localizar. Aun no es el benchmark oficial Open Images.'
    return informe


def evaluar_modelo(archivo,manifest,tamano=512,perfil=None):
    ruta=Path(archivo)
    modelo=cargar_detector(ruta,perfil)
    filas=[];conteos=Counter();casos=[];tiempos=[]
    datos=ROOT/'backend/datos/fase_02/openimages'
    for id,ref in manifest['imagenes'].items():
        if ref['particion']!='val':
            continue
        im=cv2.imread(str(datos/f'images/val/{id}.jpg'));h,w=im.shape[:2]
        torch.cuda.synchronize();inicio=time.perf_counter()
        res=modelo.predict(im,device=0,imgsz=tamano,conf=.05,verbose=False,max_det=100)[0]
        torch.cuda.synchronize();tiempos.append((time.perf_counter()-inicio)*1000)
        pred=[]
        for b in res.boxes.data.cpu().tolist():
            nombre=res.names[int(b[-1])].lower()
            if nombre in ALIAS:
                pred.append(dict(clase=ALIAS[nombre],confianza=b[-2],xyxy=[b[0]/w,b[1]/h,b[2]/w,b[3]/h]))
        matches=coincidencias(pred,ref['cajas']);filas.extend(matches)
        conteos.update(b[0] for b in ref['cajas'])
        casos.append(dict(id=id,predicciones=matches,referencias=ref['cajas']))
    m=metricas(filas,conteos)
    salida=dict(modelo=str(ruta),imgsz=tamano,confianza_informe=.4,imagenes=len(casos),
        perfil_especialista=str(perfil) if perfil else None,
        por_clase=m,AP50_promedio=float(np.mean([r['AP50'] for r in m.values() if r['AP50'] is not None])),
        llamada_ms_mediana=float(np.median(tiempos[3:])),casos=casos,
        limites='IoU>=0.5; AP50 interpolada 101 puntos con candidatos conf>=.05. Conversion propia de anotaciones parciales OI, no evaluacion oficial. No mide todas las clases del modelo ni precision en vigilancia real.')
    del modelo,res;gc.collect();torch.cuda.empty_cache()
    return recalcular(salida,manifest)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--modelo',required=True,type=Path)
    p.add_argument('--imgsz',type=int,default=512)
    p.add_argument('--salida',required=True,type=Path)
    p.add_argument('--perfil',type=Path)
    args=p.parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError('Se requiere CUDA')
    manifest=json.loads((ROOT/'backend/datos/fase_02/openimages/manifest.json').read_text(encoding='utf-8'))
    r=evaluar_modelo(args.modelo,manifest,args.imgsz,args.perfil)
    args.salida.parent.mkdir(parents=True,exist_ok=True)
    args.salida.write_text(json.dumps(r,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in r.items() if k!='casos'},indent=2),flush=True)


if __name__=='__main__':
    main()
