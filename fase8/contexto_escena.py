"""Contexto geométrico de IDs temporales; sin identidad, delito ni intención."""
from collections import defaultdict
import math

VEHICULOS={"car","motorcycle","bus","truck","bicycle","train"}
PERSONA="person"


def _caja(o,w,h):
    try:
        x1,y1,x2,y2=map(float,o["xyxy"])
        if not all(math.isfinite(x) for x in (x1,y1,x2,y2)) or not 0<=x1<x2<=w or not 0<=y1<y2<=h:return None
        return x1,y1,x2,y2
    except (KeyError,TypeError,ValueError):return None


def _cerca(a,b):
    ax=(a[0]+a[2])/2;ay=(a[1]+a[3])/2
    bx=(b[0]+b[2])/2;by=(b[1]+b[3])/2
    altura=min(a[3]-a[1],b[3]-b[1])
    return altura>0 and math.hypot(ax-bx,ay-by)<=.8*altura


class ContextoEscena:
    def __init__(self):
        self.epoch=None
        self.anteriores={}
        self.entradas={}
        self.movieron={}
        self.parados=defaultdict(int)
        self.ultimo=None

    def observar(self, epoch, tiempo, tracks, clases, w,h, cruces=()):
        if epoch!=self.epoch or (self.ultimo is not None and tiempo-self.ultimo>3):
            self.anteriores.clear();self.entradas.clear();self.movieron.clear();self.parados.clear()
        self.epoch=epoch;self.ultimo=tiempo
        personas=sum(c==PERSONA for c in clases)
        vehiculos=sum(c in VEHICULOS for c in clases)
        actual={};mov_personas=mov_vehiculos=0
        for o in tracks:
            box=_caja(o,w,h)
            if not box:continue
            ident=o.get("id")
            if type(ident) is not int:continue
            clase=o.get("clase")
            x=(box[0]+box[2])/2/w;y=box[3]/h
            previo=self.anteriores.get(ident)
            en_mov=False;medido=False
            if previo and previo[0]==clase and 0<tiempo-previo[1]<=3:
                dt=tiempo-previo[1]
                velocidad=math.hypot(x-previo[2],y-previo[3])/dt
                en_mov=velocidad>=.012
                medido=True
            if en_mov:
                self.movieron[ident]=tiempo
                self.parados[ident]=0
                mov_personas+=int(clase==PERSONA);mov_vehiculos+=int(clase in VEHICULOS)
            elif medido:
                self.parados[ident]+=1
            else:self.parados[ident]=0
            actual[ident]=(clase,tiempo,x,y,box,medido)
        for ident in cruces:
            if ident in actual and actual[ident][0]==PERSONA:self.entradas[ident]=tiempo
        self.entradas={i:t for i,t in self.entradas.items() if i in actual and tiempo-t<=20}
        self.movieron={i:t for i,t in self.movieron.items() if i in actual and tiempo-t<=15}
        self.parados=defaultdict(int,{i:v for i,v in self.parados.items() if i in actual})
        humanos=[i for i,a in actual.items() if a[0]==PERSONA][:80]
        pares=[(i,j) for n,i in enumerate(humanos) for j in humanos[n+1:] if _cerca(actual[i][4],actual[j][4])]
        detencion_proxima=any(i in self.movieron and self.parados[i]>=2 for par in pares for i in par)
        post_entrada=any(i in self.entradas and i in self.movieron and self.parados[i]>=2 for par in pares for i in par)
        self.anteriores=actual
        return {"personas":personas,"vehiculos":vehiculos,"otros":len(clases)-personas-vehiculos,
                "personas_mov":mov_personas,"vehiculos_mov":mov_vehiculos,"pares_cercanos":len(pares),
                "persona_se_detiene_cerca_de_otra":detencion_proxima,
                "interaccion_posterior_cruce":post_entrada}


class AccesoObservador:
    """Cambio localizado + persona visible; no clasifica fuerza, cerradura o intención."""
    def __init__(self, zona):
        self.zona=zona;self.ant=None;self.epoch=None;self.t=None

    def observar(self, epoch, tiempo, gris, tracks, w,h):
        import numpy as np
        gh,gw=gris.shape
        x1,y1,x2,y2=self.zona
        a,b,c,d=round(x1*gw),round(y1*gh),round(x2*gw),round(y2*gh)
        actual=gris.copy()
        if (self.ant is None or self.epoch!=epoch or self.ant.shape!=actual.shape or
            self.t is None or not 0<tiempo-self.t<=3 or c-a<5 or d-b<5):
            self.ant=actual;self.epoch=epoch;self.t=tiempo
            return {"indicio":None,"motivo":"referencia_o_cobertura_insuficiente"}
        cambio=np.abs(actual.astype(np.int16)-self.ant.astype(np.int16))>=24
        self.ant=actual;self.t=tiempo
        roi=cambio[b:d,a:c]
        externos=cambio.size-roi.size
        if externos<=cambio.size*.15:return {"indicio":None,"motivo":"area_externa_insuficiente"}
        dentro=float(roi.mean())
        fuera=float((int(cambio.sum())-int(roi.sum()))/externos)
        if fuera>.18:return {"indicio":None,"motivo":"movimiento_global_o_luz","movimiento":dentro}
        persona=False
        for o in tracks:
            box=_caja(o,w,h)
            if not box or o.get("clase")!=PERSONA:continue
            px1,py1,px2,py2=box[0]/w,box[1]/h,box[2]/w,box[3]/h
            inter=max(0,min(px2,x2)-max(px1,x1))*max(0,min(py2,y2)-max(py1,y1))
            if inter>=.10*(px2-px1)*(py2-py1):persona=True;break
        if not persona and dentro>=.12:
            return {"indicio":None,"motivo":"movimiento_sin_persona_verificada","movimiento":dentro}
        return {"indicio":bool(persona and dentro>=.12 and dentro>=fuera+0.08),
                "motivo":"actividad_localizada","movimiento":dentro,"fuera":fuera,"persona_visible":persona}
