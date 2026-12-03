"""Busca indicios acústicos de disparo en archivos WAV PCM16."""
import argparse
import json
import wave
from pathlib import Path

import numpy as np
import torch
from transformers import ASTFeatureExtractor, ASTForAudioClassification


def analizar(ruta, carpeta_modelo, umbral):
    extractor = ASTFeatureExtractor.from_pretrained(carpeta_modelo, local_files_only=True)
    dispositivo = 'cuda' if torch.cuda.is_available() else 'cpu'
    modelo = ASTForAudioClassification.from_pretrained(
        carpeta_modelo, local_files_only=True, use_safetensors=True).to(dispositivo).eval()
    etiquetas = modelo.config.id2label
    indice = next(i for i, etiqueta in etiquetas.items() if etiqueta == 'Gunshot, gunfire')
    frecuencia = extractor.sampling_rate
    resultado = dict(archivo=ruta.name, dispositivo=dispositivo, umbral=umbral,
                     ventanas=[], estado='pendiente_revision_humana')
    with wave.open(str(ruta), 'rb') as fuente, torch.inference_mode():
        if fuente.getsampwidth() != 2 or fuente.getframerate() != frecuencia:
            raise ValueError(f'Se requiere WAV PCM16 de {frecuencia} Hz')
        canales = fuente.getnchannels()
        if not fuente.getnframes():
            raise ValueError('El WAV está vacío')
        while True:
            segundo = fuente.tell()/frecuencia
            bloque = fuente.readframes(5 * frecuencia)
            if not bloque:
                break
            audio = np.frombuffer(bloque, dtype='<i2').reshape(-1, canales).mean(axis=1)
            audio = np.pad(audio.astype(np.float32)/32768, (0, max(0, frecuencia-len(audio))))
            entrada = extractor(audio, sampling_rate=frecuencia, return_tensors='pt').to(dispositivo)
            puntajes = modelo(**entrada).logits[0].sigmoid().cpu()
            puntuacion = float(puntajes[indice])
            resultado['ventanas'].append(dict(inicio_s=segundo,
                fin_s=fuente.tell()/frecuencia, puntuacion=puntuacion,
                posible_disparo=puntuacion>=umbral, etiqueta_principal=etiquetas[int(puntajes.argmax())]))
    return resultado


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('wav', type=Path)
    p.add_argument('--salida', type=Path, required=True)
    p.add_argument('--umbral', type=float, default=.5)
    a = p.parse_args()
    if not 0 < a.umbral <= 1:
        p.error('Umbral entre 0 y 1')
    carpeta = Path(__file__).resolve().parent.parent/'modelos/ast-fase3'
    informe = analizar(a.wav.resolve(strict=True), carpeta, a.umbral)
    a.salida.write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
