"""Acquire selected CAUCAFall source videos using official public URLs and verified SHA256."""
import argparse,json,time,subprocess,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def descargar(row,root):
    url=row['url']
    if not url.startswith('https://data.mendeley.com/public-files/datasets/7w7fccy7ky/files/') or not url.endswith('/file_downloaded'):raise ValueError('URL inesperada')
    p=root/row['filename']
    if p.resolve().parent!=root.resolve():raise ValueError('Ruta inesperada')
    def valid(f):return f.exists() and f.stat().st_size==row['bytes_source'] and sha(f)==row['sha256_source']
    if valid(p):return p.name
    tmp=p.with_suffix('.partial')
    for attempt in range(4):
        r=subprocess.run(['curl','-fsSL','--max-time','90','--max-filesize',str(row['bytes_source']),url,'-o',str(tmp)],capture_output=True)
        if r.returncode==0 and valid(tmp):tmp.replace(p);return p.name
        time.sleep(attempt+1)
    raise ValueError(f'Descarga/hash inválido: {p.name}')
def run(selection,root):
    rows=json.loads(selection.read_text());root.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        fs={pool.submit(descargar,r,root):r for r in rows}
        for n,f in enumerate(as_completed(fs),1):print(n,f.result(),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('selection',type=Path);p.add_argument('root',type=Path);a=p.parse_args();run(a.selection,a.root)
