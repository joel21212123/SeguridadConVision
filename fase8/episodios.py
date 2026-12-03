"""Agrupa observaciones temporales experimentales; no declara hechos ni seguridad."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
from uuid import uuid4


@dataclass
class Episodio:
    id: str
    inicio_ventana: float
    primer_indicio: float
    ultimo_indicio: float
    positivos: int = 1
    negativos: int = 0
    primera_negativa: float | None = None
    confirmado: bool = False


class SeguimientoEpisodio:
    def __init__(self, tipo, min_positivos=2, min_negativos=2, max_gap=25., max_edad=15.):
        self.tipo=tipo
        self.min_positivos=min_positivos
        self.min_negativos=min_negativos
        self.max_gap=max_gap
        self.max_edad=max_edad
        self.epoch=None
        self.ultimo_fin=None
        self.ultimo_estado=None
        self.ultimo_valido=None
        self.actual=None
        self.ultimo_cierre=None

    def _fila(self, accion, e, fin, motivo):
        return {"episodio_id":e.id,"tipo":self.tipo,"epoch":self.epoch,"accion":accion,"motivo":motivo,
                "primera_ventana_inicio":e.inicio_ventana,"primer_indicio_fin":e.primer_indicio,
                "ultimo_indicio_fin":e.ultimo_indicio,"primer_negativo_fin":e.primera_negativa,
                "fin_decision":fin,"duracion_entre_indicios_s":round(max(0,e.ultimo_indicio-e.primer_indicio),3),
                "ventanas_positivas":e.positivos,"negativas_consecutivas":e.negativos,
                "persistencia_observada":e.confirmado,"estado":"experimental_revision_humana"}

    def interrumpir(self, ahora, motivo):
        rows=[]
        if self.actual:
            f=self._fila("fin_no_determinado",self.actual,ahora,motivo)
            self.ultimo_cierre=f
            rows.append(f)
        self.actual=None
        self.ultimo_fin=None
        self.ultimo_estado=None
        self.ultimo_valido=None
        return rows

    def fuente(self, epoch, ahora, video=True):
        if epoch!=self.epoch or not video:
            rows=self.interrumpir(ahora,"cambio_o_perdida_de_fuente")
            self.epoch=epoch
            return rows
        if self.actual and self.ultimo_valido is not None and ahora-self.ultimo_valido>self.max_gap:
            return self.interrumpir(ahora,"sin_observaciones_recientes")
        return []

    def observar(self, epoch, inicio, fin, positivo, ahora):
        rows=self.fuente(epoch,ahora)
        if not all(math.isfinite(x) for x in (inicio,fin,ahora)) or not 0<=inicio<=fin<=ahora or ahora-fin>self.max_edad:
            return rows
        if self.ultimo_fin is not None and fin<=self.ultimo_fin:
            return rows
        if self.ultimo_fin is not None and fin-self.ultimo_fin>self.max_gap:
            rows+=self.interrumpir(ahora,"intervalo_sin_cobertura")
        self.ultimo_fin=fin
        self.ultimo_estado=positivo
        if positivo is None:
            # Un resultado sin cobertura no es un negativo; rompe la confirmación de fin.
            if self.actual:
                self.actual.negativos=0
                self.actual.primera_negativa=None
            return rows
        self.ultimo_valido=fin
        if positivo is True:
            if not self.actual:
                self.actual=Episodio(uuid4().hex,inicio,fin,fin)
                rows.append(self._fila("indicio_inicial",self.actual,ahora,"primera_observacion_positiva"))
            else:
                e=self.actual
                e.ultimo_indicio=fin
                e.positivos+=1
                e.negativos=0;e.primera_negativa=None
            e=self.actual
            if not e.confirmado and e.positivos>=self.min_positivos:
                e.confirmado=True
                rows.append(self._fila("persistencia",e,ahora,"observaciones_positivas_distintas"))
        elif self.actual:
            e=self.actual
            if e.negativos==0:e.primera_negativa=fin
            e.negativos+=1
            if e.negativos>=self.min_negativos:
                f=self._fila("sin_indicio_posterior",e,ahora,"observaciones_negativas_distintas")
                self.ultimo_cierre=f;self.actual=None
                rows.append(f)
        return rows

    def vista(self, ahora):
        if self.actual:
            e=self.actual
            dur=max(0,e.ultimo_indicio-e.primer_indicio)
            if self.ultimo_estado is None or self.ultimo_fin is None or ahora-self.ultimo_fin>self.max_edad:
                return "COBERTURA INSUFICIENTE",f"Ultimo indicio hace {max(0,ahora-e.ultimo_indicio):.0f}s","aviso"
            if e.negativos:
                return "SIN INDICIO POSTERIOR (1/2)",f"Indicios separados {dur:.1f}s; verificando cierre","aviso"
            return ("INDICIO PERSISTENTE" if e.confirmado else "INDICIO AISLADO - REVISAR",
                    f"Entre indicios {dur:.1f}s | {e.positivos} muestras","alto" if e.confirmado else "aviso")
        if self.ultimo_cierre and self.ultimo_cierre["epoch"]==self.epoch and ahora-self.ultimo_cierre["fin_decision"]<=45:
            f=self.ultimo_cierre
            if f["accion"]=="sin_indicio_posterior":
                return "SIN INDICIO POSTERIOR",f"Indicios {f['duracion_entre_indicios_s']:.1f}s | cierre observado","neutro"
            return "FIN NO DETERMINADO","Perdida de cobertura; revisar registro","aviso"
        if self.ultimo_estado is False and self.ultimo_fin is not None and ahora-self.ultimo_fin<=self.max_edad:
            return "SIN INDICIO EN VENTANA","No equivale a escena segura","neutro"
        return "SIN RESULTADO ACTUAL","Esperando cobertura suficiente","aviso"


def fechas_episodio(fila, reloj_mono, reloj_utc):
    """Convierte los tiempos monotónicos a UTC aproximada sin cambiar duración."""
    out=dict(fila)
    for campo in ("primera_ventana_inicio","primer_indicio_fin","ultimo_indicio_fin","primer_negativo_fin","fin_decision"):
        marca=out.pop(campo)
        out[campo+"_utc"]=(reloj_utc+timedelta(seconds=marca-reloj_mono)).astimezone(timezone.utc).isoformat() if marca is not None else None
    return out
