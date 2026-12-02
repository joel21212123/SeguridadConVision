"""GMDCSA24: selección reproducible por sujeto y compresión verificada."""
import argparse, hashlib, json, re, shutil, subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path
from preparar_videos_nube import ejecutar, sha256, inspeccionar, verificar_decodificacion, verificar_dataset, empaquetar

ORIGEN = 'https://github.com/ekramalam/GMDCSA24-A-Dataset-for-Human-Fall-Detection-in-Videos'
REVISION = 'd3edb5d8d5c1d047270c11139396796469d08fbc'
DOI = 'https://doi.org/10.5281/zenodo.12921216'
SPLITS = {'Subject 1':'train','Subject 2':'train','Subject 3':'val','Subject 4':'test'}

def convertir(src, dst, row):
    rel = Path(row['path'])
    original = src / rel
    b = original.read_bytes()
    if len(b) != row['size'] or hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()!=row['sha']:
        raise ValueError(f'Blob fuente no coincide: {rel}')
    subject, action = rel.parts[:2]
    dest_rel = Path(subject.replace(' ','_')) / action / rel.name
    out = dst / dest_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = out.with_suffix('.partial.mp4')
    before = inspeccionar(original)
    # Mantiene relación de aspecto; no amplía imágenes pequeñas.
    w, h = before['width'], before['height']
    ratio = min(1, 640/w, 480/h)
    width, height = int(w*ratio)//2*2, int(h*ratio)//2*2
    mode='original'; ssim=None; crf=None
    try:
        for crf in (20, 17):
            ejecutar(['ffmpeg','-v','error','-nostdin','-y','-threads','1','-i',original,
                      '-map','0:v:0','-map','0:a?','-vf',f'scale={width}:{height}:flags=lanczos',
                      '-filter_threads','1','-c:v','libx264','-preset','fast','-crf',str(crf),
                      '-threads','1','-pix_fmt','yuv420p','-fps_mode','passthrough',
                      '-c:a','copy','-movflags','+faststart',temp])
            after=inspeccionar(temp)
            valid=(before['cuadros']==after['cuadros'] and before['audio']==after['audio']
                and abs(float(Fraction(before['fps']))-float(Fraction(after['fps'])))<.1
                and abs(before['duracion_s']-after['duracion_s'])<.1
                and (after['width'],after['height'])==(width,height))
            result=ejecutar(['ffmpeg','-hide_banner','-threads','1','-i',original,'-threads','1','-i',temp,
                '-filter_complex_threads','1','-lavfi',f'[0:v]scale={width}:{height}:flags=lanczos,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]ssim','-an','-f','null','-'])
            matches=re.findall(r'All:([0-9.]+)',result.stderr)
            ssim=float(matches[-1]) if matches else None
            if valid and ssim is not None and ssim>=.97 and temp.stat().st_size < original.stat().st_size:
                temp.replace(out); mode='h264_redimensionado'; break
        if mode=='original':shutil.copyfile(original,out)
        verificar_decodificacion(out)
        return dict(archivo=dest_rel.as_posix(),clase=int(action=='Fall'),split=SPLITS[subject],
            grupo=subject,fuente=f'{ORIGEN}/blob/{REVISION}/{rel.as_posix()}',sha256_original=sha256(original),
            sha256=sha256(out),bytes_original=original.stat().st_size,bytes_final=out.stat().st_size,
            original=before,final=inspeccionar(out),modo=mode,crf=crf if mode!='original' else None,ssim_candidato=ssim)
    finally:temp.unlink(missing_ok=True)

def preparar(src,dst,selection,workers):
    data=json.loads(selection.read_text())
    if data['revision']!=REVISION:raise ValueError('Revisión incorrecta')
    rows=data['files']
    expected={(g,c):8 for g in SPLITS for c in ('ADL','Fall')}
    if Counter(tuple(Path(r['path']).parts[:2]) for r in rows)!=expected or len({r['path'] for r in rows})!=64:
        raise ValueError('Selección debe incluir 8 clips de cada clase por sujeto')
    dst.mkdir(parents=True,exist_ok=False)
    clips=[]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i,r in enumerate(pool.map(lambda row:convertir(src,dst,row),rows),1):
            clips.append(r); print(f'Caídas: {i}/64 clips verificados',flush=True)
    summary=dict(videos=len(clips),participantes=4,particiones=dict(Counter(r['split'] for r in clips)),
        por_clase={s:{str(c):sum(r['clase']==c and r['split']==s for r in clips) for c in (0,1)} for s in ('train','val','test')},
        bytes_original=sum(r['bytes_original'] for r in clips),bytes_final=sum(r['bytes_final'] for r in clips),
        modos=dict(Counter(r['modo'] for r in clips)),
        ssim_minimo=min((r['ssim_candidato'] for r in clips if r['modo']!='original'),default=None))
    summary['ahorro_porcentaje']=round(100*(1-summary['bytes_final']/summary['bytes_original']),2)
    manifest=dict(version=1,dataset=ORIGEN,revision=REVISION,doi=DOI,
        licencia='CC BY 4.0 (Zenodo v2.0); atribuir a Ekram Alam y colaboradores; adaptaciones: selección y compresión.',
        parametros=dict(split='por participante; 1-2 train, 3 val, 4 test',resolucion='máximo 640x480, relación de aspecto original',
                        audio='copia',ssim_min=.97,referencia_ssim='original redimensionado a salida; no mide pérdida por reducción'),
        resumen=summary,videos=clips)
    (dst/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf8')
    verificar_dataset(dst)
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fuente',type=Path);p.add_argument('seleccion',type=Path);p.add_argument('salida',type=Path)
    p.add_argument('--zip',required=True,type=Path);p.add_argument('--workers',default=4,type=int)
    a=p.parse_args();s=preparar(a.fuente,a.salida,a.seleccion,a.workers)
    empaquetar(a.salida,a.zip);print(json.dumps(s,indent=2,ensure_ascii=False),flush=True)
