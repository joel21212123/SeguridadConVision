"""Reproducción de pesos congelados Fase 7 sobre clips autorizados. Nunca registra eventos."""
import argparse
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math
import os
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DATOS = ROOT / "fase8" / "datos"
R3D_V1_HASH = "5f79e27b7596719946c675bcfa71671cb39efe39338b1672f3cbc7e7f86ec221"


def check_hash(path, expected):
    path = Path(path)
    if not path.is_file():
        raise ValueError("Falta peso esperado")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != expected:
        raise ValueError("Hash de peso distinto; se rechaza cargar")
    return path


def metadatos(video):
    import cv2
    cap = cv2.VideoCapture(str(video))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        if not cap.isOpened() or n < 2 or not math.isfinite(fps) or not 1 <= fps <= 120 or n/fps > 120:
            raise ValueError("Clip ilegible o duración superior a 120 s")
        return n, fps
    finally:
        cap.release()


def caidas(base, video, device, n, fps):
    import joblib
    from ultralytics import YOLO
    from validar_cierre_fase7 import (MODEL_FALL, MODEL_FALL_HASH, MODEL_POSE_HASH,
                                       spans, sample32, read_predictions, fall_features, score_model)
    data = joblib.load(check_hash(base / MODEL_FALL, MODEL_FALL_HASH))
    if data["umbral"] != .9 or data["extractor"] != "cauca-box-pose-v2-32":
        raise ValueError("Candidato distinto")
    pose = YOLO("yolo26n-pose.pt")
    check_hash(Path(pose.ckpt_path), MODEL_POSE_HASH)
    windows = [(a,b,sample32(a,b)) for a,b in spans(n, max(1,round(fps*6)),max(1,round(fps*2)))]
    indices = sorted({i for _,_,ids in windows if ids is not None for i in ids})
    if not indices:
        return {"estado":"cobertura_insuficiente","ventanas":[]}
    pred = read_predictions(video, indices, pose, device,.15)
    out=[]
    for a,b,ids in windows:
        feat,cov = fall_features(pred,ids) if ids is not None else (None,0)
        score = score_model(data["modelo"],feat)
        if score is not None and not math.isfinite(score):
            raise ValueError("Score inválido")
        out.append({"inicio_s":a/fps,"fin_s":b/fps,"score":score,"cobertura":cov,
                    "indicio_experimental":None if score is None else score>=.9})
    return {"estado":"experimental_revision_humana","umbral":.9,"ventanas":out}


def armas(base,video,device,n,fps):
    from ultralytics import YOLO
    from validar_cierre_fase7 import MODEL_WEAPON,MODEL_WEAPON_HASH,read_predictions,persistence
    model=YOLO(str(check_hash(base/MODEL_WEAPON,MODEL_WEAPON_HASH)))
    idx=sorted({round(t*fps/5) for t in range(math.ceil(n*5/fps)) if round(t*fps/5)<n})
    pred=read_predictions(video,idx,model,device,.001)
    scores=[float(pred[i][1].max()) if len(pred[i][1]) else 0. for i in idx]
    if not all(math.isfinite(s) for s in scores):
        raise ValueError("Score inválido")
    flags=[s>=.05 for s in scores]
    return {"estado":"experimental_no_integrar","umbral":.05,
            "muestras":[{"t":i/fps,"score":s,"indicio_experimental":f,"persistente":p}
                        for i,s,f,p in zip(idx,scores,flags,persistence(flags,2))],
            "advertencia":"El candidato produjo alarmas en 10/10 grabaciones negativas UCLM; no habilitar."}


def audio(base,archivo):
    import joblib
    from scipy.io import wavfile
    from entrenar_audio_sesa import extraer
    from validar_cierre_fase7 import MODEL_AUDIO, MODEL_AUDIO_HASH, spans, score_model
    data=joblib.load(check_hash(base/MODEL_AUDIO,MODEL_AUDIO_HASH))
    rate,a=wavfile.read(archivo)
    if rate!=16000 or a.ndim!=1 or not 512<=len(a)<=120*rate or abs(data["umbral"]-.6)>1e-9:
        raise ValueError("WAV PCM mono 16 kHz, <=120 s y candidato exacto")
    out=[]
    with TemporaryDirectory(dir=DATOS) as d:
        temp=Path(d)/"ventana.wav"
        for s,e in spans(len(a),4*rate,rate):
            wavfile.write(temp,rate,a[s:e])
            x,_=extraer(temp)
            score=score_model(data["modelo"],x)
            if not math.isfinite(score):
                raise ValueError("Score inválido")
            out.append({"inicio_s":s/rate,"fin_s":e/rate,"score":score,"indicio_experimental":score>=.6})
    return {"estado":"experimental_revision_humana","umbral":.6,"ventanas":out}


def agresion(peso,video,device,n,fps):
    import torch
    from torch import nn
    from torchvision.models.video import r3d_18,R3D_18_Weights
    from entrenar_peleas_r3d import leer_clip
    if n/fps > 20:
        raise ValueError("R3D-18 requiere clip de máximo 20 s para este ensayo")
    obj=torch.load(check_hash(peso,R3D_V1_HASH),map_location="cpu",weights_only=True)
    w=R3D_18_Weights.KINETICS400_V1
    net=r3d_18(weights=w).to(device).eval()
    net.fc=nn.Identity()
    head=nn.Linear(512,1);head.load_state_dict(obj["head"]);head.eval()
    with torch.inference_mode():
        feat=net(w.transforms()(leer_clip(video)).unsqueeze(0).to(device))[0].cpu()
        score=float(torch.sigmoid(head((feat-obj["mean"])/obj["scale"])).item())
    t=float(obj["threshold"])
    if not (math.isfinite(score) and 0<=t<=1):
        raise ValueError("Score o umbral inválido")
    return {"estado":"experimental_revision_humana","umbral":t,"score_clip":score,
            "indicio_experimental":score>=t,"advertencia":"R3D-18 V1; no generaliza a todas las cámaras."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-pesos",type=Path,required=True,help="Carpeta fase7 privada de Drive copiada")
    p.add_argument("--video",type=Path)
    p.add_argument("--audio",type=Path,help="WAV autorizado PCM mono 16 kHz")
    p.add_argument("--peso-agresion",type=Path)
    p.add_argument("--etapas",nargs="+",choices=["caidas","armas","audio","agresion"],required=True)
    p.add_argument("--device",choices=["cpu","auto"],default="cpu")
    p.add_argument("--salida",type=Path,required=True,help="Nuevo JSON local, sin envío")
    a=p.parse_args()
    try:
        if a.salida.exists():raise ValueError("Salida existente")
        if any(s in a.etapas for s in ("caidas","armas","agresion")) and (not a.video or not a.video.is_file()):
            raise ValueError("Se requiere un clip local")
        if "audio" in a.etapas and (not a.audio or not a.audio.is_file()):
            raise ValueError("Se requiere WAV autorizado; no se supone audio en la cámara")
        if "agresion" in a.etapas and not a.peso_agresion:
            raise ValueError("Se requiere el peso V1 verificado")
        DATOS.mkdir(parents=True,exist_ok=True)
        cache=DATOS/"modelos";cache.mkdir(exist_ok=True)
        os.environ["YOLO_CONFIG_DIR"]=str(DATOS/"ultralytics")
        os.environ.setdefault("TORCH_HOME",str(DATOS/"torch"))
        os.environ.setdefault("OPENCV_LOG_LEVEL","SILENT")
        sys.path.insert(0,str(ROOT/"fase7"/"backend"))
        a.base_pesos=a.base_pesos.resolve()
        a.salida=a.salida.resolve()
        if a.video:a.video=a.video.resolve()
        if a.audio:a.audio=a.audio.resolve()
        if a.peso_agresion:a.peso_agresion=a.peso_agresion.resolve()
        os.chdir(cache)
        import torch
        device="cuda" if a.device=="auto" and torch.cuda.is_available() else "cpu"
        n,fps=metadatos(a.video) if a.video else (None,None)
        report={"estado":"experimental_revision_humana","dispatch_automatico":False,
                "enviado_api":False,"dispositivo":device,"fecha":datetime.now(timezone.utc).isoformat(),
                "video":{"cuadros":n,"fps":fps,"duracion_s":n/fps} if n else None,"etapas":{}}
        for etapa in dict.fromkeys(a.etapas):
            try:
                if etapa=="caidas":res=caidas(a.base_pesos,a.video,device,n,fps)
                elif etapa=="armas":res=armas(a.base_pesos,a.video,device,n,fps)
                elif etapa=="audio":res=audio(a.base_pesos,a.audio)
                else:res=agresion(a.peso_agresion,a.video,device,n,fps)
                report["etapas"][etapa]=res
                print(etapa, res["estado"],flush=True)
            except Exception as exc:
                report["etapas"][etapa]={"estado":"error","clase_error":type(exc).__name__}
                print(etapa,"ERROR",type(exc).__name__,flush=True)
        a.salida.parent.mkdir(parents=True,exist_ok=True)
        with a.salida.open("x",encoding="utf8") as f:json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        print("Informe experimental local:",a.salida)
        return int(any(r["estado"]=="error" for r in report["etapas"].values()))
    except (ValueError,OSError,ImportError,RuntimeError) as e:
        print("ERROR:",type(e).__name__,"| Revise archivos, hashes y dependencias.",file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
