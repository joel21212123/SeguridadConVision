from pathlib import Path
import sys
import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from entrenar_peleas_v2 import ajustar, elegir_umbral_macro, predecir


def datos():
    rng=np.random.default_rng(2026)
    corpus=np.array(['historico']*12+['airtlab']*12)
    split=np.tile(['train']*6+['val']*4+['test']*2,2)
    y=np.tile([0,1],12)
    x=rng.normal(size=(24,512)).astype(np.float32);x[:,0]+=y*4
    return x,y,split,corpus


def test_modificar_test_no_cambia_modelo_umbral_ni_normalizacion():
    x,y,split,corpus=datos()
    a,_,ea=ajustar(x,y,split,corpus,epochs=3)
    x[split=='test']+=1000;y[split=='test']=1-y[split=='test']
    b,_,eb=ajustar(x,y,split,corpus,epochs=3)
    assert ea==eb and a['threshold']==b['threshold']
    assert torch.equal(a['mean'],b['mean']) and torch.equal(a['scale'],b['scale'])
    assert all(torch.equal(a['head'][k],b['head'][k]) for k in a['head'])


def test_umbral_macro_pondera_dominios_y_distingue_negativos():
    y=np.array([0,1,0,1]);p=np.array([.2,.8,.1,.9]);c=np.array(['a','a','b','b'])
    clave,t,m=elegir_umbral_macro(y,p,c)
    assert clave[0]==1 and m['a']['FP']==m['b']['FP']==0
    assert .2<t<=.8


def test_prediccion_del_candidato_tiene_una_salida_por_clip():
    x,y,split,corpus=datos();p,_,_=ajustar(x,y,split,corpus,epochs=1)
    scores=predecir(p,x)
    assert scores.shape==(len(x),) and np.isfinite(scores).all()
    assert (scores>=0).all() and (scores<=1).all()
