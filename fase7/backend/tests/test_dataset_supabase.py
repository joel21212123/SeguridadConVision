import hashlib
import json
from pathlib import Path
import sys
import zipfile

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dataset_supabase import extraer_seguro,obtener,descargar_archivo


def test_zip_no_puede_salir_del_directorio(tmp_path):
    p=tmp_path/'malicioso.zip'
    with zipfile.ZipFile(p,'w') as z:
        z.writestr('../fuera.txt','contenido')
    with pytest.raises(ValueError,match='Ruta'):
        extraer_seguro(p,tmp_path/'destino')
    assert not (tmp_path/'fuera.txt').exists()


def test_url_firmada_no_puede_enviar_datos_a_otro_host(tmp_path):
    a=dict(signed_url='https://otro.example/secreto',sha256='0'*64,bytes=10)
    with pytest.raises(ValueError,match='fuera'):
        descargar_archivo(a,tmp_path/'parte',dict(url='https://proyecto.supabase.co'))


def test_cache_manipulada_falla_antes_de_usar_la_red(tmp_path):
    p=tmp_path/'peleas-v1';p.mkdir()
    (p/'manifest.json').write_text('contenido alterado')
    config=dict(dataset_id='peleas-v1',manifest_sha256='0'*64)
    with pytest.raises(ValueError,match='alterado'):
        obtener(config,tmp_path,'')


def test_cache_verificada_funciona_sin_token_y_sin_red(tmp_path):
    p=tmp_path/'peleas-v1';p.mkdir()
    (p/'clip.mp4').write_bytes(b'video de prueba')
    manifest=dict(videos=[dict(archivo='clip.mp4',sha256=hashlib.sha256(b'video de prueba').hexdigest(),fuente='fuente',split='train')])
    raw=json.dumps(manifest).encode();(p/'manifest.json').write_bytes(raw)
    config=dict(dataset_id='peleas-v1',manifest_sha256=hashlib.sha256(raw).hexdigest())
    assert obtener(config,tmp_path,'')==p
