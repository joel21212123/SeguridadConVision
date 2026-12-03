"""Prepara referencias de evaluacion y exporta solo etiquetas revisadas por el usuario."""
import hashlib
import json
import shutil
from pathlib import Path

import cv2

RAIZ = Path(__file__).resolve().parent / 'datos/fase_02'
DESTINO = RAIZ / 'dataset_objetos'
MANIFIESTO = DESTINO / 'manifest.json'
CLASES = ['mouse', 'comb', 'fan', 'headphones']
TRADUCCION = ['Mouse', 'Peine', 'Ventilador', 'Audifonos']
SESION = '20261023_230525_026c92ba'
# Cajas trazadas por inspeccion visual de originales, no copiadas de YOLO.
# Son borradores: no se exportan como referencias humanas ni para entrenamiento.
BORRADORES = {
    '50f01299dc1f': [(2, [449, 377, 640, 480]), (3, [163, 185, 493, 469])],
    '9e45889dfb06': [(0, [99, 164, 294, 344]), (2, [428, 389, 640, 480]), (3, [171, 170, 426, 405])],
    '2fc70ca5326e': [(0, [18, 237, 231, 480]), (2, [421, 389, 640, 480]), (3, [165, 172, 419, 390])],
    'e30252b5c8e4': [(1, [268, 176, 590, 426]), (2, [419, 390, 640, 480]), (3, [104, 169, 361, 381])],
}


def guardar(manifiesto, ruta=MANIFIESTO):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix('.tmp')
    temporal.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2), encoding='utf-8')
    temporal.replace(ruta)


def preparar():
    if MANIFIESTO.exists():
        return json.loads(MANIFIESTO.read_text(encoding='utf-8'))
    imagenes = DESTINO / 'images'
    imagenes.mkdir(parents=True, exist_ok=True)
    registros = []
    fuentes = []
    for archivo in (RAIZ / 'evaluaciones' / SESION).glob('*.json'):
        registro = json.loads(archivo.read_text(encoding='utf-8'))
        fuentes.append((registro.get('fecha', ''), archivo, registro))
    for _, archivo, registro in sorted(fuentes):
        original = RAIZ / 'evaluaciones' / registro['original']
        destino = imagenes / f'{archivo.stem}.jpg'
        shutil.copy2(original, destino)
        imagen = cv2.imread(str(destino))
        if imagen is None:
            raise ValueError(f'Imagen ilegible: {destino}')
        alto, ancho = imagen.shape[:2]
        registros.append(dict(id=archivo.stem, imagen=f'images/{destino.name}',
            ancho=ancho, alto=alto, grupo_sesion=SESION, particion='evaluacion_reservada',
            sha256=hashlib.sha256(destino.read_bytes()).hexdigest(),
            estado='pendiente_revision_usuario',
            anotaciones=[dict(clase=c, xyxy=b, origen='borrador_visual_asistente')
                         for c, b in BORRADORES.get(archivo.stem, [])]))
    if not registros:
        raise ValueError('No hay capturas para preparar')
    manifiesto = dict(version=1, clases=CLASES, alcance='Solo mouse, peine, ventilador y audifonos de diadema',
        nota='Referencias parciales provisionales, no ground truth humana. No usar esta sesion para entrenamiento.',
        imagenes=registros)
    guardar(manifiesto)
    return manifiesto


def lineas_yolo(registro, clases=None):
    clases = CLASES if clases is None else clases
    w, h = registro['ancho'], registro['alto']
    lineas = []
    for a in registro['anotaciones']:
        x1, y1, x2, y2 = a['xyxy']
        if not (0 <= a['clase'] < len(clases) and 0 <= x1 < x2 <= w and 0 <= y1 < y2 <= h):
            raise ValueError('Clase o caja fuera de limites')
        lineas.append(f"{a['clase']} {(x1+x2)/(2*w):.6f} {(y1+y2)/(2*h):.6f} {(x2-x1)/w:.6f} {(y2-y1)/h:.6f}")
    return lineas


def exportar_revisadas(manifiesto, destino=None):
    destino = DESTINO if destino is None else Path(destino)
    clases = manifiesto.get('clases', CLASES)
    particion = manifiesto.get('particion', 'evaluacion_reservada')
    revisadas = [r for r in manifiesto['imagenes'] if r['estado'] == 'revisada_por_usuario']
    # Version nueva en cada exportacion para no dejar etiquetas antiguas mezcladas.
    from datetime import datetime
    from uuid import uuid4
    carpeta = destino / 'exportaciones' / (datetime.now().strftime('%Y%m%d_%H%M%S_') + uuid4().hex[:6])
    (carpeta / 'images').mkdir(parents=True)
    (carpeta / 'labels').mkdir()
    for r in revisadas:
        lineas = lineas_yolo(r, clases)
        shutil.copy2(destino / r['imagen'], carpeta / 'images' / f"{r['id']}.jpg")
        (carpeta / 'labels' / f"{r['id']}.txt").write_text('\n'.join(lineas), encoding='utf-8')
    (carpeta / 'classes.txt').write_text('\n'.join(clases), encoding='utf-8')
    guardar(dict(uso=particion, grupo_sesion=manifiesto.get('grupo_sesion'), imagenes=[r['id'] for r in revisadas],
                 advertencia='Mantener sesiones completas separadas entre particiones.'), carpeta / 'exportacion.json')
    return carpeta, len(revisadas)


if __name__ == '__main__':
    m = preparar()
    print('Imagenes:', len(m['imagenes']), '| Borradores:', sum(len(r['anotaciones']) for r in m['imagenes']))
    print('Manifiesto:', MANIFIESTO)
