"""ByteTrack por clase sobre las cajas finales, sin cambiar las detecciones.

IDs temporales de una sesión: no identificación personal ni seguimiento entre cámaras.
"""
from collections import deque
from types import SimpleNamespace

import cv2
import numpy as np
from ultralytics.trackers.byte_tracker import BYTETracker


class SeguimientoObjetos:
    def __init__(self, fps=10, retencion_s=1.5):
        self.args = SimpleNamespace(track_high_thresh=.4, track_low_thresh=.1,
                                    new_track_thresh=.4, track_buffer=max(1, round(fps * retencion_s)),
                                    match_thresh=.8, fuse_score=True)
        self.retencion_s = retencion_s
        self.siguiente_id = 1
        self.reinicios = 0
        self.ultimo_tiempo = None
        self.trackers = {}
        self.identidades = {}
        self.trayectorias = {}
        self.cuadros_con_ids = 0

    def reiniciar(self):
        if self.trackers:
            self.reinicios += 1
        self.trackers.clear()
        self.identidades.clear()
        self.trayectorias.clear()
        self.ultimo_tiempo = None

    def actualizar(self, resultado, ahora):
        if self.ultimo_tiempo is not None and ahora - self.ultimo_tiempo > self.retencion_s:
            self.reiniciar()
        self.ultimo_tiempo = ahora
        cajas = resultado.boxes.cpu().numpy()
        clases = set(int(x) for x in cajas.cls)
        salida = []
        vivos = set()
        for clase in sorted(set(self.trackers) | clases):
            if clase not in self.trackers:
                self.trackers[clase] = BYTETracker(self.args)
            tracker = self.trackers[clase]
            indices = np.flatnonzero(cajas.cls == clase)
            tracks = tracker.update(cajas[indices], resultado.orig_img)
            for fila in tracks:
                local_id = int(fila[4])
                clave = (clase, local_id)
                if clave not in self.identidades:
                    self.identidades[clave] = self.siguiente_id
                    self.siguiente_id += 1
                identificador = self.identidades[clave]
                indice = int(indices[int(fila[-1])])
                xyxy = cajas.xyxy[indice].tolist()
                centro = (round((xyxy[0] + xyxy[2]) / 2), round((xyxy[1] + xyxy[3]) / 2))
                self.trayectorias.setdefault(identificador, deque(maxlen=30)).append(centro)
                salida.append(dict(id=identificador, indice=indice, clase=resultado.names[clase],
                                   confianza=float(cajas.conf[indice]), xyxy=xyxy,
                                   trayectoria=list(self.trayectorias[identificador])))
            vivos.update((clase, t.track_id) for t in tracker.tracked_stracks + tracker.lost_stracks)
            if not tracker.tracked_stracks and not tracker.lost_stracks:
                del self.trackers[clase]
        self.identidades = {k: v for k, v in self.identidades.items() if k in vivos}
        ids_vivos = set(self.identidades.values())
        self.trayectorias = {k: v for k, v in self.trayectorias.items() if k in ids_vivos}
        if salida:
            self.cuadros_con_ids += 1
        return sorted(salida, key=lambda x: x['indice'])

    def resumen(self):
        return dict(algoritmo='ByteTrack por clase', ids_emitidos=self.siguiente_id - 1,
                    cuadros_con_ids=self.cuadros_con_ids, reinicios_por_corte=self.reinicios,
                    retencion_s=self.retencion_s, trayectoria_max_puntos=30,
                    limite='IDs temporales; no identidad real, ReID ni continuidad entre camaras. Puede cambiar IDs en cruces u oclusiones.')


def dibujar_seguimiento(imagen, objetos):
    for objeto in objetos:
        puntos = np.asarray(objeto['trayectoria'], dtype=np.int32)
        if len(puntos) > 1:
            cv2.polylines(imagen, [puntos.reshape(-1, 1, 2)], False, (255, 180, 50), 2)
        x, y = map(round, objeto['xyxy'][:2])
        texto = f"ID {objeto['id']}"
        y = min(imagen.shape[0] - 8, max(18, y + 22))
        cv2.putText(imagen, texto, (max(0, x + 4), y), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 4)
        cv2.putText(imagen, texto, (max(0, x + 4), y), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1)
