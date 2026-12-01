"""Compara modelos oficiales en los mismos archivos; no estima precision sin etiquetas."""
import gc
import json
import os
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
os.environ.setdefault('YOLO_CONFIG_DIR', str(RAIZ / '.config-yolo'))
import cv2
import numpy as np
import torch
from ultralytics import YOLO, YOLOE


def main():
    if not torch.cuda.is_available():
        raise RuntimeError('Esta comparacion requiere CUDA')
    dataset = RAIZ / 'backend/datos/fase_02/dataset_objetos'
    manifest = json.loads((dataset / 'manifest.json').read_text(encoding='utf-8'))
    imagenes = [(r['id'], cv2.imread(str(dataset / r['imagen']))) for r in manifest['imagenes']]
    if not imagenes or any(im is None for _, im in imagenes):
        raise ValueError('Faltan capturas legibles')
    informe = dict(fecha=datetime.now().astimezone().isoformat(),
        protocolo='Mismas capturas; CUDA; imgsz 640; confianza 0.40; tres calentamientos por modelo; secuencial.',
        limitacion='Capturas dificiles seleccionadas de una sola sesion. Sin etiquetas verificadas: no calcula precision, recall ni mAP. Vocabularios diferentes.',
        modelos=[])
    for nombre in ['yolo11s.pt', 'yolo11m.pt', 'yoloe-11s-seg-pf.pt', 'yoloe-11m-seg-pf.pt']:
        modelo = (YOLOE if nombre.startswith('yoloe') else YOLO)(str(RAIZ / nombre))
        for _ in range(3):
            modelo.predict(imagenes[0][1], device=0, imgsz=640, conf=.4, verbose=False)
        torch.cuda.reset_peak_memory_stats()
        filas, tiempos = [], []
        for identificador, im in imagenes:
            torch.cuda.synchronize(); inicio = time.perf_counter()
            r = modelo.predict(im, device=0, imgsz=640, conf=.4, verbose=False)[0]
            torch.cuda.synchronize(); tiempos.append((time.perf_counter()-inicio)*1000)
            filas.append(dict(id=identificador, predicciones=[dict(clase=r.names[int(b[-1])], confianza=round(b[-2],4), xyxy=b[:4]) for b in r.boxes.data.cpu().tolist()]))
        resumen = dict(modelo=nombre, categorias=len(modelo.names), imagenes=len(filas),
            inferencia_mediana_ms=round(float(np.median(tiempos)),2),
            inferencia_p95_ms=round(float(np.percentile(tiempos,95)),2),
            VRAM_PyTorch_pico_MB=round(torch.cuda.max_memory_allocated()/1024**2,1), resultados=filas)
        informe['modelos'].append(resumen)
        print(nombre, resumen['inferencia_mediana_ms'], 'ms', flush=True)
        del r, modelo; gc.collect(); torch.cuda.empty_cache()
    salida = RAIZ / 'backend/datos/fase_02/comparacion_modelos_fase2.json'
    salida.write_text(json.dumps(informe,ensure_ascii=False,indent=2),encoding='utf-8')
    print('[INFORME]', salida, flush=True)


if __name__ == '__main__':
    main()
