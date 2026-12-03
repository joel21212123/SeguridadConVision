"""Clasificador experimental de clips de pelea con flujo óptico."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np


def ventanas_rasgos(path):
    cap = cv2.VideoCapture(str(path))
    movimientos = []
    anterior = None
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not 0 < fps < float('inf'):
            raise ValueError(f'Video ilegible: {path}')
        salto = max(1, round(fps / 8))
        cuadros_ventana = max(2, round(fps * 6))
        i = 0
        while True:
            if not cap.grab():
                break
            if i and i % cuadros_ventana == 0:
                if movimientos:
                    yield (i-cuadros_ventana)/fps, i/fps, resumir(movimientos)
                movimientos = []
                anterior = None
            indice = i
            i += 1
            if indice % salto:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                break
            gris = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (96, 72))
            if anterior is not None:
                flujo = cv2.calcOpticalFlowFarneback(anterior, gris, None, .5, 2, 15, 2, 5, 1.1, 0)
                flujo -= np.median(flujo, axis=(0, 1))
                mag = np.linalg.norm(flujo, axis=2)
                movimientos.append([*np.percentile(mag, [50, 75, 90, 95, 99]),
                                     np.mean(mag > 1), np.mean(mag > 3), np.mean(mag > 6)])
            anterior = gris
    finally:
        cap.release()
    if movimientos:
        yield ((i-1)//cuadros_ventana)*cuadros_ventana/fps, i/fps, resumir(movimientos)


def rasgos(path):
    with closing(ventanas_rasgos(path)) as ventanas:
        primera = next(ventanas, None)
    if primera is None:
        raise ValueError(f'Clip demasiado corto: {path}')
    return primera[2]


def resumir(movimientos):
    return np.concatenate([np.mean(movimientos, axis=0), np.std(movimientos, axis=0),
                           np.percentile(movimientos, 90, axis=0)]).astype(np.float32)


def entrenar(datos, salida):
    fuentes = {}
    for linea in (datos/'videos.txt').read_text(encoding='utf-8-sig').splitlines():
        if linea.startswith('https://'):
            fuente = linea.strip()
        elif ':' in linea:
            fuentes[linea.split(':', 1)[0].strip().lower()] = fuente
    filas = []
    for carpeta, clase in [('fight', 1), ('noFight', 0)]:
        for p in sorted((datos/carpeta).glob('*.mp4')):
            fuente = fuentes.get(p.stem.lower())
            if fuente:
                prueba = hashlib.sha256(fuente.encode()).digest()[0] < 64
                filas.append((rasgos(p), clase, prueba, fuente))
    train = [r for r in filas if not r[2]]
    test = [r for r in filas if r[2]]
    if {r[1] for r in train} != {0,1} or {r[1] for r in test} != {0,1}:
        raise ValueError('Ambas particiones requieren ejemplos de las dos clases')
    assert not {r[3] for r in train} & {r[3] for r in test}
    x = np.stack([r[0] for r in train])
    media, escala = x.mean(0), np.maximum(x.std(0), 1e-5)
    z = np.column_stack(((x-media)/escala, np.ones(len(train))))
    regularizacion = np.eye(z.shape[1])
    regularizacion[-1,-1] = 0
    pesos = np.linalg.solve(z.T @ z + regularizacion, z.T @ np.array([r[1] for r in train]))
    prueba = (np.stack([r[0] for r in test])-media)/escala
    pred = prueba @ pesos[:-1] + pesos[-1] >= .5
    y = np.array([r[1] for r in test])
    salida.mkdir(parents=True, exist_ok=False)
    informe = dict(entrenamiento=len(train), prueba=len(test), sin_grupo=len(list(datos.glob('*/*.mp4')))-len(filas),
                   TP=int(sum((y==1)&(pred==1))), FP=int(sum((y==0)&(pred==1))),
                   FN=int(sum((y==1)&(pred==0))), TN=int(sum((y==0)&(pred==0))),
                   media=media.tolist(), escala=escala.tolist(), pesos=pesos.tolist())
    (salida/'informe.json').write_text(json.dumps(informe, indent=2), encoding='utf-8')
    print({k:v for k,v in informe.items() if k not in ('media','escala')})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('modelo', type=Path)
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument('--entrenar', type=Path)
    modo.add_argument('--video', type=Path)
    a = p.parse_args()
    if a.entrenar:
        entrenar(a.entrenar, a.modelo)
    else:
        cfg = json.loads((a.modelo/'informe.json').read_text(encoding='utf-8'))
        pesos = np.asarray(cfg['pesos'])
        segmentos = []
        for inicio, fin, rasgo in ventanas_rasgos(a.video):
            x = (rasgo-cfg['media'])/cfg['escala']
            puntaje = float(x @ pesos[:-1] + pesos[-1])
            segmentos.append(dict(inicio_s=round(inicio, 3), fin_s=round(fin, 3),
                                  puntaje=puntaje, posible_pelea=puntaje >= .5))
        if not segmentos:
            raise ValueError('No hay ventanas de video analizables')
        print(json.dumps(dict(video=a.video.name,
                              posible_pelea=any(v['posible_pelea'] for v in segmentos),
                              segmentos=segmentos, estado='pendiente_revision_humana')))



if __name__ == '__main__':
    main()

