"""Prepare a subject-separated, staged real-recording firearm pilot; no crime labels."""
import argparse, hashlib, json, math, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def probe(p):
 d=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,nb_frames','-of','json',str(p)],text=True))['streams'][0]
 n=int(d.get('nb_frames','0'))
 if not n:
  d2=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames','-of','json',str(p)],text=True))['streams'][0]
  n=int(d2['nb_read_frames'])
 return int(d['width']),int(d['height']),n
def indices(ids,count=4):
 if len(ids)<count:raise ValueError('Menos de cuatro cuadros válidos')
 return [ids[round(i*(len(ids)-1)/(count-1))] for i in range(count)]
def normalized(box,w,h):
 if len(box)!=4 or not all(math.isfinite(x) for x in box):raise ValueError('Caja no válida')
 x,y,bw,bh=map(float,box)
 if min(x,y)<-1e-4 or min(bw,bh)<=0 or x+bw>w+1e-4 or y+bh>h+1e-4:raise ValueError('Caja fuera de imagen')
 return [(x+bw/2)/w,(y+bh/2)/h,bw/w,bh/h]
def process(row,source,out):
 cat=row['category'];name=row['name'];part=row['split']
 d=source/cat/name;v=d/'video.mp4';w,h,n=probe(v)
 boxes=defaultdict(list)
 if cat!='No_Gun':
  l=json.loads((d/'label.json').read_text())
  image_ids={int(i['id']) for i in l['images']}
  if image_ids!=set(range(1,n+1)) or any((i['width'],i['height'])!=(w,h) for i in l['images']):raise ValueError(f'Frame mapping mismatch {name} ({len(image_ids)}/{n})')
  ids_cat={x['id'] for x in l['categories'] if x['name'] in ['Handgun','Machine_Gun','Machine Gun']}
  if not ids_cat:raise ValueError('Sin clase de arma conocida')
  for a in l['annotations']:
   if a['category_id'] not in ids_cat or a['image_id'] not in image_ids:raise ValueError('Etiqueta inesperada')
   boxes[a['image_id']].append(normalized(a['bbox'],w,h))
  selected=indices(sorted(boxes))
 else:
  selected=indices(list(range(max(1,n//10),max(2,n-n//10+1))))
 temp=out/'temp'/name;temp.mkdir(parents=True,exist_ok=True)
 expr='+'.join(f'eq(n,{i-1})' for i in selected)
 subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-threads','1','-i',str(v),'-vf',f"select='{expr}'",'-fps_mode','vfr','-q:v','2','-threads','1',str(temp/'%03d.jpg')],check=True)
 frames=sorted(temp.glob('*.jpg'))
 if len(frames)!=4:raise ValueError(f'Decodificación: {name}: {len(frames)}')
 manifest=[]
 for img,i in zip(frames,selected):
  filename=f'{name}_f{i:06d}'
  dest=out/'images'/part/(filename+'.jpg');lab=out/'labels'/part/(filename+'.txt')
  img.replace(dest)
  b=boxes[i]
  lab.write_text(''.join('0 '+' '.join(f'{x:.8f}' for x in r)+'\n' for r in b))
  manifest.append(dict(archivo=dest.relative_to(out).as_posix(),etiqueta=lab.relative_to(out).as_posix(),sha256=sha(dest),sha256_label=sha(lab),split=part,arma=bool(b),cajas=len(b),video=name,frame_1based=i,source=row['video']['filename'],source_video_sha256=sha(v),source_label_sha256=sha(d/'label.json') if (d/'label.json').exists() else None,subject=row['subject'],camera=row['cam'],category=cat,width=w,height=h))
 temp.rmdir()
 return manifest
def prepare(selection,source,out):
 rows=json.loads(selection.read_text())
 if out.exists():raise FileExistsError(out)
 out.mkdir()
 for split in ['train','val','test']:
  for p in ['images','labels']:(out/p/split).mkdir(parents=True)
 results=[];failures=[]
 with ThreadPoolExecutor(max_workers=4) as pool:
  from concurrent.futures import as_completed
  fs={pool.submit(process,r,source,out):r for r in rows}
  for f in as_completed(fs):
   r=fs[f]
   try:results.extend(f.result());print('OK',r['name'],flush=True)
   except Exception as e:failures.append({'video':r['name'],'reason':str(e)});print('ERROR',r['name'],str(e),flush=True)
 if failures:
  (out/'errores.json').write_text(json.dumps(failures,indent=2));raise RuntimeError('Errores de preparación; no entrenar dataset incompleto')
 results.sort(key=lambda r:r['archivo'])
 if len(results)!=len(rows)*4 or len({r['sha256'] for r in results})!=len(results):raise ValueError('Duplicados exactos o conteo incorrecto')
 origins=defaultdict(set)
 for r in results:origins[r['subject']].add(r['split'])
 if any(len(v)!=1 for v in origins.values()):raise ValueError('Fuga de participantes')
 (out/'manifest_armas.json').write_text(json.dumps(results,indent=2))
 (out/'data.yaml').write_text(json.dumps({'path':'.','train':'images/train','val':'images/val','test':'images/test','names':{0:'arma_de_fuego_visible'}},indent=2))
 print('Resultado',Counter((x['split'],x['category']) for x in results),flush=True)
 return results
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('seleccion',type=Path);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();prepare(a.seleccion,a.source,a.out)
