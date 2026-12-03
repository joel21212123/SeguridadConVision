"""Captura de ultimo cuadro y MP4 con reloj real para la Fase 2."""
import json
import math
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from urllib.parse import urlsplit

os.environ.setdefault('OPENCV_LOG_LEVEL','SILENT')
import cv2


class FuenteReciente:
    def __init__(self, origen):
        self.origen = origen
        self.red = urlsplit(origen).scheme.lower() in ('http','https','rtsp','rtsps')
        self.archivo = not self.red and not origen.isdecimal()
        self.lock = threading.Lock()
        self.parar = threading.Event()
        self.frame = None
        self.secuencia = 0
        self.recibido = 0.
        self.estado = 'conectando'
        self.reconexiones = 0
        self.hilo = threading.Thread(target=self._ejecutar,daemon=True)

    def iniciar(self):
        self.hilo.start()
        return self

    def _estado(self, estado):
        with self.lock:
            self.estado = estado
            if estado != 'video':
                self.frame = None

    def _abrir(self):
        if self.red:
            if hasattr(cv2,'setLogLevel'):
                cv2.setLogLevel(0)  # API disponible en OpenCV 4; OpenCV 5 usa el entorno.
            return cv2.VideoCapture(self.origen,cv2.CAP_FFMPEG,
                [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,5000,cv2.CAP_PROP_READ_TIMEOUT_MSEC,3000])
        if self.origen.isdecimal():
            cap=cv2.VideoCapture(int(self.origen),cv2.CAP_DSHOW)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH,640);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
            return cap
        return cv2.VideoCapture(self.origen)

    def _ejecutar(self):
        try:
            while not self.parar.is_set():
                cap=self._abrir()
                try:
                    if not cap.isOpened():
                        self._estado('error' if self.archivo else 'reconectando')
                        if self.archivo:
                            return
                    else:
                        fps=cap.get(cv2.CAP_PROP_FPS)
                        periodo=1/fps if self.archivo and math.isfinite(fps) and 1<=fps<=120 else 0
                        siguiente=time.monotonic()
                        while not self.parar.is_set():
                            ok,imagen=cap.read()
                            if not ok or imagen is None:
                                if self.archivo:
                                    # Conserva el ultimo cuadro, procesable una vez antes de terminar.
                                    with self.lock:
                                        self.estado='fin_archivo'
                                    return
                                self._estado('reconectando');break
                            if periodo:
                                if self.parar.wait(max(0,siguiente-time.monotonic())):
                                    break
                                siguiente+=periodo
                            with self.lock:
                                self.frame=imagen
                                self.recibido=time.monotonic()
                                self.secuencia+=1
                                self.estado='video'
                finally:
                    cap.release()
                if not self.parar.is_set():
                    self.reconexiones+=1
                    self.parar.wait(1)
        except Exception:
            self._estado('error')

    def vista(self):
        with self.lock:
            estado=self.estado
            if self.frame is not None and time.monotonic()-self.recibido>3:
                estado='sin_video_reciente'
            imagen=self.frame.copy() if estado in ('video','fin_archivo') and self.frame is not None else None
            return imagen,self.secuencia,self.recibido,estado

    def cerrar(self):
        self.parar.set()
        self.hilo.join(timeout=9)


class GrabadorTiempoReal:
    def __init__(self, carpeta, fps=10, limite=120):
        if not 1<=fps<=30 or not 1<=limite<=3600:
            raise ValueError('FPS o limite de grabacion invalidos')
        self.carpeta=Path(carpeta)
        self.fps=fps;self.limite=limite
        self.escritor=None
        self.ultima=None
        self.inicio=0.;self.ultimo=0.;self.cantidad=0;self.repetidos=0
        self.ruta=None;self.tamano=None

    @property
    def activa(self):
        return self.escritor is not None

    def iniciar(self, frame, ahora):
        if self.activa:
            raise RuntimeError('Ya hay una grabacion activa')
        self.carpeta.mkdir(parents=True,exist_ok=True)
        nombre=datetime.now().strftime('%Y%m%d_%H%M%S_')+uuid4().hex[:8]
        self.ruta=self.carpeta/f'{nombre}_ia.mp4'
        self.tamano=(frame.shape[1],frame.shape[0])
        escritor=cv2.VideoWriter(str(self.ruta),cv2.VideoWriter_fourcc(*'mp4v'),self.fps,self.tamano)
        if not escritor.isOpened():
            escritor.release();raise OSError('No se pudo abrir el escritor MP4')
        self.escritor=escritor
        self.inicio=ahora;self.ultimo=ahora;self.cantidad=0;self.repetidos=0
        self.ultima=frame.copy()
        self._escribir(frame)

    def _escribir(self, frame, repetido=False):
        if (frame.shape[1],frame.shape[0])!=self.tamano:
            frame=cv2.resize(frame,self.tamano)
        self.escritor.write(frame)
        self.cantidad+=1
        self.repetidos+=int(repetido)

    def escribir(self, frame, ahora):
        if not self.activa:
            return None
        if ahora-self.ultimo>1.5:
            return self.detener('interrupcion_de_fotogramas',self.ultimo)
        if ahora-self.inicio>=self.limite:
            return self.detener('limite_de_tiempo',self.inicio+self.limite)
        objetivo=int((ahora-self.inicio)*self.fps)
        while self.cantidad<objetivo:
            self._escribir(self.ultima,True)
        if self.cantidad==objetivo:
            self._escribir(frame)
        self.ultima=frame.copy();self.ultimo=ahora
        return None

    def detener(self, motivo='usuario', ahora=None):
        if not self.activa:
            return None
        fin=self.ultimo if ahora is None else ahora
        objetivo=min(math.ceil(max(0,fin-self.inicio)*self.fps),int(self.limite*self.fps))
        while self.cantidad<objetivo:
            self._escribir(self.ultima,True)
        self.escritor.release();self.escritor=None
        datos=dict(archivo=self.ruta.name,fps=self.fps,fotogramas=self.cantidad,
            duracion_mp4_s=self.cantidad/self.fps,duracion_reloj_s=max(0,fin-self.inicio),
            fotogramas_repetidos=self.repetidos,motivo=motivo,
            nota='Repite el ultimo cuadro entre llegadas cortas; corta el segmento ante interrupciones mayores de 1.5s.')
        self.ruta.with_suffix('.json').write_text(json.dumps(datos,indent=2),encoding='utf-8')
        return datos
