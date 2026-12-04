"""Notificaciones locales a partir de observaciones reales. Sin envío externo."""
from collections import deque
from datetime import datetime, timezone
from uuid import uuid4


TITULOS={"agresion":"Posible agresión","caidas":"Posible caída","armas":"Posible arma visible","acceso":"Actividad en acceso"}


class CentroAlertas:
    def __init__(self, capacidad=100):
        self.sesion=uuid4().hex[:12]
        self.historial=deque(maxlen=capacidad)
        self.secuencia=0
        self.pendientes=deque(maxlen=24);self.actual_toast=None;self.hasta=0.
        self.canales={}
        self.ultimo={}
        self.epoch=None

    def nueva(self,titulo,detalle,nivel,ahora,*,tipo="observacion",hora=None):
        self.secuencia+=1
        item={"id":f"{self.sesion}-{self.secuencia}","numero":self.secuencia,"tipo":tipo,
              "titulo":str(titulo)[:100],"detalle":str(detalle)[:360],"nivel":nivel,
              "hora_utc":hora or datetime.now(timezone.utc).isoformat(),
              "experimental":True}
        self.historial.append((ahora,item))
        self.pendientes.append((ahora,item))
        return item

    def cambiar_fuente(self,epoch):
        if epoch!=self.epoch:
            self.epoch=epoch
            self.canales.clear()
            self.ultimo.clear()

    def condicion(self,canal,clave,titulo,detalle,nivel,ahora,*,espera=10.):
        """Una notificación por transición; nunca repetir por cada cuadro del visor."""
        if clave is None:
            self.canales.pop(canal,None)
            return None
        if self.canales.get(canal)==clave:return None
        self.canales[canal]=clave
        k=(canal,clave)
        if ahora-self.ultimo.get(k,float("-inf"))<espera:return None
        self.ultimo[k]=ahora
        # Mantener también acotadas las claves variables (por ejemplo categorías acústicas).
        if len(self.ultimo)>256:
            self.ultimo=dict(sorted(self.ultimo.items(),key=lambda x:x[1])[-128:])
        return self.nueva(titulo,detalle,nivel,ahora,tipo=canal)

    def episodio(self,fila,ahora):
        tipo=fila["tipo"];base=TITULOS.get(tipo,tipo)
        accion=fila["accion"];dur=float(fila["duracion_entre_indicios_s"])
        if accion=="indicio_inicial":
            titulo=f"{base}: primer indicio";detalle="Primera observación positiva. Requiere revisión humana.";nivel="aviso"
        elif accion=="persistencia":
            titulo=f"{base}: indicio persistente";detalle=f"{fila['ventanas_positivas']} observaciones positivas; {dur:.1f} s entre indicios. Revisar contexto.";nivel="alto"
        elif accion=="sin_indicio_posterior":
            titulo=f"{base}: cese observado";detalle=f"{dur:.1f} s entre primera y última señal positiva; dos observaciones posteriores sin indicio. No confirma calma.";nivel="info"
        else:
            titulo=f"{base}: fin no determinado";detalle=f"{dur:.1f} s entre indicios. Interrupción o cobertura insuficiente; no se confirma el final.";nivel="aviso"
        return self.nueva(titulo,detalle,nivel,ahora,tipo=tipo,hora=fila.get("fin_decision_utc"))

    def recientes(self,n=100):
        return [dict(r) for _,r in list(self.historial)[-n:]][::-1]

    def toast(self,ahora):
        if self.actual_toast is not None and ahora<self.hasta:return dict(self.actual_toast)
        self.actual_toast=None
        while self.pendientes:
            t,item=self.pendientes.popleft()
            if 0<=ahora-t<=60:
                self.actual_toast=item;self.hasta=ahora+3.5
                return dict(item)
        return None
