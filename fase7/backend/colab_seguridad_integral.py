"""Continuación del mismo Colab: conjuntos privados en Drive, dos pilotos YOLO26."""
import argparse, hashlib, json, shutil, subprocess, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter
from preparar_videos_nube import sha256, verificar_dataset
from entrenar_armas_yolo26 import preparar as preparar_armas

CAIDAS_PARTES=[
 ('gmdcsa_v1.part00','a7b4ff92a76539462c6638704d6af4fb1801b8e7044dd77ec5143593af9db14c'),
 ('gmdcsa_v1.part01','104278557c62c0cf323f3b06b2f1d96d6f6170bc3eb7e24a5a275ad3d60aaf14')]
CAIDAS_HASH='c17a2b1a1f04e4e364cd4b21296ba2c54ce04273e87f3caead4820069362937a'
CAIDAS_MANIFEST='ef0b05154ecc637a0ff9f1ba37fc1fc0a9c426833605eea54ecdfa46b06ba044'
ARMAS_HASH='01efbca5f20ce5b4bcad21a138ef36d4ad561ef7c86515c37dc79e2e36645b68'
AUDIO_HASH='fdc368afb948052933c6a4cb45449ef19dce6bae43aac929111a4daba5d653ec'

def extraer_seguro(archive,dest,limite=250_000_000):
    dest=dest.resolve()
    with zipfile.ZipFile(archive) as z:
        total=0
        names=set()
        for i in z.infolist():
            path=(dest/i.filename).resolve();total+=i.file_size
            if dest not in path.parents or i.filename in names or total>limite or (i.external_attr>>16)&0o170000==0o120000:
                raise ValueError('Archivo ZIP fuera de límites')
            names.add(i.filename)
        if z.testzip():raise ValueError('Archivo ZIP corrupto')
        z.extractall(dest)

def obtener_caidas(drive,cache):
    path=cache/'gmdcsa-v1'
    if path.exists():
        if sha256(path/'manifest.json')!=CAIDAS_MANIFEST:raise ValueError('Caché de caídas alterada')
        verificar_dataset(path);return path
    with tempfile.TemporaryDirectory(dir=cache) as td:
        tmp=Path(td);archive=tmp/'dataset.zip'
        with archive.open('wb') as f:
            for filename,digest in CAIDAS_PARTES:
                p=drive/filename
                if sha256(p)!=digest:raise ValueError(f'Hash incorrecto en {filename}')
                with p.open('rb') as src:shutil.copyfileobj(src,f)
                print('Parte verificada:',filename,flush=True)
        if sha256(archive)!=CAIDAS_HASH:raise ValueError('Paquete incorrecto')
        target=tmp/'dataset';target.mkdir()
        extraer_seguro(archive,target)
        if sha256(target/'manifest.json')!=CAIDAS_MANIFEST:raise ValueError('Manifiesto incorrecto')
        verificar_dataset(target);target.rename(path)
    return path

def obtener_armas(drive,cache):
    path=cache/'armas-v1'
    if path.exists():
        rows=json.loads((path/'manifest_armas.json').read_text())
        for row in rows:
            if sha256(path/row['archivo'])!=row['sha256'] or sha256(path/row['etiqueta'])!=row['sha256_label']:raise ValueError('Caché armas alterada')
        return path
    source=drive/'armas_sinteticas_v1.zip'
    if sha256(source)!=ARMAS_HASH:raise ValueError('Archivo armas alterado')
    with tempfile.TemporaryDirectory(dir=cache) as td:
        tmp=Path(td)
        extraer_seguro(source,tmp)
        roots=list(tmp.glob('*/data.yaml'))
        if len(roots)!=1:raise ValueError('Estructura armas incorrecta')
        preparar_armas(roots[0].parent,path)
    return path

def obtener_audio(drive,cache):
    # El archivo original es pequeño; se comprueba antes de extraer.
    src=drive/'sesa_audio_v1.zip'
    if sha256(src)!=AUDIO_HASH:raise ValueError('Archivo de audio alterado')
    with tempfile.TemporaryDirectory(dir=cache) as td:
        t=Path(td)
        extraer_seguro(src,t)
        source=t/'SESA'
        files=list(source.glob('*/*.wav'))
        if len(files)!=585:raise ValueError('Número de audios incorrecto')
        dest=cache/'sesa-v1'
        if dest.exists():
            for f in files:
                if sha256(dest/f.relative_to(source))!=sha256(f):raise ValueError('Caché audio alterada')
            return dest
        source.rename(dest)
    return dest

def main(drive,cache,etapas):
    import torch
    cache.mkdir(parents=True,exist_ok=True)
    run_id=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    results=drive/'resultados_seguridad_integral'/run_id
    results.mkdir(parents=True,exist_ok=False)
    estado={}
    here=Path(__file__).resolve().parent
    for stage in etapas:
        print('\nETAPA:',stage,flush=True)
        try:
            if stage=='audio':
                ds=obtener_audio(drive,cache)
                cmds=[str(here/'entrenar_audio_sesa.py'),str(ds),str(results/'audio')]
            elif stage=='caidas':
                ds=obtener_caidas(drive,cache)
                rasgos=drive/'cache'/('pose_caidas_v1_'+('cuda' if torch.cuda.is_available() else 'cpu')+'.json')
                cmds=[str(here/'entrenar_caidas_pose.py'),str(ds),str(rasgos),str(results/'caidas')]
            elif stage=='armas':
                ds=obtener_armas(drive,cache)
                cmds=[str(here/'entrenar_armas_yolo26.py'),str(ds),str(ds),str(results/'armas'),'--epochs','15']
            else:raise ValueError('Etapa desconocida')
            subprocess.run([sys.executable,*cmds],check=True,cwd=str(cache))
            estado[stage]='terminada'
        except Exception as e:
            estado[stage]=f'error: {type(e).__name__}: {e}'
            print(estado[stage],flush=True)
        finally:(results/'estado.json').write_text(json.dumps(estado,indent=2,ensure_ascii=False))
    print('Resultados en:',results,flush=True)
    if any(v!='terminada' for v in estado.values()):raise SystemExit('Alguna etapa falló; consulte estado.json')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('drive',type=Path);p.add_argument('--cache',type=Path,default=Path('/content/scv_integral_cache'))
    p.add_argument('--etapas',nargs='+',choices=['audio','caidas','armas'],default=['audio','caidas','armas'])
    a=p.parse_args();main(a.drive,a.cache,a.etapas)
