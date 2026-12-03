"""Recoleccion guiada de ejemplos nuevos. No ejecuta IA ni inventa etiquetas."""
import argparse
import hashlib
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np

from dataset_objetos import guardar
from camara import abrir_camara

CLASES = ['mouse', 'comb', 'fan', 'headphones', 'cell phone', 'remote control']
NOMBRES = ['Mouse', 'Peine', 'Ventilador', 'Audifonos', 'Celular', 'Control remoto']
RAIZ = Path(__file__).resolve().parent / 'datos/fase_02/recoleccion'


class Recoleccion:
    def __init__(self, particion, raiz=RAIZ):
        if particion not in ('entrenamiento', 'validacion'):
            raise ValueError('Particion no admitida')
        self.sesion = datetime.now().strftime('%Y%m%d_%H%M%S_') + uuid4().hex[:8]
        self.carpeta = Path(raiz) / self.sesion
        (self.carpeta / 'images').mkdir(parents=True)
        self.ruta = self.carpeta / 'manifest.json'
        self.datos = dict(version=1, clases=CLASES, traduccion=NOMBRES,
            particion=particion, grupo_sesion=self.sesion,
            nota='La clase objetivo es una indicacion, no una caja verificada. Revisar todos los objetos de estas seis clases antes de exportar.',
            imagenes=[])
        self.miniaturas = {}
        self.ultimo = None
        guardar(self.datos, self.ruta)

    def capturar(self, frame, clase, ahora):
        if clase not in range(len(CLASES)):
            raise ValueError('Clase no admitida')
        if self.ultimo is not None and ahora - self.ultimo < 2:
            return False, 'Espera 2 segundos y cambia el angulo'
        if len(self.datos['imagenes']) >= 60:
            return False, 'Limite de 60 imagenes por sesion'
        cantidad = sum(r['clase_objetivo'] == clase for r in self.datos['imagenes'])
        if cantidad >= 20:
            return False, 'Limite de 20 imagenes de esta clase; cambia de objeto'
        miniatura = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (64,48))
        anteriores = self.miniaturas.get(clase, [])
        if any(float(np.abs(miniatura.astype(np.float32)-p.astype(np.float32)).mean()) < 3 for p in anteriores):
            return False, 'Vista muy parecida: cambia angulo, distancia o fondo'
        identificador = uuid4().hex[:12]
        ruta = self.carpeta / 'images' / f'{identificador}.jpg'
        if not cv2.imwrite(str(ruta), frame):
            raise OSError('No se pudo guardar la imagen')
        registro = dict(id=identificador, imagen=f'images/{ruta.name}',
            ancho=frame.shape[1], alto=frame.shape[0], grupo_sesion=self.sesion,
            particion=self.datos['particion'], clase_objetivo=clase,
            fecha=datetime.now().astimezone().isoformat(),
            sha256=hashlib.sha256(ruta.read_bytes()).hexdigest(),
            estado='pendiente_revision_usuario', anotaciones=[])
        self.datos['imagenes'].append(registro)
        guardar(self.datos, self.ruta)
        self.miniaturas.setdefault(clase, []).append(miniatura)
        self.ultimo = ahora
        return True, f'Guardada {len(self.datos["imagenes"])}/60: {NOMBRES[clase]}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--particion', choices=['entrenamiento','validacion'], default='entrenamiento')
    parser.add_argument('--segundos', type=float, default=0)
    args = parser.parse_args()
    if args.segundos < 0 or not np.isfinite(args.segundos):
        parser.error('Duracion invalida')
    cap = abrir_camara('0')
    titulo = 'Recolectar objetos | 1-6 clase | S foto | B rafaga | Q salir'
    datos = None
    try:
        if not cap.isOpened():
            raise RuntimeError('La webcam esta ocupada o no disponible')
        datos = Recoleccion(args.particion)
        print('[SESION]',datos.ruta,flush=True)
        print('[CONTROLES] 1 Mouse 2 Peine 3 Ventilador 4 Audifonos 5 Celular 6 Control',flush=True)
        print('[CONTROLES] S foto | B captura automatica cada 3s ON/OFF | Q salir',flush=True)
        cv2.namedWindow(titulo,cv2.WINDOW_AUTOSIZE)
        clase = 0
        automatica = False
        proximo = 0
        mensaje = 'Muestra un objeto y pulsa S; las fotos necesitan etiquetado despues'
        inicio = time.monotonic()
        primera = True
        while not args.segundos or time.monotonic()-inicio < args.segundos:
            ok,frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError('La webcam no entrego imagen')
            vista = cv2.copyMakeBorder(frame,110,0,0,0,cv2.BORDER_CONSTANT,value=(25,25,25))
            lineas = [f'{args.particion} | {NOMBRES[clase]} | fotos {len(datos.datos["imagenes"])}/60 | Auto: {"ON" if automatica else "OFF"}',
                '1 Mouse  2 Peine  3 Ventilador  4 Audifonos  5 Celular  6 Control',
                'S foto | B automaticas (3s) | Q salir. Cambia angulo, luz y fondo.',mensaje]
            for i,linea in enumerate(lineas):
                cv2.putText(vista,linea,(6,22+i*25),cv2.FONT_HERSHEY_SIMPLEX,.43,(255,255,255),1)
            cv2.imshow(titulo,vista)
            if primera:
                print('[OK] Recolector abierto. No carga modelos; captura automatica OFF.',flush=True)
                primera=False
            tecla = cv2.waitKey(30)&0xff
            ahora = time.monotonic()
            if tecla in (27,ord('q')) or cv2.getWindowProperty(titulo,cv2.WND_PROP_VISIBLE)<1:
                break
            if ord('1') <= tecla <= ord('6'):
                clase = tecla-ord('1'); proximo=ahora+3
            if tecla==ord('b'):
                automatica=not automatica;proximo=ahora+3
                mensaje='Automaticas activadas' if automatica else 'Automaticas pausadas'
            if tecla==ord('s') or (automatica and ahora>=proximo):
                guardada,mensaje=datos.capturar(frame,clase,ahora)
                proximo=ahora+3
                if guardada:
                    print('[FOTO]',mensaje,flush=True)
                if len(datos.datos['imagenes'])>=60:
                    automatica=False
    finally:
        cap.release();cv2.destroyAllWindows()
        if datos:
            guardar(datos.datos,datos.ruta)
            print('[FIN]',len(datos.datos['imagenes']),'fotos:',datos.ruta,flush=True)


if __name__=='__main__':
    main()
