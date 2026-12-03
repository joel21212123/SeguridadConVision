"""Download only the ZIP ranges specified in the fixed selection (UCLM academic source)."""
import argparse,binascii,json,struct,subprocess,zlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import urlparse
URL='https://data.mendeley.com/public-files/datasets/bbzpxhd22j/files/f6b5b59a-27ad-4134-90fb-f56fee58bb75/file_downloaded'

def destination():
 h=subprocess.check_output(['curl','-fsSI','--retry','2','--max-time','30',URL],text=True)
 locations=[x.split(':',1)[1].strip() for x in h.splitlines() if x.lower().startswith('location:')]
 if not locations:raise RuntimeError('No se obtuvo redirect al objeto original')
 url=locations[-1];known=urlparse(url)
 if known.scheme!='https' or not known.hostname or not known.hostname.endswith('.amazonaws.com'):raise ValueError('Destino de descarga inesperado')
 return url

def unpack(blob,base,r):
 off=r['offset']-base
 h=struct.unpack_from('<4s5H3I2H',blob,off)
 if h[0]!=b'PK\x03\x04':raise ValueError('Header ZIP inválido')
 method=h[3];start=off+30+h[-2]+h[-1]
 if blob[off+30:off+30+h[-2]].decode()!=r['filename']:raise ValueError('Nombre ZIP incorrecto')
 data=blob[start:start+r['compressed']]
 if method==8:data=zlib.decompress(data,-15)
 elif method!=0:raise ValueError('Compresión ZIP no compatible')
 if len(data)!=r['bytes'] or binascii.crc32(data)&0xffffffff!=r['CRC']:raise ValueError('Tamaño o CRC incorrecto')
 return data

def acquire(row,root,url):
 target=root/row['category']/row['name'];target.mkdir(parents=True,exist_ok=True)
 members=[('video.mp4',row['video'])]+([('label.json',row['label'])] if row['label'] else [])
 def valid(p,r):
  return p.exists() and p.stat().st_size==r['bytes'] and binascii.crc32(p.read_bytes())&0xffffffff==r['CRC']
 if all(valid(target/n,r) for n,r in members):return row['name']
 start=min(r['offset'] for _,r in members);end=max(r['offset']+r['compressed']+512 for _,r in members)-1
 temp=target/'range.tmp'
 subprocess.run(['curl','-fsSL','--retry','2','--retry-delay','1','--max-time','90','--max-filesize',str(end-start+1),'--range',f'{start}-{end}',url,'-o',str(temp)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 data=temp.read_bytes()
 if len(data)!=end-start+1:raise ValueError('Rango incompleto')
 for name,r in members:
  p=target/name;tmp=p.with_suffix(p.suffix+'.partial')
  tmp.write_bytes(unpack(data,start,r));tmp.replace(p)
 temp.unlink()
 return row['name']

def run(selection,root):
 rows=json.loads(selection.read_text());root.mkdir(parents=True,exist_ok=True);url=destination();failures=[]
 with ThreadPoolExecutor(max_workers=6) as pool:
  fs={pool.submit(acquire,r,root,url):r for r in rows}
  for f in as_completed(fs):
   try:print('OK',f.result(),flush=True)
   except Exception as e:failures.append(fs[f]['name']);print('ERROR',fs[f]['name'],type(e).__name__,flush=True)
 if failures:raise RuntimeError(f'{len(failures)} grabaciones pendientes; reejecutar conserva verificadas')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('selection',type=Path);p.add_argument('root',type=Path);a=p.parse_args();run(a.selection,a.root)
