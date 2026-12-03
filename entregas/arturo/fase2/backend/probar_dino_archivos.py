"""Prueba local sobre imagenes publicas de objetos y capturas sin armas visibles."""
import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import psutil
import torch
from PIL import Image

from dataset_objetos import RAIZ, guardar
from grounding_dino_local import DetectorDino, MODELO_ID, REVISION, PROMPT, PROMPT_ARMAS


PROMPTS_SEPARADOS = ('a handgun. a pistol. a firearm.', 'a knife. a kitchen knife. a blade.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--umbral',type=float,default=.35)
    parser.add_argument('--perfil',choices=['objetos','armas','separado'],default='armas')
    parser.add_argument('--imagen',type=Path,action='append',help='Imagen local para revisar. Se puede repetir.')
    args = parser.parse_args()
    prompt = PROMPT_ARMAS if args.perfil=='armas' else PROMPT
    prompts = PROMPTS_SEPARADOS if args.perfil=='separado' else (prompt,)
    if not 0 < args.umbral <= 1:
        parser.error('Umbral debe estar entre 0 y 1')
    if args.imagen:
        casos = [dict(id=f'{i:03d}_{p.stem}',ruta=p.resolve(strict=True),esperada=None,
                      rol='imagen_sin_anotacion') for i,p in enumerate(args.imagen,1)]
    else:
        publicas = RAIZ / 'prueba_armas_publicas'
        fuentes = json.loads((publicas/'fuentes.json').read_text(encoding='utf-8'))
        casos = [dict(id=f['id'],ruta=publicas/f['archivo'],esperada=f['esperada'],
                      rol='positivo_publico_objeto',fuente=f) for f in fuentes]
        for carpeta in [RAIZ/'evaluaciones/20261023_230525_026c92ba',
                        RAIZ/'recoleccion/20261023_232519_c1dc0710/images']:
            for p in sorted(carpeta.glob('*.jpg')):
                if carpeta.name!='images' and not p.name.endswith('_original.jpg'):
                    continue
                casos.append(dict(id=p.stem,ruta=p,esperada=None,rol='sin_arma_visible_revision_visual'))
    salida = RAIZ/'grounding_dino'/datetime.now().strftime('%Y%m%d_%H%M%S')
    salida.mkdir(parents=True,exist_ok=False)
    print('[CARGA] Grounding DINO Tiny local; se prueban objetos, no eventos violentos.',flush=True)
    modelo=DetectorDino()
    with Image.open(casos[0]['ruta']) as im:
        modelo.detectar(im.convert('RGB'),args.umbral,prompt)
    torch.cuda.reset_peak_memory_stats()
    informe=dict(modelo=MODELO_ID,revision=REVISION,prompts=prompts,perfil=args.perfil,umbral=args.umbral,
        GPU=torch.cuda.get_device_name(0),
        limitaciones=['Prueba pequena y seleccionada. No representa video de vigilancia.',
          'No mide violencia, disparos, intencion, funcionamiento real del arma ni precision certificada.',
          'Los positivos son imagenes publicas de objetos aislados; verificar localizacion visualmente.',
          'No se entreno con estas imagenes ni se enviaron capturas privadas a un servicio remoto.'],
        resultados=[])
    tiempos=[]
    for caso in casos:
        with Image.open(caso['ruta']) as original:
            imagen=original.convert('RGB')
            torch.cuda.synchronize();inicio=time.perf_counter()
            detecciones=[d for consulta in prompts for d in modelo.detectar(imagen,args.umbral,consulta)]
            torch.cuda.synchronize();duracion=(time.perf_counter()-inicio)*1000
            tiempos.append(duracion)
            vista=cv2.cvtColor(np.array(imagen),cv2.COLOR_RGB2BGR)
        for d in detecciones:
            x1,y1,x2,y2=map(int,d['xyxy'])
            color=(0,0,220) if d['indicio'] else (0,180,0)
            cv2.rectangle(vista,(x1,y1),(x2,y2),color,2)
            cv2.putText(vista,f"{d['clase']} {d['confianza']:.2f}",
                (max(0,x1),max(20,y1)),cv2.FONT_HERSHEY_SIMPLEX,.6,color,2)
        ancho=vista.shape[1]
        if ancho>1280:
            vista=cv2.resize(vista,(1280,round(vista.shape[0]*1280/ancho)))
        archivo=salida/f"{caso['id']}_dino.jpg"
        if not cv2.imwrite(str(archivo),vista):
            raise OSError('No se pudo guardar el resultado anotado')
        fila=dict(id=caso['id'],imagen_original=str(caso['ruta'].resolve()),
            rol=caso['rol'],esperada=caso['esperada'],detecciones=detecciones,
            indicios=[d for d in detecciones if d['indicio']],
            duracion_ms=round(duracion,2),imagen_anotada=str(archivo.resolve()),
            fuente=caso.get('fuente'))
        informe['resultados'].append(fila)
        guardar(informe,salida/'informe.json')
        print('[IMAGEN]',caso['id'],'|',[(d['clase'],round(d['confianza'],2)) for d in detecciones],flush=True)
    negativos=[f for f in informe['resultados'] if f['rol']=='sin_arma_visible_revision_visual']
    informe['resumen']=dict(imagenes=len(casos),negativas=len(negativos),
        negativas_con_indicio=sum(bool(f['indicios']) for f in negativos),
        mediana_llamada_ms=round(float(np.median(tiempos)),2),
        VRAM_PyTorch_pico_MB=round(torch.cuda.max_memory_allocated()/2**20,1),
        VRAM_PyTorch_reservada_MB=round(torch.cuda.memory_reserved()/2**20,1),
        RSS_proceso_MB=round(psutil.Process().memory_info().rss/2**20,1))
    guardar(informe,salida/'informe.json')
    print('[RESUMEN]',informe['resumen'],flush=True)
    print('[INFORME]',salida/'informe.json',flush=True)


if __name__=='__main__':
    main()
