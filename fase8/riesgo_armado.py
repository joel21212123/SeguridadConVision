"""Señales recientes de revisión; no identifican personas, delitos ni intención."""
from dataclasses import dataclass
import math


@dataclass
class PersistenciaArma:
    anterior: float | None = None
    epoch: int | None = None

    def observar(self, epoch, recibido, positivo, gap=3.0):
        if self.epoch != epoch:
            self.anterior=None
            self.epoch=epoch
        anterior=self.anterior
        self.anterior=recibido if positivo else None
        persistente=bool(positivo and anterior is not None and 0<recibido-anterior<=gap)
        return persistente, anterior if persistente else recibido


def _vigente(r, epoch, ahora, max_edad):
    if not r or r.get("epoch")!=epoch:
        return False
    ini,fin=r.get("inicio"),r.get("final")
    return (isinstance(ini,(float,int)) and isinstance(fin,(float,int))
            and math.isfinite(ini) and math.isfinite(fin) and 0<=ini<=fin<=ahora
            and ahora-fin<=max_edad)


def _positivo(r, epoch, ahora, edad):
    return bool(_vigente(r,epoch,ahora,edad) and not r["item"].get("error")
                and r["item"].get("indicio") is True)


def _coinciden(a,b,tolerancia=2.0):
    # Recepción aproximada; no atribuye sonidos a objetos/personas.
    return max(a["inicio"],b["inicio"])-min(a["final"],b["final"])<=tolerancia


def evaluar_riesgo(epoch, ahora, video, resultados, audio):
    """La coincidencia requiere ventanas recientes y fuente de audio de la cámara."""
    arma=resultados.get("armas")
    agresion=resultados.get("agresion")
    arma_ok=video and _positivo(arma,epoch,ahora,5.)
    agresion_ok=video and _positivo(agresion,epoch,ahora,15.)
    disparo=bool(audio.get("modo")=="camara" and _vigente(audio,epoch,ahora,5.)
                 and audio.get("score") is not None and audio["score"]>=.6)
    persistente=arma_ok and arma["item"].get("persistente") is True
    if persistente and agresion_ok and _coinciden(arma,agresion):
        return dict(tipo="arma_agresion",linea="POSIBLE ASALTO - REVISAR",detalle="Arma persistente + agresion (EXP)",nivel="alto")
    if persistente and disparo and _coinciden(arma,audio):
        return dict(tipo="arma_disparo",linea="RIESGO ARMADO - REVISAR",detalle="Arma + sonido compatible (EXP)",nivel="alto")
    if disparo and agresion_ok and _coinciden(audio,agresion):
        return dict(tipo="agresion_sonido",linea="POSIBLE ASALTO - REVISAR",detalle="Agresion + sonido compatible (EXP)",nivel="alto")
    if disparo:
        return dict(tipo="sonido",linea="REVISAR POSIBLE DISPARO",detalle="Sonido de camara; no confirma disparo",nivel="alto")
    if arma_ok:
        return dict(tipo="arma",linea="REVISAR POSIBLE ARMA",detalle="Candidato EXP; no confirma robo",nivel="aviso")
    return dict(tipo=None,linea="SIN INDICIO ARMADO RECIENTE" if video else "SIN VIDEO RECIENTE",
                detalle="No equivale a ausencia de riesgo",nivel="neutro")
