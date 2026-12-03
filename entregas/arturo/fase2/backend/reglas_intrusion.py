"""Reglas independientes de la cámara y del modelo. Se pueden probar sin GPU."""
from dataclasses import dataclass


def dentro_de_zona(pie_x: int, pie_y: int, zona: tuple[float,float,float,float], ancho: int, alto: int) -> bool:
    x1,y1,x2,y2=zona
    return (x1*ancho <= pie_x <= x2*ancho and y1*alto <= pie_y <= y2*alto)


def zona_desde_texto(valor: str) -> tuple[float,float,float,float]:
    try:
        numeros = tuple(float(x.strip()) for x in valor.split(","))
        if len(numeros) != 4:
            raise ValueError
        x1,y1,x2,y2=numeros
        if not (0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
            raise ValueError
        return (x1,y1,x2,y2)
    except (ValueError, TypeError) as exc:
        raise ValueError("Zona inválida: usa x1,y1,x2,y2 con valores 0..1, ej. 0.5,0.2,0.95,0.9") from exc


@dataclass
class DetectorEntrada:
    """Alerta una vez por ocupación; tolera desapariciones cortas de la detección.

    Solo maneja ocupación de la zona, no IDs individuales. El seguimiento por ID
    se implementa aparte en seguimiento_fase2; esta regla no usa identidad.
    """
    cuadros_entrada: int = 3
    cuadros_salida: int = 8
    enfriamiento_segundos: float = 15.0
    ocupada: bool = False
    dentro_consecutivos: int = 0
    fuera_consecutivos: int = 0
    ultima_alerta: float | None = None

    def actualizar(self, persona_dentro: bool, segundo_monotono: float) -> bool:
        if persona_dentro:
            self.dentro_consecutivos += 1
            self.fuera_consecutivos = 0
        else:
            self.fuera_consecutivos += 1
            self.dentro_consecutivos = 0
        if self.ocupada and self.fuera_consecutivos >= self.cuadros_salida:
            self.ocupada = False
        if not self.ocupada and self.dentro_consecutivos >= self.cuadros_entrada:
            self.ocupada = True
            if self.ultima_alerta is None or segundo_monotono - self.ultima_alerta >= self.enfriamiento_segundos:
                self.ultima_alerta = segundo_monotono
                return True
        return False
