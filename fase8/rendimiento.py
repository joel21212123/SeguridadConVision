"""Políticas de latencia del visor. No cambian los umbrales de los modelos."""
from dataclasses import dataclass
from queue import Empty, Full
import math


@dataclass(frozen=True)
class Perfil:
    nombre: str
    imgsz: int
    fps_objetos: float
    fps_visor: float
    intervalo_modelos: float
    hilos: int
    rotar_modelos: bool


def perfil(nombre, dispositivo, imgsz=None, fps_objetos=None, fps_visor=None,
           intervalo_modelos=None, hilos=None):
    if nombre == "auto":
        nombre = "equilibrado" if dispositivo == "cuda" else "ligero"
    base = {
        "ligero": (320, 1.5, 14., 8., 2, True),
        "equilibrado": (416, 3., 20., 6., 2, False),
        "potente": (640, 5., 24., 6., 4, False),
        "rapido": (416, 8., 26., 6., 3, False) if dispositivo == "cuda" else (320, 4., 20., 8., 2, True),
    }[nombre]
    v = tuple(d if o is None else o for o, d in zip(
        (imgsz, fps_objetos, fps_visor, intervalo_modelos, hilos), base[:5]))
    if (v[0] not in (320,416,640) or not all(math.isfinite(i) for i in v)
            or not .5 <= v[1] <= 10 or not 10 <= v[2] <= 30
            or not 6 <= v[3] <= 60 or not 1 <= v[4] <= 8):
        raise ValueError("Configuración de rendimiento inválida")
    return Perfil(nombre, *v, base[5])


def ofrecer_reciente(cola, tarea):
    """Cola de un elemento: sustituir el pendiente, nunca acumular atraso."""
    try:
        cola.put_nowait(tarea)
    except Full:
        try:
            cola.get_nowait()
        except Empty:
            pass
        cola.put_nowait(tarea)


def modo_imagen(epoch, seq, estado_objetos, ahora):
    """No dibuja cajas de un fotograma sobre otro ni sustituye el video vivo."""
    if (estado_objetos.get("epoch") != epoch or estado_objetos.get("imagen") is None
            or ahora - estado_objetos.get("final", 0.) > 3):
        return "vivo"
    if estado_objetos.get("seq") == seq:
        return "exacto"
    return "miniatura"


def etapa_siguiente(etapas, indice):
    """Rotación determinista para CPU; cada candidato recibe una ventana nueva."""
    if not etapas:
        return (), indice
    return (etapas[indice % len(etapas)],), (indice + 1) % len(etapas)


def ventana_reciente(epoch, ep_tarea, ahora, fin, max_edad=3.0):
    return epoch == ep_tarea and 0 <= ahora-fin <= max_edad
