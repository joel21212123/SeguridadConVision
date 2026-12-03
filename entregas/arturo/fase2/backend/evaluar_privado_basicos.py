"""Compara deteccion general y combinada en las capturas privadas reservadas."""
import argparse
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('YOLO_CONFIG_DIR',str(ROOT/'.config-yolo'))
import cv2
from especialista_basicos import cargar_detector,DetectorCombinado
from revision_asistente_fase2 import evaluar


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--perfil',type=Path,required=True)
    args=p.parse_args()
    datos=ROOT/'backend/datos/fase_02'
    refs=json.loads((datos/'referencias_presencia_asistente.json').read_text())['imagenes']
    otras=json.loads((datos/'revision_asistente_resultados.json').read_text())['comprobacion_otra_sesion']['referencias']
    fuentes={id:datos/f'dataset_objetos/images/{id}.jpg' for id in refs}
    fuentes.update({id:datos/f'recoleccion/20261023_232519_c1dc0710/images/{id}.jpg' for id in otras})
    refs.update(otras)
    base=cargar_detector(ROOT/'yoloe-11s-seg-pf.pt')
    combinado=DetectorCombinado(base,args.perfil)
    informe=dict(referencias='Presencia por imagen revisada por asistente; no valida localizacion ni es referencia humana certificada. Ninguna de estas 26 imagenes se uso para entrenar.',modelos=[])
    for nombre,modelo in [('actual',base),('combinado',combinado)]:
        filas=[]
        for id,ruta in fuentes.items():
            imagen=cv2.imread(str(ruta))
            res=modelo.predict(imagen,device=0,imgsz=640,conf=.4,verbose=False)[0]
            filas.append(dict(id=id,predicciones=[dict(clase=res.names[int(b[-1])],confianza=b[-2],xyxy=b[:4]) for b in res.boxes.data.cpu().tolist()]))
            if id in ('9e45889dfb06','2fc70ca5326e','9a30425d429b','3bae006579fc'):
                carpeta=datos/'openimages/revision_privada';carpeta.mkdir(exist_ok=True)
                cv2.imwrite(str(carpeta/f'{nombre}_{id}.jpg'),res.plot())
        informe['modelos'].append(dict(nombre=nombre,**evaluar(filas,refs),predicciones=filas))
    (datos/'openimages/evaluacion_privada_combinado.json').write_text(json.dumps(informe,indent=2),encoding='utf-8')
    for m in informe['modelos']:print(m['nombre'],m['por_clase'],flush=True)


if __name__=='__main__':main()
