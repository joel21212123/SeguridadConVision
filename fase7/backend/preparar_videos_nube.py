"""Comprime MP4 sin cambiar FPS, resolución o audio; valida y crea un manifiesto."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

REVISION = 'ff83b7c521e5ca4eb67a212cc42dbc54f39d6290'
ORIGEN = 'https://github.com/seymanurakti/fight-detection-surv-dataset'


def ejecutar(args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True,
                          text=True, encoding='utf-8', errors='replace')


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b''):
            h.update(bloque)
    return h.hexdigest()


def inspeccionar(path):
    data = json.loads(ejecutar(['ffprobe', '-v', 'error', '-count_frames',
        '-show_streams', '-show_format', '-of', 'json', path]).stdout)
    videos = [s for s in data['streams'] if s['codec_type'] == 'video']
    if len(videos) != 1:
        raise ValueError(f'Se requiere una pista de video: {path}')
    v = videos[0]
    cuadros = int(v.get('nb_read_frames', 0))
    fps = v['avg_frame_rate']
    duracion = float(v.get('duration', data['format'].get('duration', 0)))
    if cuadros < 2 or Fraction(fps) <= 0 or duracion <= 0:
        raise ValueError(f'Video sin cuadros/FPS/duración válidos: {path}')
    audio = [{k: s.get(k) for k in ('codec_name', 'sample_rate', 'channels')}
             for s in data['streams'] if s['codec_type'] == 'audio']
    return dict(width=v['width'], height=v['height'], fps=fps, cuadros=cuadros,
                duracion_s=duracion, codec=v['codec_name'], audio=audio)


def verificar_decodificacion(path):
    ejecutar(['ffmpeg', '-v', 'error', '-xerror', '-i', path, '-map', '0:v:0',
              '-map', '0:a?', '-f', 'null', '-'])


def medir_ssim(original, candidato):
    # Mismo tamaño, FPS y número de cuadros: no se compara con referencia reducida.
    r = ejecutar(['ffmpeg', '-hide_banner', '-threads', '1', '-i', original,
        '-threads', '1', '-i', candidato, '-lavfi',
        '[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]ssim',
        '-an', '-f', 'null', '-'])
    import re
    valores = re.findall(r'All:([0-9.]+)', r.stderr)
    if not valores:
        raise ValueError('FFmpeg no devolvió SSIM')
    return float(valores[-1])


def comprimir(original, destino, crf=20, ssim_min=.97):
    if destino.exists():
        raise FileExistsError(destino)
    antes = inspeccionar(original)
    verificar_decodificacion(original)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temp = destino.with_name(destino.stem + '.parcial.mp4')
    if temp.exists():
        raise FileExistsError(temp)
    try:
        ejecutar(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-i', original,
            '-map', '0:v:0', '-map', '0:a?', '-c:v', 'libx264', '-preset', 'medium',
            '-crf', str(crf), '-threads', '2', '-pix_fmt', 'yuv420p',
            '-fps_mode', 'passthrough', '-c:a', 'copy', '-movflags', '+faststart', temp])
        despues = inspeccionar(temp)
        verificar_decodificacion(temp)
        for campo in ('width', 'height', 'fps', 'cuadros', 'audio'):
            if antes[campo] != despues[campo]:
                raise ValueError(f'Cambió {campo}; se rechaza la conversión: {original}')
        if abs(antes['duracion_s'] - despues['duracion_s']) > .05:
            raise ValueError('La duración cambió')
        ssim = medir_ssim(original, temp)
        if temp.stat().st_size >= original.stat().st_size:
            motivo = 'original_mas_pequeno'
        elif ssim < ssim_min:
            motivo = 'original_por_ssim'
        else:
            motivo = 'comprimido'
        if motivo == 'comprimido':
            temp.replace(destino)
        else:
            shutil.copyfile(original, destino)
        return dict(modo=motivo, ssim_candidato=ssim,
            bytes_original=original.stat().st_size, bytes_final=destino.stat().st_size,
            sha256_original=sha256(original), sha256=sha256(destino),
            original=antes, final=inspeccionar(destino))
    finally:
        temp.unlink(missing_ok=True)


def fuentes_desde_texto(path):
    fuentes = {}
    fuente = None
    for linea in path.read_text(encoding='utf-8-sig').splitlines():
        linea = linea.strip()
        if linea.startswith('https://'):
            fuente = linea
        elif ':' in linea and fuente:
            nombre = linea.split(':', 1)[0].strip().lower()
            if nombre in fuentes and fuentes[nombre] != fuente:
                # No adivinar qué enlace corresponde al clip duplicado.
                fuentes[nombre] = None
            else:
                fuentes[nombre] = fuente
    return fuentes


def particion(fuente):
    if not fuente:
        return 'excluido_sin_fuente'
    h = hashlib.sha256(fuente.encode()).digest()
    # Conserva exactamente el test del clasificador existente. La validación
    # sale del antiguo train; ningún video fuente puede cruzar particiones.
    return 'test' if h[0] < 64 else ('val' if h[1] < 51 else 'train')


def preparar(entrada, salida, crf=20, ssim_min=.97):
    entrada = entrada.resolve(strict=True)
    salida = salida.resolve()
    if salida == entrada or entrada in salida.parents or salida in entrada.parents:
        raise ValueError('Entrada y salida deben ser directorios separados')
    if not 0 <= crf <= 51 or not 0 < ssim_min <= 1:
        raise ValueError('CRF o SSIM inválido')
    videos = sorted(entrada.glob('fight/*.mp4')) + sorted(entrada.glob('noFight/*.mp4'))
    if not videos:
        raise ValueError('No hay MP4 en fight/ y noFight/')
    fuentes = fuentes_desde_texto(entrada/'videos.txt')
    if salida.exists():
        raise FileExistsError('Usa una carpeta de salida nueva')
    salida.mkdir(parents=True)
    informe = dict(version=1, dataset=ORIGEN, revision=REVISION,
        parametros=dict(crf=crf, ssim_min=ssim_min, resolucion='original',
                        fps='original', audio='copia_sin_recodificar'), videos=[])
    # Se registra sólo un lote completo. Una interrupción nunca da un ZIP listo.
    for i, original in enumerate(videos, 1):
        relativo = original.relative_to(entrada)
        fuente = fuentes.get(original.stem.lower())
        fila = dict(archivo=relativo.as_posix(), clase=int(original.parent.name=='fight'),
                    fuente=fuente, split=particion(fuente))
        fila.update(comprimir(original, salida/relativo, crf, ssim_min))
        informe['videos'].append(fila)
        if i % 10 == 0 or i == len(videos):
            print(f'{i}/{len(videos)} videos verificados', flush=True)
    for nombre in ('videos.txt', 'LICENSE', 'README.md'):
        if (entrada/nombre).exists():
            shutil.copyfile(entrada/nombre, salida/nombre)
    informe['resumen'] = dict(videos=len(videos),
        bytes_original=sum(v['bytes_original'] for v in informe['videos']),
        bytes_final=sum(v['bytes_final'] for v in informe['videos']),
        modos=dict(Counter(v['modo'] for v in informe['videos'])),
        particiones=dict(Counter(v['split'] for v in informe['videos'])))
    informe['resumen']['ahorro_porcentaje'] = round(100 * (1 -
        informe['resumen']['bytes_final']/informe['resumen']['bytes_original']), 2)
    (salida/'manifest.json').write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding='utf-8')
    return informe


def verificar_dataset(carpeta):
    carpeta = carpeta.resolve(strict=True)
    manifiesto = json.loads((carpeta/'manifest.json').read_text(encoding='utf-8'))
    grupos = {}
    archivos = set()
    for fila in manifiesto['videos']:
        archivo = (carpeta/fila['archivo']).resolve()
        if carpeta not in archivo.parents or archivo in archivos:
            raise ValueError('Ruta inválida o repetida en manifiesto')
        archivos.add(archivo)
        if sha256(archivo) != fila['sha256']:
            raise ValueError(f'Hash incorrecto: {fila["archivo"]}')
        fuente = fila['fuente']
        if fuente:
            if fuente in grupos and grupos[fuente] != fila['split']:
                raise ValueError('Fuga de fuente entre particiones')
            grupos[fuente] = fila['split']
        elif fila['split'] != 'excluido_sin_fuente':
            raise ValueError('Clip sin fuente no puede entrenarse ni evaluarse')
    if not archivos:
        raise ValueError('Manifiesto vacío')
    return manifiesto


def empaquetar(carpeta, destino):
    verificar_dataset(carpeta)
    with zipfile.ZipFile(destino, 'x', compression=zipfile.ZIP_STORED) as z:
        for p in sorted(carpeta.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(carpeta))
    with zipfile.ZipFile(destino) as z:
        if z.testzip():
            raise ValueError('ZIP corrupto')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('entrada', type=Path)
    p.add_argument('salida', type=Path)
    p.add_argument('--crf', type=int, default=20)
    p.add_argument('--ssim-min', type=float, default=.97)
    p.add_argument('--zip', type=Path)
    a = p.parse_args()
    for programa in ('ffmpeg', 'ffprobe'):
        if not shutil.which(programa):
            p.error(f'Instala {programa} y añádelo al PATH')
    informe = preparar(a.entrada, a.salida, a.crf, a.ssim_min)
    verificar_dataset(a.salida)
    if a.zip:
        empaquetar(a.salida, a.zip)
    print(json.dumps(informe['resumen'], indent=2))


if __name__ == '__main__':
    main()
