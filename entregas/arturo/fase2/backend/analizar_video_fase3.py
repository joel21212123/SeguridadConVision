"""Analiza un MP4 local en CUDA y guarda candidatos con tiempos del video."""
import argparse
import json
from pathlib import Path
from uuid import uuid4

import cv2
from PIL import Image

from dataset_objetos import RAIZ
from grounding_dino_local import DetectorDino
from probar_dino_archivos import PROMPTS_SEPARADOS


def analizar(ruta, modelo, carpeta, intervalo=1.0, umbral=.35):
    captura = cv2.VideoCapture(str(ruta))
    try:
        fps = captura.get(cv2.CAP_PROP_FPS)
        if not captura.isOpened() or not 0 < fps < float('inf'):
            raise ValueError('Video ilegible o sin frecuencia válida')
        salto = max(1, round(fps * intervalo))
        carpeta.mkdir(parents=True, exist_ok=False)
        informe = dict(video=ruta.name, fps_origen=fps, intervalo_s=salto/fps,
                       umbral=umbral, muestras=0, eventos=[])
        numero = 0
        while captura.grab():
            if numero % salto == 0:
                ok, cuadro = captura.retrieve()
                if not ok:
                    raise OSError(f'No se pudo decodificar el cuadro {numero}')
                imagen = Image.fromarray(cv2.cvtColor(cuadro, cv2.COLOR_BGR2RGB))
                indicios = [d for consulta in PROMPTS_SEPARADOS
                            for d in modelo.detectar(imagen, umbral, consulta) if d['indicio']]
                informe['muestras'] += 1
                if indicios:
                    foto = f'cuadro_{numero:08d}.jpg'
                    if not cv2.imwrite(str(carpeta/foto), cuadro):
                        raise OSError(f'No se pudo guardar {foto}')
                    informe['eventos'].append(dict(tiempo_s=round(numero/fps, 3),
                        cuadro=numero, evidencia=foto, detecciones=indicios,
                        estado='pendiente_revision_humana'))
            numero += 1
        if not informe['muestras']:
            raise ValueError('El video no contiene cuadros legibles')
        informe['cuadros_leidos'] = numero
        destino = carpeta/'informe.json'
        destino.write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding='utf-8')
        return destino
    finally:
        captura.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--intervalo', type=float, default=1.0)
    parser.add_argument('--umbral', type=float, default=.35)
    parser.add_argument('--salida', type=Path)
    args = parser.parse_args()
    if not 0 < args.intervalo < float('inf') or not 0 < args.umbral <= 1:
        parser.error('Intervalo positivo y umbral entre 0 y 1')
    ruta = args.video.resolve(strict=True)
    destino = args.salida.resolve() if args.salida else RAIZ/'fase3_video'/uuid4().hex[:12]
    print(analizar(ruta, DetectorDino(), destino, args.intervalo, args.umbral))


if __name__ == '__main__':
    main()
