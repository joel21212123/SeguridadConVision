"""Regla de cruce observada, por ID temporal. No clasifica delitos ni identifica personas."""
from dataclasses import dataclass
import math


def zona_desde_texto(texto):
    try:
        z = tuple(float(v.strip()) for v in texto.split(","))
        if len(z) != 4 or not (0 <= z[0] < z[2] <= 1 and 0 <= z[1] < z[3] <= 1):
            raise ValueError
        return z
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Zona inválida: x1,y1,x2,y2, valores 0..1") from exc


@dataclass
class Estado:
    ultimo: float
    fuera: int = 0
    dentro: int = 0
    preparado: bool = False


class CrucePorID:
    """Exige haber visto el mismo ID fuera de la zona antes de observar su entrada.

    Una primera detección dentro, pérdida de ID o interrupción no equivale a entrada.
    """
    def __init__(self, zona, fuera_min=2, dentro_min=3, gap_max=3.0):
        self.zona = zona_desde_texto(",".join(str(v) for v in zona))
        if min(fuera_min, dentro_min) < 1 or not 0 < gap_max <= 10:
            raise ValueError("Parámetros de cruce inválidos")
        self.fuera_min, self.dentro_min, self.gap_max = fuera_min, dentro_min, gap_max
        self.estados = {}
        self.ultimo = None

    def reiniciar(self):
        self.estados.clear()
        self.ultimo = None

    def actualizar(self, objetos, ahora, ancho, alto):
        if not math.isfinite(ahora) or ancho <= 0 or alto <= 0:
            raise ValueError("Tiempo o dimensiones inválidos")
        if self.ultimo is not None and (ahora < self.ultimo or ahora - self.ultimo > self.gap_max):
            self.reiniciar()
        self.ultimo = ahora
        self.estados = {k: s for k, s in self.estados.items() if ahora - s.ultimo <= self.gap_max}
        eventos = []
        vistos = set()
        x1, y1, x2, y2 = self.zona
        for o in objetos:
            if o.get("clase") != "person":
                continue
            ident = o.get("id")
            caja = o.get("xyxy")
            if type(ident) is not int or ident < 1 or not isinstance(caja, (list, tuple)) or len(caja) != 4:
                continue
            if ident in vistos:
                raise ValueError("ID repetido en el mismo cuadro")
            vistos.add(ident)
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in caja):
                continue
            a, b, c, d = caja
            if not 0 <= a < c <= ancho or not 0 <= b < d <= alto:
                continue
            x, y = (a + c) / (2 * ancho), d / alto
            dentro = x1 <= x <= x2 and y1 <= y <= y2
            s = self.estados.setdefault(ident, Estado(ahora))
            s.ultimo = ahora
            if dentro:
                s.dentro += 1
                s.fuera = 0
                if s.preparado and s.dentro >= self.dentro_min:
                    eventos.append(ident)
                    s.preparado = False
            else:
                s.fuera += 1
                s.dentro = 0
                if s.fuera >= self.fuera_min:
                    s.preparado = True
        # Una ausencia interrumpe la confirmación consecutiva; no cuenta como salida.
        for ident, s in self.estados.items():
            if ident not in vistos:
                s.dentro = s.fuera = 0
        return eventos
