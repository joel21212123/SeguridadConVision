"""Comparacion secuencial en capturas guardadas; referencias parciales provisionales."""
import gc
import json
import time
from collections import Counter
from datetime import datetime

import cv2
import numpy as np
import torch
from ultralytics import YOLOE

from captura_sospechosas import iou
from dataset_objetos import CLASES, DESTINO, RAIZ, preparar, guardar

ALIAS = {
    'mouse': {'mouse', 'computer mouse'},
    'comb': {'comb', 'hair comb'},
    'fan': {'fan', 'floor fan', 'mechanical fan', 'electric fan', 'table fan', 'desk fan'},
    'headphones': {'headphones', 'headphone', 'headset', 'over-ear headphones'},
}


def evaluar_referencia(anotacion, predicciones):
    esperada = CLASES[anotacion['clase']]
    solapadas = [dict(p, iou=round(iou(anotacion['xyxy'], p['xyxy']), 4))
                 for p in predicciones if iou(anotacion['xyxy'], p['xyxy']) >= .5]
    correctas = [p for p in solapadas if p['clase'].lower() in ALIAS[esperada]]
    incompatibles = [p for p in solapadas if p['clase'].lower() not in ALIAS[esperada]]
    estado = 'clase_correcta_presente' if correctas else ('clase_incorrecta' if solapadas else 'sin_caja_solapada')
    return dict(esperada=esperada, estado=estado, caja_referencia=anotacion['xyxy'],
                referencia_provisional=anotacion['origen'] != 'revisada_por_usuario',
                predicciones_solapadas=solapadas, otras_clases_solapadas=bool(incompatibles))


def main():
    if not torch.cuda.is_available():
        raise RuntimeError('Se requiere CUDA para esta comparacion')
    datos = preparar()
    carpeta = RAIZ / 'comparacion_etiquetada' / datetime.now().strftime('%Y%m%d_%H%M%S')
    carpeta.mkdir(parents=True, exist_ok=False)
    informe = dict(fecha=datetime.now().astimezone().isoformat(),
        alcance='21 capturas de una sola sesion seleccionadas por sospechas; no representa precision general.',
        protocolo='Mismos archivos para ambos modelos; conf 0.40, imgsz 640, CUDA, tres calentamientos. Sin entrenamiento.',
        referencias='Parciales: solo cuatro clases y cuatro imagenes con borradores visuales; requieren revision de usuario.',
        evaluacion='IoU >= 0.5. Registra si hay clase correcta y tambien cajas incompatibles. No calcula mAP.',
        modelos=[])
    raiz_proyecto = RAIZ.parents[2]
    for archivo in ['yoloe-11s-seg-pf.pt', 'yoloe-11m-seg-pf.pt']:
        modelo = YOLOE(str(raiz_proyecto / archivo))
        primera = cv2.imread(str(DESTINO / datos['imagenes'][0]['imagen']))
        for _ in range(3):
            modelo.predict(primera, device=0, imgsz=640, conf=.4, verbose=False)
        torch.cuda.reset_peak_memory_stats()
        filas = []
        tiempos = []
        for registro in datos['imagenes']:
            frame = cv2.imread(str(DESTINO / registro['imagen']))
            if frame is None:
                raise ValueError(f"Imagen ilegible: {registro['id']}")
            torch.cuda.synchronize(); inicio = time.perf_counter()
            resultado = modelo.predict(frame, device=0, imgsz=640, conf=.4, verbose=False)[0]
            torch.cuda.synchronize(); tiempos.append((time.perf_counter()-inicio)*1000)
            predicciones = [dict(clase=resultado.names[int(fila[-1])], confianza=fila[-2], xyxy=fila[:4])
                            for fila in resultado.boxes.data.cpu().tolist()]
            refs = [evaluar_referencia(a, predicciones) for a in registro['anotaciones']]
            filas.append(dict(imagen=registro['id'], referencias=refs, predicciones=predicciones))
            if refs:
                cv2.imwrite(str(carpeta / f"{archivo[:-3]}_{registro['id']}.jpg"), resultado.plot())
        estados = Counter(r['estado'] for f in filas for r in f['referencias'])
        resumen = dict(modelo=archivo, cuadros=len(filas), referencias=sum(estados.values()),
            conteos_referencias_parciales=dict(estados), mediana_llamada_ms=round(float(np.median(tiempos)),2),
            VRAM_pico_PyTorch_MB=round(torch.cuda.max_memory_allocated()/2**20,1),
            resultados=filas)
        informe['modelos'].append(resumen)
        print('[MODELO]', archivo, '| referencias provisionales:', dict(estados),
              '| ms:', resumen['mediana_llamada_ms'], flush=True)
        del modelo, resultado
        gc.collect(); torch.cuda.empty_cache()
    guardar(informe, carpeta / 'comparacion.json')
    print('[INFORME]', carpeta / 'comparacion.json', flush=True)


if __name__ == '__main__':
    main()
