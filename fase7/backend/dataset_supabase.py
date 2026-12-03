"""Descarga un dataset privado por token limitado y verifica todos sus hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import urllib.error
import urllib.request
from urllib.parse import urlparse
import zipfile

from preparar_videos_nube import sha256, verificar_dataset


def catalogo(config, token):
    if not token:
        raise ValueError('Define SCV_TRAINING_TOKEN o usa --token-file')
    req = urllib.request.Request(config['url']+'/functions/v1/training-access',
        data=b'{"op":"download"}', method='POST',
        headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'Acceso Supabase HTTP {e.code}; revisa token y caducidad') from None
    if data.get('dataset') != config['dataset_id'] or data.get('archive_sha256') != config['archive_sha256']:
        raise ValueError('El catálogo no coincide con la versión esperada')
    return data


def descargar_archivo(archivo, destino, config):
    if destino.exists() and sha256(destino) == archivo['sha256']:
        return
    u = urlparse(archivo['signed_url'])
    if u.scheme != 'https' or u.hostname != urlparse(config['url']).hostname:
        raise ValueError('URL de descarga fuera del proyecto configurado')
    if not 0 < archivo['bytes'] <= 50000000:
        raise ValueError('Tamaño de objeto fuera de límite')
    temp = destino.with_suffix(destino.suffix+'.parcial')
    destino.parent.mkdir(parents=True,exist_ok=True)
    h = hashlib.sha256()
    total = 0
    try:
        try:
            with urllib.request.urlopen(archivo['signed_url'],timeout=120) as r, temp.open('wb') as f:
                while bloque := r.read(1024*1024):
                    total += len(bloque)
                    if total > archivo['bytes']:
                        raise ValueError('El servidor envió más bytes que los registrados')
                    h.update(bloque)
                    f.write(bloque)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f'Descarga HTTP {e.code}; renueva el acceso') from None
        if total != archivo['bytes'] or h.hexdigest() != archivo['sha256']:
            raise ValueError('Tamaño o SHA256 incorrecto')
        temp.replace(destino)
    finally:
        temp.unlink(missing_ok=True)


def extraer_seguro(archivo, destino):
    destino = destino.resolve()
    with zipfile.ZipFile(archivo) as z:
        total = 0
        for item in z.infolist():
            ruta = (destino/item.filename).resolve()
            total += item.file_size
            if destino not in ruta.parents or total > 150*1024*1024:
                raise ValueError('Ruta o tamaño del ZIP no permitido')
        z.extractall(destino)


def obtener(config, cache, token):
    cache = cache.resolve()
    dataset = cache/config['dataset_id']
    if (dataset/'manifest.json').exists():
        if sha256(dataset/'manifest.json') != config['manifest_sha256']:
            raise ValueError('Manifiesto de caché alterado')
        verificar_dataset(dataset)
        print('Caché verificada: no se descargan de nuevo los videos',flush=True)
        return dataset
    if dataset.exists():
        raise FileExistsError('Caché incompleta: usa una ruta nueva')
    data = catalogo(config, token)
    partes = sorted([f for f in data['files'] if f['kind']=='dataset'],key=lambda f:f['part'])
    if [f['part'] for f in partes] != list(range(config['parts'])):
        raise ValueError('Partes incompletas o repetidas')
    if sum(f['bytes'] for f in partes) != config['archive_bytes']:
        raise ValueError('Tamaño de paquete inesperado')
    cache.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='descarga_',dir=cache) as td:
        temp = Path(td)
        paquete = temp/'dataset.zip'
        with paquete.open('wb') as completo:
            for i,f in enumerate(partes):
                parte = temp/f'parte{i}'
                descargar_archivo(f,parte,config)
                with parte.open('rb') as p:
                    shutil.copyfileobj(p,completo)
                parte.unlink()
                print(f'Parte {i+1}/{len(partes)} verificada',flush=True)
        if sha256(paquete) != config['archive_sha256']:
            raise ValueError('SHA256 del ZIP reconstruido incorrecto')
        extraido = temp/'extraido'
        extraido.mkdir()
        extraer_seguro(paquete,extraido)
        if sha256(extraido/'manifest.json') != config['manifest_sha256']:
            raise ValueError('Manifiesto no coincide con la versión fijada')
        verificar_dataset(extraido)
        extraido.replace(dataset)
    # Sólo queda el dataset (86 MB), no sus partes ni el ZIP duplicado.
    return dataset


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,default=Path(__file__).resolve().parents[1]/'supabase/dataset_config.json')
    p.add_argument('--cache',type=Path,default=Path('backend/datos/fase_07/cache'))
    p.add_argument('--token-file',type=Path,help='Archivo privado con el token; no subir a Git')
    a = p.parse_args()
    config = json.loads(a.config.read_text(encoding='utf-8'))
    token = a.token_file.read_text().strip() if a.token_file else os.environ.get('SCV_TRAINING_TOKEN','')
    print(obtener(config,a.cache,token))


if __name__=='__main__':
    main()
