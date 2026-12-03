"""Combina clases validadas de un especialista con el detector general intacto."""
import hashlib
import json
from pathlib import Path

from ultralytics import YOLO

CANONICAS={
    'cell phone':'cell phone','mobile phone':'cell phone','phone':'cell phone','smartphone':'cell phone','iphone':'cell phone',
    'mouse':'mouse','computer mouse':'mouse','headphones':'headphones','headphone':'headphones','headset':'headphones',
    'fan':'fan','floor fan':'fan','mechanical fan':'fan','electric fan':'fan','ceiling fan':'fan','table fan':'fan','desk fan':'fan',
    'keyboard':'keyboard','computer keyboard':'keyboard','remote':'remote control','remote control':'remote control',
}
PERMITIDAS={'cell phone','mouse','headphones','fan','keyboard','remote control'}


def combinar_cajas(base,extra,nombres_base,nombres_extra,seleccion):
    if not seleccion or not set(seleccion)<=PERMITIDAS:
        raise ValueError('El especialista solo puede sustituir las clases basicas validadas; nunca personas')
    nombres=dict(nombres_base)
    for nombre in sorted(seleccion):
        if nombre not in nombres.values():
            nombres[max(nombres,default=-1)+1]=nombre
    ids={n:i for i,n in nombres.items()}
    filas=[list(b) for b in base if CANONICAS.get(nombres_base[int(b[-1])].lower()) not in seleccion]
    for b in extra:
        nombre=CANONICAS.get(nombres_extra[int(b[-1])].lower())
        if nombre in seleccion:
            filas.append([*b[:5],ids[nombre]])
    return filas,nombres


class DetectorCombinado:
    def __init__(self,base,perfil):
        self.base=base
        ruta=Path(perfil).resolve()
        self.perfil=json.loads(ruta.read_text(encoding='utf-8'))
        self.seleccion=set(self.perfil['clases'])
        _,self.names=combinar_cajas([],[],base.names,{},self.seleccion)
        modelo=Path(self.perfil['modelo'])
        if not modelo.is_absolute():
            modelo=ruta.parent/modelo
        if hashlib.sha256(modelo.read_bytes()).hexdigest()!=self.perfil['sha256']:
            raise ValueError('El especialista no coincide con el checkpoint evaluado')
        self.especialista=YOLO(str(modelo))

    @property
    def predictor(self):
        return self.base.predictor

    def predict(self,imagen,**kwargs):
        import torch
        from ultralytics.engine.results import Results
        principal=self.base.predict(imagen,**kwargs)[0]
        opciones=dict(kwargs,imgsz=self.perfil.get('imgsz',512))
        adicional=self.especialista.predict(imagen,**opciones)[0]
        filas,nombres=combinar_cajas(principal.boxes.data.cpu().tolist(),adicional.boxes.data.cpu().tolist(),
                                    principal.names,adicional.names,self.seleccion)
        cajas=torch.tensor(filas,dtype=principal.boxes.data.dtype,device=principal.boxes.data.device).reshape(-1,6)
        return [Results(orig_img=principal.orig_img,path=principal.path,names=nombres,boxes=cajas)]


def cargar_detector(modelo,perfil=None):
    base=YOLO(str(modelo))
    return DetectorCombinado(base,perfil) if perfil else base
