"""Proceso aislado MediaPipe YAMNet. Entrada PCM de cuatro segundos por stdin."""
import argparse
import json
import math
from pathlib import Path
import sys

# Traducciones para clases relevantes; las demás conservan su nombre original.
TRAD={"Speech":"Voces","Screaming":"Gritos","Shout":"Grito / voz alta",
      "Yell":"Grito","Crying, sobbing":"Llanto","Gunshot, gunfire":"Disparo / arma de fuego",
      "Machine gun":"Ametralladora","Explosion":"Explosion","Shatter":"Rotura",
      "Glass":"Vidrio","Glass breaking":"Vidrio roto","Siren":"Sirena",
      "Alarm":"Alarma","Smoke detector, smoke alarm":"Alarma de humo",
      "Fire alarm":"Alarma de incendio","Vehicle horn, car horn, honking":"Bocina",
      "Music":"Musica","Silence":"Silencio","Dog":"Perro","Bark":"Ladrido"}


PRIORIDAD={"Screaming","Shout","Yell","Gunshot, gunfire","Machine gun","Explosion",
           "Shatter","Glass breaking","Siren","Alarm","Smoke detector, smoke alarm","Fire alarm"}

def resumir(resultados):
    scores={}
    for resultado in resultados:
        for clasificacion in resultado.classifications:
            for c in clasificacion.categories:
                label=c.category_name
                score=float(c.score)
                if label and math.isfinite(score) and 0<=score<=1:
                    scores[label]=max(scores.get(label,0.),score)
    if not scores:raise ValueError("Sin categorias validas")
    orden=sorted(scores.items(),key=lambda kv:(-kv[1],kv[0]))
    principales=orden[:5]
    # Los scores son candidatos no calibrados. No asignar delitos ni emergencias.
    extra=[(k,v) for k,v in orden if k in PRIORIDAD and v>=.35 and k not in dict(principales)][:3]
    return [{"clase":k,"etiqueta":TRAD.get(k,k),"score":v,"revisar":bool(k in PRIORIDAD and v>=.35)}
            for k,v in principales+extra]


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--modelo",type=Path,required=True)
    a=p.parse_args()
    import numpy as np
    import mediapipe as mp
    opts=mp.tasks.audio.AudioClassifierOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(a.modelo)),
        running_mode=mp.tasks.audio.RunningMode.AUDIO_CLIPS,max_results=-1,score_threshold=0.)
    with mp.tasks.audio.AudioClassifier.create_from_options(opts) as model:
        print(json.dumps({"estado":"listo"}),flush=True)
        while True:
            pcm=sys.stdin.buffer.read(128000)
            if len(pcm)!=128000:break
            raw=np.frombuffer(pcm,dtype="<i2").astype(np.float32)/32768.
            audio=mp.tasks.components.containers.AudioData.create_from_array(raw,sample_rate=16000)
            res=resumir(model.classify(audio))
            print(json.dumps({"resultados":res},ensure_ascii=True,allow_nan=False),flush=True)
    return 0


if __name__=="__main__":raise SystemExit(main())
