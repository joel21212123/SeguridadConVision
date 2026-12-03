import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preparar_videos_nube import (comprimir, fuentes_desde_texto, inspeccionar,
                                  particion, preparar, sha256, verificar_dataset)


def test_fuentes_ambiguas_y_ausentes_se_excluyen(tmp_path):
    p = tmp_path/'videos.txt'
    p.write_text('https://a\nfi001: 0-2\nhttps://b\nfi001: 2-4\n', encoding='utf-8')
    assert fuentes_desde_texto(p)['fi001'] is None
    assert particion(None) == 'excluido_sin_fuente'


def test_fuente_comparte_split_y_test_historico():
    for i in range(100):
        fuente = f'https://ejemplo/{i}'
        split = particion(fuente)
        assert split == particion(fuente)
        assert (split == 'test') == (hashlib.sha256(fuente.encode()).digest()[0] < 64)


def test_rechaza_salidas_que_pisan_originales(tmp_path):
    entrada = tmp_path/'originales'
    entrada.mkdir()
    with pytest.raises(ValueError):
        preparar(entrada, entrada/'comprimidos')


def test_hash_y_fuga_de_fuentes(tmp_path):
    for nombre in ('a.mp4', 'b.mp4'):
        (tmp_path/nombre).write_bytes(b'contenido')
    filas = [dict(archivo=n, sha256=sha256(tmp_path/n), fuente='https://misma', split=s)
             for n,s in [('a.mp4','train'), ('b.mp4','test')]]
    p = tmp_path/'manifest.json'
    p.write_text(json.dumps(dict(videos=filas)))
    with pytest.raises(ValueError, match='Fuga'):
        verificar_dataset(tmp_path)
    filas[1]['split'] = 'train'
    p.write_text(json.dumps(dict(videos=filas)))
    verificar_dataset(tmp_path)
    (tmp_path/'a.mp4').write_bytes(b'alterado')
    with pytest.raises(ValueError, match='Hash'):
        verificar_dataset(tmp_path)


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='Requiere FFmpeg')
def test_conversion_real_preserva_audio_cuadros_y_original(tmp_path):
    origen = tmp_path/'original.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
        'testsrc2=size=320x240:rate=24:duration=1','-f','lavfi','-i',
        'sine=frequency=1000:sample_rate=48000:duration=1','-c:v','libx264',
        '-crf','5','-c:a','aac','-shortest', str(origen)],check=True)
    h = sha256(origen)
    destino = tmp_path/'salida.mp4'
    r = comprimir(origen, destino, ssim_min=.90)
    assert sha256(origen) == h
    assert destino.stat().st_size <= origen.stat().st_size
    assert r['final']['cuadros'] == 24
    assert r['final']['audio'] == inspeccionar(origen)['audio']
    def audio_hash(p):
        return subprocess.check_output(['ffmpeg','-v','error','-i',str(p),
            '-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'])
    assert audio_hash(origen) == audio_hash(destino)
    with pytest.raises(FileExistsError):
        comprimir(origen, destino)


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='Requiere FFmpeg')
def test_video_corrupto_no_se_publica(tmp_path):
    origen = tmp_path/'roto.mp4'
    origen.write_bytes(b'no es un video')
    salida = tmp_path/'salida.mp4'
    with pytest.raises(subprocess.CalledProcessError):
        comprimir(origen, salida)
    assert not salida.exists()
