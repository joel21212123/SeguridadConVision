"""Ejecuta los clasificadores de Fase 3 para un clip y su pista WAV opcional."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parent


def ejecutar(script, *args, capturar=False):
    return subprocess.run([sys.executable, str(RAIZ/script), *(str(a) for a in args)],
                          check=True, encoding="utf-8", capture_output=capturar,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video', type=Path)
    p.add_argument('--wav', type=Path, help='Pista sincronizada en WAV PCM16 a 16 kHz')
    p.add_argument('--salida', type=Path, required=True)
    a = p.parse_args()
    video = a.video.resolve(strict=True)
    wav = a.wav.resolve(strict=True) if a.wav else None
    salida = a.salida.resolve()
    salida.mkdir(parents=True, exist_ok=False)
    pelea = json.loads(ejecutar('clasificar_pelea_fase3.py', RAIZ.parent/'modelos/peleas-fase3',
                                '--video', video, capturar=True).strip().splitlines()[-1])
    armas = Path(ejecutar('analizar_video_fase3.py', video, '--salida', salida/'objetos',
                          capturar=True).strip().splitlines()[-1])
    if wav:
        ejecutar('analizar_audio_fase3.py', wav, '--salida', salida/'audio.json')
    informe = dict(estado='pendiente_revision_humana', video=video.name, pelea=pelea,
                   objetos=str(armas.relative_to(salida)),
                   audio='audio.json' if wav else None)
    (salida/'informe.json').write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding='utf-8')
    print(salida/'informe.json')


if __name__ == '__main__':
    main()
