"""Prepara un lote educativo de agresión física con negativos difíciles (AIRTLab)."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from preparar_videos_nube import (ejecutar, sha256, inspeccionar,
                                  verificar_decodificacion, verificar_dataset, empaquetar)

ORIGEN = 'https://github.com/airtlab/A-Dataset-for-Automatic-Violence-Detection-in-Videos'
REVISION = '1f7747e104301ccaa82ef5a2f6804b51ced1c398'
BASE = 'violence-detection-dataset'
FISICAS = {'fight', 'punch', 'push', 'slap', 'kick', 'choke'}
CONTEXTO = {'walk', 'jump'}
SEMILLA = 'scv-v2-2026'


def seleccionar(raiz):
    """Asigna escenas (no cámaras) de forma determinista, estratificada por clase."""
    filas=[]
    for carpeta,nombre_csv,label in [('violent','violent-action-classes.csv',1),
                                     ('non-violent','nonviolent-action-classes.csv',0)]:
        grupos=[]
        with (raiz/BASE/nombre_csv).open(encoding='utf-8-sig') as f:
            for archivo,acciones in list(csv.reader(f,delimiter=';'))[1:]:
                tags=sorted({t.strip().lower() for t in acciones.split(',') if t.strip()})
                if label and (not set(tags)<=FISICAS|CONTEXTO or not set(tags)&FISICAS):
                    continue
                grupo=f'airtlab/{carpeta}/{archivo}'
                grupos.append(dict(group=grupo,filename=archivo,tags=tags,label=label,folder=carpeta))
        if len(grupos)<26:raise ValueError('No hay suficientes escenas para particiones')
        grupos.sort(key=lambda v:hashlib.sha256((SEMILLA+'|'+v['group']).encode()).hexdigest())
        for i,g in enumerate(grupos):
            g['split']='test' if i<15 else ('val' if i<25 else 'train')
            filas.append(g)
    if len({v['group'] for v in filas})!=len(filas):raise ValueError('Escenas duplicadas')
    return filas


def medir_ssim_640(original,candidato):
    r=ejecutar(['ffmpeg','-hide_banner','-threads','1','-i',original,'-threads','1','-i',candidato,
        '-filter_complex_threads','1','-lavfi',
        '[0:v]scale=640:360:flags=lanczos,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]ssim',
        '-an','-f','null','-'])
    vals=re.findall(r'All:([0-9.]+)',r.stderr)
    if not vals:raise ValueError('FFmpeg no devolvió SSIM')
    return float(vals[-1])


def convertir(raiz,salida,escena,cam):
    path=Path(BASE)/escena['folder']/cam/escena['filename']
    original=raiz/path;rel=Path('airtlab')/escena['folder']/cam/escena['filename']
    destino=salida/rel;destino.parent.mkdir(parents=True,exist_ok=True)
    antes=inspeccionar(original)
    if antes['width']!=1920 or antes['height']!=1080:
        raise ValueError(f'Resolución fuente inesperada: {path}')
    # 640×360 es superior a la entrada del clasificador; no reutilizar para armas.
    temporal=destino.with_suffix('.parcial.mp4')
    try:
        for crf in (20,17,14):
            ejecutar(['ffmpeg','-v','error','-nostdin','-y','-threads','1','-i',original,'-map','0:v:0','-map','0:a?',
                '-vf','scale=640:360:flags=lanczos','-filter_threads','1','-c:v','libx264','-preset','fast',
                '-crf',str(crf),'-threads','1','-pix_fmt','yuv420p','-fps_mode','passthrough','-c:a','copy',
                '-movflags','+faststart',temporal])
            despues=inspeccionar(temporal)
            if (despues['width'],despues['height'])!=(640,360):raise ValueError('Resolución incorrecta')
            if any(antes[k]!=despues[k] for k in ('fps','cuadros','audio')) or abs(antes['duracion_s']-despues['duracion_s'])>.05:
                raise ValueError(f'Propiedades temporales/audio cambiaron: {path}')
            ssim=medir_ssim_640(original,temporal)
            if ssim>=.97:break
        else:raise ValueError(f'SSIM insuficiente para {path}')
        verificar_decodificacion(temporal)
        temporal.replace(destino)
        return dict(archivo=rel.as_posix(),clase=escena['label'],split=escena['split'],
            fuente=f'{ORIGEN}/blob/{REVISION}/{BASE}/{escena["folder"]}/cam1/{escena["filename"]}',
            grupo=escena['group'],url_archivo=f'{ORIGEN}/blob/{REVISION}/{path.as_posix()}',
            camara=cam,acciones=escena['tags'],modo='640x360_h264',crf=crf,ssim_candidato=ssim,
            original=antes,final=despues,bytes_original=original.stat().st_size,
            bytes_final=destino.stat().st_size,sha256_original=sha256(original),sha256=sha256(destino))
    finally:temporal.unlink(missing_ok=True)


def preparar(raiz,salida,workers):
    revision=subprocess.check_output(['git','-C',str(raiz),'rev-parse','HEAD'],text=True).strip()
    if revision!=REVISION:raise ValueError('Revisión AIRTLab inesperada')
    escenas=seleccionar(raiz)
    tareas=[(g,cam) for g in escenas for cam in ('cam1','cam2')]
    if salida.exists():raise FileExistsError('Se requiere salida nueva')
    salida.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        filas=[]
        for i,f in enumerate(pool.map(lambda t:convertir(raiz,salida,*t),tareas),1):
            filas.append(f)
            if i%10==0 or i==len(tareas):print(f'{i}/{len(tareas)} clips AIRTLab verificados',flush=True)
    (salida/'fuentes').mkdir()
    for p in (raiz/BASE).glob('*.csv'):shutil.copyfile(p,salida/'fuentes'/p.name)
    shutil.copyfile(raiz/'readme.md',salida/'fuentes'/'readme_fuente.md')
    summary=dict(videos=len(filas),escenas=len(escenas),bytes_original=sum(v['bytes_original'] for v in filas),
        bytes_final=sum(v['bytes_final'] for v in filas),particiones=dict(Counter(v['split'] for v in filas)),
        por_clase={s:{str(c):sum(v['split']==s and v['clase']==c for v in filas) for c in (0,1)} for s in ('train','val','test')},
        ssim_minimo=min(v['ssim_candidato'] for v in filas),crf=dict(Counter(v['crf'] for v in filas)))
    summary['ahorro_porcentaje']=round(100*(1-summary['bytes_final']/summary['bytes_original']),2)
    m=dict(version=1,dataset=ORIGEN,revision=REVISION,licencia='Liberado para investigación y educación; citar DOI 10.1016/j.dib.2020.106587',
        parametros=dict(resolucion='640x360',fps='original',audio='copia',ssim_min=.97,
            referencia_ssim='original reducido a 640x360; no mide pérdida de resolución respecto a Full HD',
            split='por escena y clase, dos cámaras juntas; 15 test y 10 val por clase',semilla=SEMILLA),
        resumen=summary,videos=filas)
    (salida/'manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False),encoding='utf-8')
    verificar_dataset(salida)
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fuente',type=Path);p.add_argument('salida',type=Path)
    p.add_argument('--zip',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();r=preparar(a.fuente.resolve(),a.salida.resolve(),a.workers)
    empaquetar(a.salida,a.zip);print(json.dumps(r,indent=2),flush=True)
