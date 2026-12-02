"""CAUCAFall v5: preserve complete clips, original resolution and timing."""
import argparse, json, shutil, subprocess
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from preparar_videos_nube import sha256, inspeccionar, verificar_decodificacion, verificar_dataset, comprimir, empaquetar

DOI='https://doi.org/10.17632/7w7fccy7ky.5'
def convertir(src,dst,r):
    path=src/r['filename']
    if path.stat().st_size!=r['bytes_source'] or sha256(path)!=r['sha256_source']:raise ValueError(f'Fuente incorrecta {path.name}')
    rel=Path(f"S{r['subject']:02d}")/Path(r['filename']).with_suffix('.mp4')
    final=dst/rel;final.parent.mkdir(parents=True,exist_ok=True)
    # Keep original if compression or strict temporal check fails.
    try:
        info=comprimir(path,final,crf=20,ssim_min=.97)
    except (ValueError,RuntimeError,subprocess.CalledProcessError) as e:
        if final.exists():final.unlink()
        shutil.copyfile(path,final);verificar_decodificacion(final);probe=inspeccionar(path)
        info=dict(modo='original_control_temporal',ssim_candidato=None,bytes_original=path.stat().st_size,bytes_final=final.stat().st_size,sha256_original=sha256(path),sha256=sha256(final),original=probe,final=probe)
    if info['modo']!='comprimido':
        target=final.with_suffix(path.suffix);final.replace(target);final=target;rel=final.relative_to(dst)
    return dict(archivo=rel.as_posix(),clase=r['clase'],split=r['split'],grupo=f"S{r['subject']:02d}",actividad=r['activity'],fuente=r['url'],source_id=r['source_id'],source_filename=r['source_filename'],**info)

def preparar(src,dst,selection,workers=4):
    rows=json.loads(selection.read_text())
    counts=Counter((r['subject'],r['clase']) for r in rows)
    if len(rows)!=100 or counts!={(n,c):5 for n in range(1,11) for c in [0,1]}:raise ValueError('Los diez sujetos requieren cinco clips por clase')
    if len({r['sha256_source'] for r in rows})!=len(rows):raise ValueError('Fuente duplicada')
    dst.mkdir(parents=True,exist_ok=False);clips=[]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i,r in enumerate(pool.map(lambda row:convertir(src,dst,row),rows),1):
            clips.append(r);print(f'CAUCAFall: {i}/100',flush=True)
    if len({r['sha256'] for r in clips})!=len(clips):raise ValueError('Duplicado exacto')
    summary=dict(videos=len(clips),participantes=10,particiones=dict(Counter(r['split'] for r in clips)),
      por_clase={s:{str(c):sum(r['clase']==c and r['split']==s for r in clips) for c in [0,1]} for s in ['train','val','test']},
      bytes_original=sum(r['bytes_original'] for r in clips),bytes_final=sum(r['bytes_final'] for r in clips),modos=dict(Counter(r['modo'] for r in clips)),
      ssim_minimo=min((r['ssim_candidato'] for r in clips if r['modo']=='comprimido'),default=None))
    summary['ahorro_porcentaje']=round(100*(1-summary['bytes_final']/summary['bytes_original']),2)
    manifest=dict(version=5,dataset='CAUCAFall',doi=DOI,licencia='CC BY 4.0; Eraso, Muñoz, Muñoz y Pinto; adaptación: conversión H.264 cuando cumple controles, selección binaria de clips.',parametros=dict(split='1-6 train; 7-8 val; 9-10 test; por sujeto',resolucion='sin cambio',ssim_min=.97,crf=20),resumen=summary,videos=clips)
    (dst/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
    verificar_dataset(dst);return summary
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fuente',type=Path);p.add_argument('seleccion',type=Path);p.add_argument('salida',type=Path);p.add_argument('--zip',required=True,type=Path);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    r=preparar(a.fuente,a.salida,a.seleccion,a.workers);empaquetar(a.salida,a.zip);print(json.dumps(r,indent=2),flush=True)
