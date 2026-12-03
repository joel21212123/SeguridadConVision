"""Registro de rendimiento y ejemplos pendientes de revision humana."""
import json
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np
import psutil
import torch


class EvaluacionLocal:
    def __init__(self, modelo, fps_objetivo, segundos, confianza, directorio=None):
        self.raiz = Path(directorio) if directorio else Path(__file__).parent / 'datos/fase_02/evaluaciones'
        self.raiz.mkdir(parents=True, exist_ok=True)
        self.id = datetime.now().strftime('%Y%m%d_%H%M%S_') + uuid4().hex[:8]
        self.ruta = self.raiz / f'{self.id}.json'
        self.config = dict(modelo=modelo, fps_objetivo=fps_objetivo,
                           segundos_solicitados=segundos, confianza=confianza)
        self.inicio = time.perf_counter()
        self.fecha = datetime.now().astimezone().isoformat()
        self.total = 0
        self.latencias = deque(maxlen=10000)
        self.muestras = deque(maxlen=3600)
        self.ram_pico = 0
        self.ram_disponible_min = None
        self.ultimo_muestreo = -1
        self.proceso = psutil.Process()
        self.ejemplos = []
        self.dispositivo = None
        self.resolucion = None
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()

    @property
    def fps(self):
        return self.total / max(time.perf_counter() - self.inicio, 0.001)

    def registrar(self, latencia_ms, resultado, frame):
        self.total += 1
        self.dispositivo = str(resultado.boxes.data.device)
        self.resolucion = [frame.shape[1], frame.shape[0]]
        # Primeros tres cuadros: calentamiento, se excluyen de percentiles.
        if self.total > 3:
            self.latencias.append(latencia_ms)
        transcurrido = time.perf_counter() - self.inicio
        if transcurrido - self.ultimo_muestreo >= 1:
            ram = self.proceso.memory_info().rss / 2**20
            disponible = psutil.virtual_memory().available / 2**20
            self.ram_pico = max(self.ram_pico, ram)
            self.ram_disponible_min = disponible if self.ram_disponible_min is None else min(disponible, self.ram_disponible_min)
            self.muestras.append(dict(segundo=round(transcurrido, 2),
                                      fps_promedio=round(self.fps, 2),
                                      ram_proceso_MB=round(ram, 1),
                                      ram_disponible_sistema_MB=round(disponible, 1)))
            self.ultimo_muestreo = transcurrido

    def guardar_ejemplo(self, frame, vista, resultado, tipo, razones=None):
        carpeta = self.raiz / self.id
        carpeta.mkdir(exist_ok=True)
        nombre = uuid4().hex[:12]
        original = carpeta / f'{nombre}_original.jpg'
        anotada = carpeta / f'{nombre}_deteccion.jpg'
        if not cv2.imwrite(str(original), frame) or not cv2.imwrite(str(anotada), vista):
            raise OSError('No se pudieron guardar las evidencias completas')
        detecciones = []
        for caja in resultado.boxes:
            identificador = int(caja.cls.item())
            detecciones.append(dict(clase=resultado.names[identificador],
                                    confianza=float(caja.conf.item()),
                                    xyxy=caja.xyxy[0].tolist()))
        registro = dict(tipo=tipo, estado='pendiente_revision_humana',
                        original=str(original.relative_to(self.raiz)),
                        anotada=str(anotada.relative_to(self.raiz)),
                        predicciones=detecciones, correccion_humana=None,
                        razones_sospecha=razones or [],
                        fecha=datetime.now().astimezone().isoformat())
        ruta = carpeta / f'{nombre}.json'
        ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding='utf-8')
        self.ejemplos.append(str(ruta.relative_to(self.raiz)))
        print('[EJEMPLO]', ruta, flush=True)
        return ruta

    def finalizar(self, motivo, error=None):
        duracion = time.perf_counter() - self.inicio
        datos = dict(id=self.id, fecha=self.fecha, configuracion=self.config,
                     motivo_fin=motivo, error=error, fotogramas=self.total,
                     duracion_segundos=round(duracion, 2),
                     fps_promedio=round(self.total / max(duracion, .001), 2),
                     dispositivo=self.dispositivo, resolucion=self.resolucion,
                     ram_proceso_pico_muestreada_MB=round(self.ram_pico, 1),
                     ram_disponible_sistema_min_muestreada_MB=self.ram_disponible_min,
                     ejemplos_revision=self.ejemplos, muestras=list(self.muestras),
                     precision_evaluada=False,
                     notas=['FPS incluye lectura, inferencia, dibujo y espera del limitador.',
                            'Latencia: lectura, inferencia, dibujo y presentacion, sin espera del limitador; excluye tres cuadros iniciales.',
                            'Percentiles: ultimos 10000 cuadros; muestras RAM: ultimos 3600 segundos.',
                            'Memoria PyTorch no incluye todo el contexto CUDA. Sin etiquetas humanas no se mide precision.'])
        if self.latencias:
            datos['latencia_ms_mediana'] = round(float(np.median(self.latencias)), 2)
            datos['latencia_ms_p95'] = round(float(np.percentile(self.latencias, 95)), 2)
        if torch.cuda.is_available():
            datos['gpu'] = torch.cuda.get_device_name(0)
            datos['VRAM_PyTorch_pico_asignada_MB'] = round(torch.cuda.max_memory_allocated() / 2**20, 1)
            datos['VRAM_PyTorch_reservada_MB'] = round(torch.cuda.memory_reserved() / 2**20, 1)
        self.ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf-8')
        print('[INFORME]', self.ruta, flush=True)
        print('[RESULTADO]', datos['fotogramas'], 'cuadros |', datos['fps_promedio'], 'FPS |', motivo, flush=True)
        return datos
