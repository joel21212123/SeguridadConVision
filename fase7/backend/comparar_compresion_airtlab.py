"""Compara el candidato V1 antes/después de reducir resolución, sólo con train."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torchvision.models.video import r3d_18, R3D_18_Weights

from entrenar_peleas_r3d import leer_clip
from entrenar_peleas_v2 import predecir
from preparar_videos_nube import verificar_dataset, sha256


def comparar(originales,comprimidos,pesos_path):
    m=verificar_dataset(comprimidos);filas=[]
    for label in (0,1):
        grupos=sorted({f['grupo'] for f in m['videos'] if f['split']=='train' and f['clase']==label})[:3]
        filas.extend(f for f in m['videos'] if f['grupo'] in grupos and f['split']=='train')
    if len(filas)!=12:raise ValueError('Se requieren seis pares de cámara de train')
    torch.set_num_threads(2);device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    pesos=R3D_18_Weights.KINETICS400_V1;modelo=r3d_18(weights=pesos).to(device).eval();modelo.fc=nn.Identity()
    transform=pesos.transforms();head=torch.load(pesos_path,map_location='cpu',weights_only=True);out=[]
    with torch.inference_mode():
        for f in filas:
            original=originales/'violence-detection-dataset'/Path(f['archivo']).relative_to('airtlab')
            if sha256(original)!=f['sha256_original']:raise ValueError('El original cambió')
            scores=[]
            for p in [original,comprimidos/f['archivo']]:
                x=modelo(transform(leer_clip(p)).unsqueeze(0).to(device)).cpu().numpy()
                scores.append(float(predecir(head,x)[0]))
            umbral=float(head['threshold']);out.append(dict(archivo=f['archivo'],clase=f['clase'],split='train',
                original=scores[0],comprimido=scores[1],misma_decision=(scores[0]>=umbral)==(scores[1]>=umbral)))
            print(f'{len(out)}/{len(filas)} pares comparados',flush=True)
    return dict(muestra=len(out),misma_decision=sum(f['misma_decision'] for f in out),
        desviacion_media_abs=float(np.mean([abs(f['original']-f['comprimido']) for f in out])),
        umbral=float(head['threshold']),pesos_sha256=sha256(pesos_path),filas=out,
        limitacion='Muestra de train no aleatoria: sólo control de compresión, no evaluación externa ni garantía para armas.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('originales',type=Path);p.add_argument('comprimidos',type=Path)
    p.add_argument('pesos',type=Path);p.add_argument('salida',type=Path);a=p.parse_args()
    a.salida.write_text(json.dumps(comparar(a.originales,a.comprimidos,a.pesos),indent=2,ensure_ascii=False))
