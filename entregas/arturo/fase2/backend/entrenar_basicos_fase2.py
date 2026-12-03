"""Entrenamiento candidato acotado; no reemplaza al detector vigente."""
import argparse
import json
import os
import time
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'.config-yolo'))
os.environ.setdefault('OMP_NUM_THREADS','4')
os.environ.setdefault('MKL_NUM_THREADS','4')
import psutil
import torch
from ultralytics import YOLO


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--epochs',type=int,default=20)
    p.add_argument('--minutos',type=float,default=15)
    p.add_argument('--base',type=Path,default=ROOT/'yolo11n.pt')
    p.add_argument('--lr',type=float,default=.001)
    args=p.parse_args()
    if not 1<=args.epochs<=50 or not 1<=args.minutos<=60 or not 0<args.lr<=.01 or not args.base.is_file():
        p.error('Epocas 1..50, minutos 1..60')
    if psutil.virtual_memory().available<3*1024**3:
        raise RuntimeError('Se necesitan al menos 3 GB de RAM disponible para iniciar')
    if not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<2*1024**3:
        raise RuntimeError('Se necesita CUDA y al menos 2 GB libres de VRAM')
    datos=ROOT/'backend/datos/fase_02/openimages/data.yaml'
    if not datos.exists():
        raise FileNotFoundError('Preparar y revisar primero los datos publicos')
    torch.set_num_threads(4)
    nombre=datetime.now().strftime('%Y%m%d_%H%M%S')
    salida=ROOT/'modelos/precision_fase2'/nombre
    salida.mkdir(parents=True,exist_ok=False)
    estado=dict(inicio=datetime.now().astimezone().isoformat(),estado='entrenando',
                nombre=nombre,base=str(args.base),datos=str(datos),epocas_solicitadas=args.epochs,
                batch=2,imgsz=512,workers=0,cache=False,limite_minutos=args.minutos,
                advertencia='Candidato de siete clases, no detector general. No desplegar antes de evaluar.')
    ruta=salida/'estado.json'
    def guardar():
        temporal=ruta.with_suffix('.tmp')
        temporal.write_text(json.dumps(estado,indent=2),encoding='utf-8');temporal.replace(ruta)
    guardar();inicio=time.monotonic();ultima_revision=0
    def vigilar(trainer):
        nonlocal ultima_revision
        ahora=time.monotonic()
        if ahora-ultima_revision>=10:
            ultima_revision=ahora
            ram=psutil.virtual_memory().available/1024**2
            estado.update(epoca_actual=trainer.epoch+1,ram_libre_MB=round(ram,1),
                          segundos=round(ahora-inicio,1),
                          ram_libre_min_MB=min(estado.get('ram_libre_min_MB',ram),ram),
                          RSS_pico_muestreado_MB=max(estado.get('RSS_pico_muestreado_MB',0),psutil.Process().memory_info().rss/1024**2))
            guardar()
            if ram<300:
                raise RuntimeError('Entrenamiento detenido: RAM libre menor de 300 MB')
        if ahora-inicio>args.minutos*60:
            trainer.stop=True
    modelo=YOLO(str(args.base))
    modelo.add_callback('on_train_batch_end',vigilar)
    try:
        modelo.train(data=str(datos),epochs=args.epochs,imgsz=512,batch=2,workers=0,
            cache=False,device=0,amp=True,optimizer='AdamW',lr0=args.lr,nbs=16,
            patience=5,cos_lr=True,warmup_epochs=1,mosaic=.5,close_mosaic=3,
            mixup=0,degrees=10,plots=False,project=str(salida.parent),name=nombre,
            exist_ok=True,seed=28,deterministic=True,save=True,val=True)
        estado.update(estado='finalizado',best=str(salida/'weights/best.pt'),
                      segundos=round(time.monotonic()-inicio,1))
    except Exception as exc:
        estado.update(estado='error',error=str(exc),segundos=round(time.monotonic()-inicio,1))
        raise
    finally:
        guardar()
    print('[CANDIDATO]',salida/'weights/best.pt',flush=True)


if __name__=='__main__':
    main()
