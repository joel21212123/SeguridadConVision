"""Seleccion conservadora de clases, usando solamente la validacion publica."""
import argparse
import hashlib
import json
import os
from pathlib import Path


def seleccionar(actual,nuevo):
    aceptadas=[];decision={}
    for clase,b in actual['por_clase'].items():
        n=nuevo['por_clase'][clase]
        motivos=[]
        if clase=='person':motivos.append('personas siempre a cargo del detector original')
        if n['referencias']<15:motivos.append('menos de 15 referencias')
        if n['TP']<3 or n['precision']<.6:motivos.append('aciertos o precision insuficientes a confianza 0.40')
        if n['recall']<max(.1,b['recall']-.05):motivos.append('no conserva suficiente recuperacion')
        if (n['AP50'] or 0)<(b['AP50'] or 0)+.05:motivos.append('ganancia AP50 menor de 0.05')
        decision[clase]=dict(aceptada=not motivos,motivos=motivos,actual=b,nuevo=n)
        if not motivos:aceptadas.append(clase)
    return aceptadas,decision


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--actual',type=Path,required=True)
    p.add_argument('--nuevo',type=Path,required=True)
    p.add_argument('--salida',type=Path,required=True)
    args=p.parse_args()
    a=json.loads(args.actual.read_text());n=json.loads(args.nuevo.read_text())
    clases,decision=seleccionar(a,n)
    if not clases:raise RuntimeError('Ninguna clase cumple los criterios; conservar detector actual')
    modelo=Path(n['modelo']).resolve()
    perfil=dict(modelo=os.path.relpath(modelo,args.salida.resolve().parent),
        sha256=hashlib.sha256(modelo.read_bytes()).hexdigest(),imgsz=n['imgsz'],
        clases=clases,confianza_evaluada=.4,decision=decision,
        validacion=str(args.nuevo),limites='Seleccion sobre validacion publica pequena; no garantiza precision fuera de esa distribucion. Pendiente comprobacion privada y estabilidad del combinado.')
    args.salida.parent.mkdir(parents=True,exist_ok=True)
    args.salida.write_text(json.dumps(perfil,indent=2),encoding='utf-8')
    print('CLASES SELECCIONADAS',clases,flush=True)


if __name__=='__main__':main()
