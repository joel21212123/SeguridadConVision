"""Reopen the full UCLM test recordings, preserving frame alignment and source labels."""
import argparse,json,shutil,subprocess
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from preparar_videos_nube import sha256,comprimir,inspeccionar,verificar_decodificacion,empaquetar
DOI='https://doi.org/10.17632/bbzpxhd22j.2'
def convertir(src,dst,r,original_hashes):
 name=r['name'];p=src/r['category']/name;v=p/'video.mp4';label=p/'label.json'
 expected=original_hashes[name]
 if sha256(v)!=expected['source_video_sha256']:raise ValueError(f'Fuente distinta: {name}')
 dest=dst/'videos'/(name+'.mp4');dest.parent.mkdir(parents=True,exist_ok=True)
 if r['label'] and sha256(label)!=expected['source_label_sha256']:raise ValueError(f'Etiqueta distinta: {name}')
 try:info=comprimir(v,dest,crf=20,ssim_min=.97)
 except (ValueError,RuntimeError,subprocess.CalledProcessError):
  if dest.exists():dest.unlink()
  shutil.copyfile(v,dest);verificar_decodificacion(dest);m=inspeccionar(v)
  info=dict(modo='original_control_temporal',ssim_candidato=None,bytes_original=v.stat().st_size,bytes_final=dest.stat().st_size,sha256_original=sha256(v),sha256=sha256(dest),original=m,final=m)
 intervals=[]
 if r['label']:
  d=json.loads(label.read_text());n=info['final']['cuadros']
  if {int(i['id']) for i in d['images']}!=set(range(1,n+1)):raise ValueError('Mapeo COCO incorrecto')
  if any((i['width'],i['height'])!=(info['final']['width'],info['final']['height']) for i in d['images']):raise ValueError('Dimensiones distintas')
  validcat={x['id'] for x in d['categories'] if x['name'] in ['Handgun','Machine_Gun','Machine Gun']}
  ids=sorted({int(a['image_id'])-1 for a in d['annotations'] if a['category_id'] in validcat})
  if not ids or min(ids)<0 or max(ids)>=n:raise ValueError('Anotación fuera de video')
  for i in ids:
   if intervals and i==intervals[-1][1]+1:intervals[-1][1]=i
   else:intervals.append([i,i])
  lp=dst/'labels'/(name+'.json');lp.parent.mkdir(exist_ok=True);shutil.copyfile(label,lp)
  label_rel=lp.relative_to(dst).as_posix();label_hash=sha256(lp)
 else:label_rel=None;label_hash=None
 return dict(archivo=dest.relative_to(dst).as_posix(),clase=int(r['category']!='No_Gun'),split='test',grupo=r['subject'],fuente=r['video']['filename'],video=name,categoria=r['category'],etiqueta=label_rel,sha256_etiqueta=label_hash,intervalos_visibles_0based=intervals,**info)
def preparar(src,selection,frames_manifest,out,zip_path):
 rows=json.loads(selection.read_text());old=json.loads(frames_manifest.read_text());orig={r['video']:r for r in old}
 if len(rows)!=26 or any(r['split']!='test' for r in rows):raise ValueError('Selección test inválida')
 out.mkdir(parents=True,exist_ok=False)
 with ThreadPoolExecutor(max_workers=4) as pool:
  result=[]
  for i,row in enumerate(pool.map(lambda r:convertir(src,out,r,orig),rows),1):
   result.append(row);print(f'UCLM completo {i}/26',flush=True)
 summary=dict(videos=len(result),positivos=sum(r['clase'] for r in result),negativos=sum(1-r['clase'] for r in result),bytes_original=sum(r['bytes_original'] for r in result),bytes_final=sum(r['bytes_final'] for r in result),
  modos=dict(Counter(r['modo'] for r in result)),ssim_minimo=min((r['ssim_candidato'] for r in result if r['modo']=='comprimido'),default=None),
  segundos_negativos=sum(r['final']['duracion_s'] for r in result if not r['clase']),segundos_positivos=sum(r['final']['duracion_s'] for r in result if r['clase']))
 summary['ahorro_porcentaje']=round(100*(1-summary['bytes_final']/summary['bytes_original']),2)
 (out/'manifest.json').write_text(json.dumps(dict(dataset='UCLM',doi=DOI,licencia='CC BY-NC 3.0; académico no comercial; adaptación: H264 sin cambio de resolución ni tiempo',resumen=summary,videos=result),indent=2,ensure_ascii=False))
 empaquetar(out,zip_path);print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('src',type=Path);p.add_argument('selection',type=Path);p.add_argument('old_manifest',type=Path);p.add_argument('out',type=Path);p.add_argument('zip',type=Path);a=p.parse_args();preparar(a.src,a.selection,a.old_manifest,a.out,a.zip)
