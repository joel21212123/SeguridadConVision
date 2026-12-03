"""Regla experimental de permanencia en zonas configuradas (no detecta edad)."""
from dataclasses import dataclass, field
import math

def dentro(x,y,poligono):
    inside=False
    for (ax,ay),(bx,by) in zip(poligono,poligono[1:]+poligono[:1]):
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:
            inside=not inside
    return inside

@dataclass
class Zona:
    nombre:str
    poligono:list
    permanencia_s:float=1.0
    max_gap_s:float=.5
    tracks:dict=field(default_factory=dict)
    last_t:float=-1
    def __post_init__(self):
        if len(self.poligono)<3 or not all(0<=x<=1 and 0<=y<=1 for x,y in self.poligono):raise ValueError('Polígono normalizado inválido')
        if self.permanencia_s<=0 or self.max_gap_s<=0:raise ValueError('Tiempo inválido')
    def actualizar(self,t,personas):
        """personas: id de seguimiento efímero -> (x centro de pies, y pies, confianza)."""
        if not math.isfinite(t) or t<self.last_t:raise ValueError('Tiempo no monótono')
        self.last_t=t;events=[]
        for k in list(self.tracks):
            if t-self.tracks[k]['ultimo']>self.max_gap_s:self.tracks.pop(k)
        for k,(x,y,conf) in personas.items():
            if not all(math.isfinite(v) for v in (x,y,conf)) or conf<.5 or not dentro(x,y,self.poligono):
                self.tracks.pop(k,None);continue
            state=self.tracks.setdefault(k,dict(inicio=t,ultimo=t,emitido=False));state['ultimo']=t
            if not state['emitido'] and t-state['inicio']>=self.permanencia_s:
                events.append(dict(tipo='persona_en_zona_configurada',zona=self.nombre,track=k,segundo=t,
                    mensaje='Revisar posible riesgo en zona configurada'))
                state['emitido']=True
        return events
