"""Entrena la referencia ligera usando train/val/test del manifiesto verificado.

No sustituye el detector en vivo ni entrena armas, caídas o audio.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from clasificar_pelea_fase3 import rasgos
from preparar_videos_nube import sha256, verificar_dataset


def metricas(y, pred):
    tp = int(np.sum((y == 1) & pred))
    fp = int(np.sum((y == 0) & pred))
    fn = int(np.sum((y == 1) & ~pred))
    tn = int(np.sum((y == 0) & ~pred))
    return dict(TP=tp, FP=fp, FN=fn, TN=tn,
                precision=tp/max(1, tp+fp), recall=tp/max(1, tp+fn),
                f1=2*tp/max(1, 2*tp+fp+fn))


def entrenar(carpeta, salida):
    data = verificar_dataset(carpeta)
    if salida.exists():
        raise FileExistsError('Usa una salida nueva; no se reemplaza el modelo actual')
    conjuntos = {}
    errores = []
    for split in ('train', 'val', 'test'):
        filas = [v for v in data['videos'] if v['split'] == split]
        if {v['clase'] for v in filas} != {0, 1}:
            raise ValueError(f'{split} requiere positivos y negativos')
        x, y, nombres = [], [], []
        for v in filas:
            try:
                x.append(rasgos(carpeta/v['archivo']))
            except ValueError as e:
                errores.append(dict(archivo=v['archivo'], error=str(e)))
                continue
            y.append(v['clase'])
            nombres.append(v['archivo'])
        if set(y) != {0, 1}:
            raise ValueError(f'{split} sin suficientes clips analizables')
        conjuntos[split] = (np.stack(x), np.asarray(y), nombres)
        print(f'{split}: {len(y)} clips analizables', flush=True)
    x, y, _ = conjuntos['train']
    media = x.mean(0)
    escala = np.maximum(x.std(0), 1e-5)
    z = np.column_stack(((x-media)/escala, np.ones(len(x))))
    reg = np.eye(z.shape[1])
    reg[-1, -1] = 0
    pesos = np.linalg.solve(z.T@z + reg, z.T@y)

    def puntajes(split):
        x = conjuntos[split][0]
        return ((x-media)/escala) @ pesos[:-1] + pesos[-1]

    # El umbral se elige sólo con validación, jamás con test.
    val = puntajes('val')
    umbral = max(np.linspace(.1, .9, 33), key=lambda t:
        (metricas(conjuntos['val'][1], val >= t)['f1'], -abs(t-.5)))
    resultados = {s: metricas(conjuntos[s][1], puntajes(s) >= umbral)
                  for s in ('train', 'val', 'test')}
    informe = dict(estado='experimental_no_integrar',
        tipo='referencia_lineal_flujo_optico', umbral=float(umbral),
        manifiesto_sha256=sha256(carpeta/'manifest.json'),
        conteos={s: len(conjuntos[s][1]) for s in conjuntos}, metricas=resultados,
        archivos={s: conjuntos[s][2] for s in conjuntos}, errores=errores,
        media=media.tolist(), escala=escala.tolist(), pesos=pesos.tolist(),
        limitaciones=['Dataset pequeño; el test ya se utilizó en pruebas históricas.',
            'No demuestra generalización a cámaras nuevas.',
            'No identifica personas ni confirma delitos.',
            'Candidato aislado; no se activa en el monitor.',
            'Clasificar una pelea no equivale a localizar armas o detectar caídas.'])
    salida.mkdir(parents=True, exist_ok=False)
    (salida/'informe.json').write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(dict(umbral=float(umbral), metricas=resultados), indent=2))
    return informe


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset', type=Path)
    p.add_argument('salida', type=Path)
    a = p.parse_args()
    entrenar(a.dataset.resolve(strict=True), a.salida.resolve())
