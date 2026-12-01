"""Comprueba informes y evidencias reales; no evalua precision del detector."""
import argparse
import json
import math
from pathlib import Path

import cv2


def verificar(informe):
    informe = Path(informe).resolve()
    datos = json.loads(informe.read_text(encoding='utf-8'))
    raiz = informe.parent
    fallos, fotos, videos = [], [], []

    def evidencia(base, nombre):
        ruta = (base / nombre).resolve()
        if not ruta.is_relative_to(base.resolve()):
            raise ValueError('Referencia fuera de la carpeta de evidencias')
        return ruta

    if datos.get('error') or datos.get('fotogramas', 0) <= 0:
        fallos.append('La sesion no completo inferencias sin errores')
    if not str(datos.get('dispositivo', '')).startswith('cuda'):
        fallos.append('No se confirmo CUDA')
    for nombre in datos.get('ejemplos_revision', []):
        try:
            registro = json.loads(evidencia(raiz, nombre).read_text(encoding='utf-8'))
            for clave in ('original', 'anotada'):
                ruta = evidencia(raiz, registro[clave])
                imagen = cv2.imread(str(ruta)) if ruta.exists() else None
                if imagen is None:
                    raise ValueError('Foto ausente o ilegible')
            fotos.append(nombre)
        except (OSError, ValueError, KeyError) as exc:
            fallos.append(f'Ejemplo no verificable: {type(exc).__name__}')
    for segmento in datos.get('configuracion', {}).get('segmentos_mp4', []):
        cap = None
        try:
            ruta = evidencia(raiz / datos['id'] / 'videos', segmento['archivo'])
            cap = cv2.VideoCapture(str(ruta)) if ruta.exists() else None
            if cap is None or not cap.isOpened():
                raise ValueError('MP4 ausente o ilegible')
            fps = cap.get(cv2.CAP_PROP_FPS)
            if not math.isfinite(fps) or fps <= 0:
                raise ValueError('FPS de MP4 invalidos')
            cuadros = 0
            while cap.read()[0]:
                cuadros += 1
            if cuadros != segmento['fotogramas'] or cuadros <= 0:
                raise ValueError('No se decodificaron todos los cuadros declarados')
            if abs(cuadros / fps - segmento['duracion_mp4_s']) > 1 / fps + .001:
                raise ValueError('Duracion MP4 inconsistente')
            videos.append(dict(archivo=segmento['archivo'], cuadros_decodificados=cuadros,
                               fps=fps, duracion_s=cuadros / fps))
        except (OSError, ValueError, KeyError) as exc:
            fallos.append(f'Video no verificable: {type(exc).__name__}: {exc}')
        finally:
            if cap is not None:
                cap.release()
    if not fotos:
        fallos.append('Falta al menos una foto original y anotada verificadas')
    if not videos:
        fallos.append('Falta al menos un MP4 verificado completo')
    return dict(sesion=datos.get('id'), estado='correcto' if not fallos else 'incompleto',
                fallos=fallos, fotos_verificadas=fotos, videos_verificados=videos,
                fps_IA=datos.get('fps_promedio'), reconexiones=datos.get('configuracion', {}).get('reconexiones'),
                limitacion='Verifica archivos e inferencia, no precision, estabilidad prolongada ni acceso ZeroTier.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('informe', type=Path)
    args = parser.parse_args()
    resultado = verificar(args.informe)
    salida = args.informe.parent / 'verificaciones' / args.informe.name
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(resultado, ensure_ascii=True, indent=2))
    raise SystemExit(0 if resultado['estado'] == 'correcto' else 1)


if __name__ == '__main__':
    main()
