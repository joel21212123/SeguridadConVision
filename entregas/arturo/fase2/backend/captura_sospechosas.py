"""Selecciona candidatos para revision; no determina si una prediccion es falsa."""


def iou(a, b):
    inter = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    area_a = max(0, a[2] - a[0]) * max(0, a[3] - a[1])
    area_b = max(0, b[2] - b[0]) * max(0, b[3] - b[1])
    return inter / max(area_a + area_b - inter, 1e-9)


class CapturaSospechosas:
    def __init__(self, intervalo=.5, enfriamiento=15., maximo=20,
                 confianza_baja=.55, repeticion=120.):
        self.intervalo = intervalo
        self.enfriamiento = enfriamiento
        self.maximo = maximo
        self.confianza_baja = confianza_baja
        self.repeticion = repeticion
        self.guardadas = 0
        self.ultimo_analisis = None
        self.ultimo_guardado = None
        self.anteriores = []
        self.historial = {}

    def reiniciar_comparacion(self):
        self.anteriores = []
        self.ultimo_analisis = None

    def analizar(self, detecciones, ahora):
        # No conserva fotogramas ni procesa cajas en cada cuadro de video.
        if self.guardadas >= self.maximo:
            return []
        if self.ultimo_analisis is not None and ahora - self.ultimo_analisis < self.intervalo:
            return []
        previas = self.anteriores if self.ultimo_analisis is not None and ahora - self.ultimo_analisis <= 2 else []
        self.anteriores = detecciones
        self.ultimo_analisis = ahora
        razones = []
        usados = set()
        for actual in detecciones:
            coincidencias = [(iou(actual['xyxy'], anterior['xyxy']), i, anterior)
                              for i, anterior in enumerate(previas) if i not in usados]
            if not coincidencias:
                continue
            parecido, indice, anterior = max(coincidencias, key=lambda c: c[0])
            if parecido < .65:
                continue
            usados.add(indice)
            if anterior['clase'] != actual['clase']:
                razones.append(dict(motivo='cambio_de_etiqueta_en_zona_similar',
                                    anterior=anterior, actual=actual))
            elif actual['confianza'] < self.confianza_baja and anterior['confianza'] < self.confianza_baja:
                razones.append(dict(motivo='confianza_baja_persistente', actual=actual))
        if self.ultimo_guardado is not None and ahora - self.ultimo_guardado < self.enfriamiento:
            return []
        # Evita repetir continuamente el mismo motivo y etiqueta en una sesion.
        return [r for r in razones if ahora - self.historial.get(self._clave(r), -float('inf')) >= self.repeticion]

    @staticmethod
    def _clave(razon):
        return razon['motivo'], razon['actual']['clase']

    def confirmar_guardado(self, razones, ahora):
        self.guardadas += 1
        self.ultimo_guardado = ahora
        for razon in razones:
            self.historial[self._clave(razon)] = ahora
