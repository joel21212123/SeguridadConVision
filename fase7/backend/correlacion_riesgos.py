"""Offline review-only candidate. No criminal intent, diagnosis, identity, or automatic dispatch."""
from dataclasses import dataclass,asdict
import math
from collections import defaultdict

KINDS={'arma_visible','sonido_compatible_disparo','agresion_visible','caida_visible','zona_configurada','cobertura_insuficiente'}
LABELS={'arma_visible':'Revisar posible arma visible','sonido_compatible_disparo':'Revisar sonido compatible con disparo',
'agresion_visible':'Revisar posible interacción física violenta','caida_visible':'Revisar posible caída/desplome',
'zona_configurada':'Revisar presencia en zona configurada','cobertura_insuficiente':'Señal insuficiente: no determina seguridad'}

@dataclass(frozen=True)
class Signal:
 camera:str
 kind:str
 t:float
 model:str
 score:float|None=None
 def __post_init__(self):
  if not self.camera or not self.model or self.kind not in KINDS or not math.isfinite(self.t) or self.t<0:raise ValueError('Señal inválida')
  if self.score is not None and (not math.isfinite(self.score) or not 0<=self.score<=1):raise ValueError('Puntuación inválida')

class Correlator:
 def __init__(self,window_s=5.,cooldown_s=10.):
  if not math.isfinite(window_s) or not math.isfinite(cooldown_s) or min(window_s,cooldown_s)<=0:raise ValueError('Ventana inválida')
  self.window=window_s;self.cooldown=cooldown_s
  self.last=defaultdict(dict);self.emitted=defaultdict(dict);self.clock={}
 def ingest(self,s:Signal):
  if s.camera in self.clock and s.t<self.clock[s.camera]:raise ValueError('Tiempo no monótono por cámara')
  self.clock[s.camera]=s.t;recent=self.last[s.camera]
  for k in list(recent):
   if s.t-recent[k].t>self.window:del recent[k]
  recent[s.kind]=s
  rows=[]
  def emit(kind,message,evidence):
   last=self.emitted[s.camera].get(kind)
   if last is not None and s.t-last<self.cooldown:return
   self.emitted[s.camera][kind]=s.t
   rows.append(dict(camera=s.camera,t=s.t,tipo=kind,mensaje=message,señales=[asdict(x) for x in evidence],
     estado='experimental_revision_humana',revision_humana=True,dispatch_automatico=False))
  emit(s.kind,LABELS[s.kind],[s])
  if s.kind in {'arma_visible','sonido_compatible_disparo','agresion_visible'}:
   kinds={'arma_visible','sonido_compatible_disparo','agresion_visible'}&recent.keys()
   if len(kinds)>=2:
    emit('posible_incidente_violento','Revisar coincidencia de señales de posible violencia; no confirma robo, delito ni intención',
      [recent[k] for k in sorted(kinds)])
  if s.kind in {'caida_visible','zona_configurada'} and {'caida_visible','zona_configurada'}<=recent.keys():
   emit('posible_caida_en_zona','Revisar posible caída en contexto de zona configurada; no confirma lesión',
    [recent['caida_visible'],recent['zona_configurada']])
  return rows
