"""Visualización en vivo de candidatos Fase 7. No crea eventos ni alertas en la API."""
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from queue import Queue, Full, Empty
import argparse
import os
import sys
import threading
import time
import math
import json

ROOT=Path(__file__).resolve().parents[1]
DATOS=ROOT/"fase8"/"datos"
sys.path.insert(0,str(ROOT))
from fase8.evaluar_clip_experimental import check_hash,R3D_V1_HASH
from fase8.monitor_camaras import resolver_fuente
from fase8.visor import Visor
from fase8.zona_por_id import CrucePorID, zona_desde_texto
from fase8.sesion_camara import Sesion, instante_recepcion, MAX_FOTO
from uuid import UUID
R3D_REL="resultados/20261202_060546_156405/candidato_r3d_head.pt"


def ventana_uniforme(samples,count,span=6.0):
    """Muestreo de cuadros únicos en una ventana de aprox. seis segundos."""
    if len(samples)<count or samples[-1][1]-samples[0][1]<span-.55:
        return None
    t0,t1=samples[0][1],samples[-1][1]
    if any(samples[i][1]-samples[i-1][1]>1.5 for i in range(1,len(samples))):
        return None
    # Seleccionar índices uniformes de los cuadros disponibles, sin duplicarlos.
    idx=[round(i*(len(samples)-1)/(count-1)) for i in range(count)]
    if len(set(idx))!=count:
        return None
    return [samples[i][2] for i in idx]


def formato_resultado(nombre,item,now,ended):
    age=max(0,now-ended)
    if age>15:return f"{nombre}: SIN RESULTADO RECIENTE"
    if item.get("error"):return f"{nombre}: ERROR MODELO"
    if item.get("score") is None:return f"{nombre}: COBERTURA INSUFICIENTE"
    return f"{nombre}: {'INDICIO EXP' if item['indicio'] else 'SIN INDICIO EXP'} {item['score']:.2f} / {item['umbral']:.2f} | hace {age:.0f}s"


class Candidatos:
    def __init__(self,base,etapas,device):
        import cv2,numpy as np,torch,joblib
        from torch import nn
        from ultralytics import YOLO
        from torchvision.models.video import r3d_18,R3D_18_Weights
        from validar_cierre_fase7 import (MODEL_FALL,MODEL_FALL_HASH,MODEL_POSE_HASH,
                                         fall_features,score_model)
        self.cv,self.np,self.torch=cv2,np,torch
        self.etapas=etapas;self.device=device
        self.fall_features=fall_features;self.score_model=score_model
        self.etapas=set(etapas)
        self.errores={}
        for etapa in tuple(self.etapas):
            try:
                if etapa=="caidas":
                    self.fall=joblib.load(check_hash(base/MODEL_FALL,MODEL_FALL_HASH))
                    if self.fall["umbral"]!=.9 or self.fall["extractor"]!="cauca-box-pose-v2-32":
                        raise ValueError("Candidato distinto")
                    self.pose=YOLO("yolo26n-pose.pt")
                    check_hash(Path(self.pose.ckpt_path),MODEL_POSE_HASH)
                elif etapa=="agresion":
                    self.aggr=torch.load(check_hash(base/R3D_REL,R3D_V1_HASH),map_location="cpu",weights_only=True)
                    w=R3D_18_Weights.KINETICS400_V1
                    self.r3d=r3d_18(weights=w).to(device).eval()
                    self.r3d.fc=nn.Identity();self.transform=w.transforms()
                    self.head=nn.Linear(512,1)
                    self.head.load_state_dict(self.aggr["head"]);self.head.eval()
                else:
                    from validar_cierre_fase7 import MODEL_WEAPON,MODEL_WEAPON_HASH
                    self.weapon=YOLO(str(check_hash(base/MODEL_WEAPON,MODEL_WEAPON_HASH)))
                print("PESO CARGADO:",etapa,flush=True)
            except Exception as exc:
                self.errores[etapa]=type(exc).__name__
                print("PESO NO DISPONIBLE:",etapa,type(exc).__name__,flush=True)
        self.etapas-=set(self.errores)

    def evaluar(self,frames):
        cv,np,torch=self.cv,self.np,self.torch
        result={k:{"score":None,"error":v,"indicio":None} for k,v in self.errores.items()}
        if "caidas" in self.etapas and len(frames)<32:
            result["caidas"]={"score":None,"umbral":.9,"cobertura":0,"indicio":None}
        if "caidas" in self.etapas and len(frames)>=32:
            raw={}
            for offset in range(0,32,4):
                batch=frames[offset:offset+4]
                rs=self.pose.predict(batch,imgsz=640,device=self.device,conf=.15,verbose=False)
                if len(rs)!=len(batch):raise RuntimeError("Pose incompleta")
                for k,(r,f) in enumerate(zip(rs,batch)):
                    if r.boxes is not None and len(r.boxes):
                        boxes=r.boxes.xyxy.cpu().numpy();conf=r.boxes.conf.cpu().numpy()
                    else:
                        boxes=np.empty((0,4));conf=np.empty(0)
                    kp=r.keypoints.data.cpu().numpy() if getattr(r,"keypoints",None) is not None else None
                    raw[offset+k]=(boxes,conf,kp,f.shape)
            feat,cov=self.fall_features(raw,list(range(32)))
            score=self.score_model(self.fall["modelo"],feat)
            result["caidas"]={"score":score,"umbral":.9,"cobertura":cov,
                               "indicio":None if score is None else score>=.9}
        if "agresion" in self.etapas:
            idx=[round(i*(len(frames)-1)/15) for i in range(16)]
            video=torch.stack([torch.from_numpy(cv.resize(cv.cvtColor(frames[i],cv.COLOR_BGR2RGB),(171,128))).permute(2,0,1) for i in idx])
            with torch.inference_mode():
                feat=self.r3d(self.transform(video).unsqueeze(0).to(self.device))[0].cpu()
                score=float(torch.sigmoid(self.head((feat-self.aggr["mean"])/self.aggr["scale"])).item())
            threshold=float(self.aggr["threshold"])
            result["agresion"]={"score":score,"umbral":threshold,"indicio":score>=threshold}
        if "armas" in self.etapas:
            scores=[]
            for offset in range(0,len(frames),4):
                for r in self.weapon.predict(frames[offset:offset+4],imgsz=640,device=self.device,conf=.001,verbose=False):
                    scores.append(float(r.boxes.conf.max().item()) if r.boxes is not None and len(r.boxes) else 0.)
            score=max(scores)
            result["armas"]={"score":score,"umbral":.05,"indicio":score>=.05,
                             "advertencia":"NO INTEGRAR: falsas alarmas conocidas"}
        for item in result.values():
            if item["score"] is not None and not math.isfinite(item["score"]):raise ValueError("Score no finito")
        return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--source",help="Índice webcam, USB u OBS")
    g.add_argument("--source-env",help="URL cámara autorizada en variable")
    g.add_argument("--archivo",type=Path,help="Clip local autorizado; evaluación experimental")
    p.add_argument("--base-pesos",type=Path,default=DATOS/"pesos")
    p.add_argument("--etapas",nargs="+",choices=["caidas","agresion","armas"],default=["caidas","agresion","armas"])
    p.add_argument("--device",choices=["cpu","auto"],default="auto")
    p.add_argument("--sin-objetos",action="store_true",help="Aligerar CPU: candidatos temporales solamente")
    p.add_argument("--imgsz",type=int,choices=[320,416,640],default=416)
    p.add_argument("--fps-objetos",type=float,default=2.)
    p.add_argument("--zona",help="Rectángulo normalizado para cruces observados")
    p.add_argument("--camara",type=UUID,help="UUID autorizado Fase 6; requiere zona y cámara en vivo")
    p.add_argument("--guardar-foto",action="store_true",help="Guardar foto solo si hay cruce local autorizado")
    p.add_argument("--duracion",type=int,default=180)
    p.add_argument("--guardar-resultados",action="store_true",help="Guardar scores locales, no fotos/video")
    p.add_argument("--microfono",type=int,help="Entrada de audio 16 kHz autorizada; independiente de cámara")
    a=p.parse_args()
    if not 10<=a.duracion<=1800 or not .5<=a.fps_objetos<=10:p.error("Duración o FPS fuera de rango")
    if a.camara and (not a.zona or a.archivo or a.sin_objetos):p.error("Registro requiere zona y cámara en vivo con objetos")
    if a.guardar_foto and not a.camara:p.error("Para guardar foto requiere cámara registrada")
    try:zona=zona_desde_texto(a.zona) if a.zona else None
    except ValueError:p.error("Zona inválida")
    base=a.base_pesos.resolve()
    if a.archivo:
        if not a.archivo.is_file():p.error("Archivo local inexistente")
        origen=str(a.archivo.resolve())
    else:
        try:origen=resolver_fuente(a.source,a.source_env)
        except ValueError:p.error("Fuente no autorizada o inválida")
    DATOS.mkdir(parents=True,exist_ok=True);cache=DATOS/"modelos";cache.mkdir(exist_ok=True)
    (DATOS/"ultralytics").mkdir(exist_ok=True)
    os.environ["YOLO_CONFIG_DIR"]=str(DATOS/"ultralytics")
    os.environ.setdefault("TORCH_HOME",str(DATOS/"torch"))
    os.environ.setdefault("OPENCV_LOG_LEVEL","SILENT")
    os.chdir(cache)
    sys.path.insert(0,str(ROOT/"fase7"/"backend"))
    sys.path.insert(0,str(ROOT/"entregas"/"arturo"/"fase2"/"backend"))
    try:
        import cv2,numpy as np,torch
        from video_fase2 import FuenteReciente
    except ImportError as exc:
        print("Faltan dependencias de visión experimental:",type(exc).__name__);return 1
    device="cuda" if a.device=="auto" and torch.cuda.is_available() else "cpu"
    torch.set_num_threads(2)
    class FuenteSCV(FuenteReciente):
        def _abrir(self):
            if not self.origen.isdecimal():return super()._abrir()
            cap=cv2.VideoCapture(int(self.origen),cv2.CAP_DSHOW if sys.platform=="win32" else cv2.CAP_ANY)
            if not cap.isOpened() and sys.platform=="win32":
                cap.release();cap=cv2.VideoCapture(int(self.origen),cv2.CAP_MSMF)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,640);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
            return cap
    source=FuenteSCV(origen);visor=Visor(cv2,"SCV - candidatos experimentales")
    tasks=Queue(maxsize=1);lock=threading.Lock();stop=threading.Event()
    status={"estado":"cargando pesos","resultados":{},"final":0.0,"epoch":-1,"n":0}
    epoch=0;results_path=None
    if a.guardar_resultados:
        results_path=DATOS/("scores_exp_"+datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")+".jsonl")
        results_path.touch(exist_ok=False)
        print("Scores locales:",results_path,flush=True)
    def worker():
        try:
            models=Candidatos(base,set(a.etapas),device)
            with lock:status["estado"]="esperando ventana de 6 segundos"
            print("PESOS VERIFICADOS Y CARGADOS",flush=True)
            while not stop.is_set():
                try:task=tasks.get(timeout=.2)
                except Empty:continue
                seq_epoch,ended,frames=task
                with lock:status["estado"]="analizando ventana"
                try:
                    data=models.evaluar(frames)
                    with lock:
                        status.update(estado="resultado experimental",resultados=data,final=ended,epoch=seq_epoch,n=status["n"]+1)
                    if results_path:
                        with results_path.open("a",encoding="utf8") as f:
                            f.write(json.dumps({"estado":"experimental_revision_humana","origen":"archivo" if a.archivo else "camara",
                                "resultados":data,"fecha_procesado":datetime.now(timezone.utc).isoformat(),"enviado_api":False},allow_nan=False)+"\n")
                    print("RESULTADOS EXP (no alerta):",json.dumps(data,ensure_ascii=False),flush=True)
                except Exception as exc:
                    with lock:status.update(estado="ERROR INFERENCIA "+type(exc).__name__,resultados={},final=0.)
                    print("ERROR INFERENCIA",type(exc).__name__,flush=True)
        except Exception as exc:
            with lock:status.update(estado="ERROR PESOS/DEPENDENCIAS "+type(exc).__name__,resultados={},final=0.)
            print("ERROR CARGA",type(exc).__name__,"| comprobar ZIP y dependencias.",flush=True)
    obj_tasks=Queue(maxsize=1)
    obj_status={"estado":"desactivado" if a.sin_objetos else "cargando YOLO26", "imagen":None,
                "epoch":-1,"final":0.,"total":0,"ids":0,"cruces":0,"cruce_final":0.}
    session=Sesion(DATOS/"sesiones",a.camara) if a.camara else None
    if session: print("Cruces pendientes en:",session.archivo,flush=True)
    audio_status={"estado":"sin audio habilitado","score":None,"final":0.}
    def audio_worker():
        try:
            import sounddevice as sd, joblib
            from scipy.io import wavfile
            from tempfile import TemporaryDirectory
            from entrenar_audio_sesa import extraer
            from validar_cierre_fase7 import MODEL_AUDIO,MODEL_AUDIO_HASH,score_model
            data=joblib.load(check_hash(base/MODEL_AUDIO,MODEL_AUDIO_HASH))
            if abs(data["umbral"]-.6)>1e-9:raise ValueError("Umbral de audio")
            q=Queue(maxsize=6);blocks=deque(maxlen=4)
            def cb(indata,frames,ti,st):
                if st:
                    try:q.put_nowait(None)
                    except Full:pass
                    return
                try:q.put_nowait(bytes(indata))
                except Full:
                    # Descartar ventana interrumpida, no tratarla como audio continuo.
                    try:
                        while True:q.get_nowait()
                    except Empty:pass
                    try:q.put_nowait(None)
                    except Full:pass
            with TemporaryDirectory(dir=DATOS) as td, sd.RawInputStream(device=a.microfono,samplerate=16000,
                    channels=1,dtype="int16",blocksize=16000,callback=cb):
                temp=Path(td)/"ventana.wav"
                with lock:audio_status["estado"]="mic autorizado activo"
                while not stop.is_set():
                    try:b=q.get(timeout=.2)
                    except Empty:continue
                    if b is None:
                        blocks.clear();continue
                    blocks.append(b)
                    if len(blocks)!=4:continue
                    samples=np.frombuffer(b"".join(blocks),dtype=np.int16)
                    if len(samples)!=64000:blocks.clear();continue
                    wavfile.write(temp,16000,samples)
                    feat,_=extraer(temp);score=score_model(data["modelo"],feat)
                    if not math.isfinite(score):raise ValueError("Audio score")
                    with lock:audio_status.update(estado="mic autorizado",score=score,final=time.monotonic())
        except Exception as exc:
            with lock:audio_status.update(estado="ERROR AUDIO "+type(exc).__name__,score=None)
            print("AUDIO NO DISPONIBLE",type(exc).__name__,flush=True)

    def object_worker():
        try:
            from ultralytics import YOLO
            from seguimiento_fase2 import SeguimientoObjetos,dibujar_seguimiento
            model=YOLO("yolo26n.pt")
            tracker=SeguimientoObjetos(fps=a.fps_objetos,retencion_s=3.)
            gate=CrucePorID(zona, gap_max=3.) if zona else None
            previous_epoch=-1
            with lock:obj_status["estado"]="deteccion activa"
            print("YOLO26 Y SEGUIMIENTO CARGADOS",flush=True)
            while not stop.is_set():
                try:ep,seq,received,fecha,frame=obj_tasks.get(timeout=.2)
                except Empty:continue
                try:
                    if ep!=previous_epoch:
                        tracker.reiniciar()
                        if gate:gate.reiniciar()
                        previous_epoch=ep
                    r=model.predict(frame,imgsz=a.imgsz,conf=.30,device=device,verbose=False)[0]
                    tracks=tracker.actualizar(r,received)
                    h,w=frame.shape[:2]
                    hits=gate.actualizar(tracks,received,w,h) if gate else []
                    annotated=r.plot();dibujar_seguimiento(annotated,tracks)
                    if zona:
                        x,y,x2,y2=zona
                        cv2.rectangle(annotated,(round(x*w),round(y*h)),(round(x2*w),round(y2*h)),(0,165,255),2)
                    # Nunca guardar si la fuente cambió durante la inferencia.
                    if hits and ep==epoch and not stop.is_set():
                        foto=None
                        if session and a.guardar_foto:
                            ok,buf=cv2.imencode(".jpg",frame,[cv2.IMWRITE_JPEG_QUALITY,80])
                            if ok and 0<len(buf)<=MAX_FOTO:foto=buf.tobytes()
                        for ident in hits:
                            if session:session.registrar(ident,seq,fecha,foto)
                        print("INDICIO: CRUCE DE ZONA | revision humana",flush=True)
                    with lock:
                        obj_status.update(estado="deteccion activa",imagen=annotated,epoch=ep,final=received,
                                          total=len(r.boxes),ids=len(tracks))
                        if hits and ep==epoch and not stop.is_set():
                            obj_status["cruces"]+=len(hits);obj_status["cruce_final"]=received
                except Exception as exc:
                    with lock:obj_status.update(estado="ERROR DETECCION "+type(exc).__name__,imagen=None,final=0.)
                    print("ERROR DETECCION",type(exc).__name__,flush=True)
                    tracker.reiniciar()
                    if gate:gate.reiniciar()
        except Exception as exc:
            with lock:obj_status.update(estado="ERROR YOLO/SEGUIMIENTO "+type(exc).__name__,imagen=None)
            print("ERROR OBJETOS",type(exc).__name__,flush=True)
    th=threading.Thread(target=worker,daemon=True);th.start()
    threads=[th]
    if not a.sin_objetos:
        othread=threading.Thread(target=object_worker,daemon=True);othread.start();threads.append(othread)
    if a.microfono is not None:
        athread=threading.Thread(target=audio_worker,daemon=True);athread.start();threads.append(athread)
    source.iniciar()

    print("F: pantalla completa | Q/Esc: salir | pruebas académicas; nunca despacha alertas",flush=True)
    samples=deque(maxlen=80);last_seq=-1;last_time=-1.;last_submission=0.;last_rec=0
    start=time.monotonic();frames_seen=0;ended_file=False;last_obj=0.;last_objseq=-1;last_file_frame=None;final_submitted=False
    try:
        while time.monotonic()-start<a.duracion:
            frame,seq,received,state=source.vista();now=time.monotonic()
            if a.archivo and state=="fin_archivo" and frame is not None:
                last_file_frame=frame.copy();ended_file=True
            if ended_file and frame is None and last_file_frame is not None:
                frame=last_file_frame;state="fin_archivo";seq=last_seq;received=last_time
            good=state in ("video","fin_archivo") and frame is not None
            if not good or source.reconexiones!=last_rec:
                if samples:
                    samples.clear();epoch+=1
                last_rec=source.reconexiones
            if good:
                if seq!=last_seq and received-last_time>=.085:
                    if samples and received-samples[-1][1]>1.5:
                        samples.clear();epoch+=1
                    # Mantener memoria acotada; la inferencia de pose usa 640.
                    h,w=frame.shape[:2];scale=min(1,640/max(h,w))
                    small=cv2.resize(frame,(max(1,round(w*scale)),max(1,round(h*scale)))) if scale<1 else frame
                    samples.append((seq,received,small));last_seq=seq;last_time=received;frames_seen+=1
                    while samples and received-samples[0][1]>6.5:samples.popleft()
                    if now-last_submission>=6 and not ended_file:
                        window=ventana_uniforme(list(samples),32) or ventana_uniforme(list(samples),16)
                        if window:
                            try:tasks.put_nowait((epoch,received,window));last_submission=now
                            except Full:pass
                if not a.sin_objetos and seq!=last_objseq and now-last_obj>=1/a.fps_objetos:
                    try:
                        fecha=instante_recepcion(received,time.monotonic(),datetime.now(timezone.utc))
                        obj_tasks.put_nowait((epoch,seq,received,fecha,frame))
                        last_obj=now;last_objseq=seq
                    except (ValueError,Full):pass
                view=frame.copy()
            else:
                view=np.zeros((480,640,3),np.uint8)
            if ended_file and not final_submitted and len(samples)>=16:
                span=samples[-1][1]-samples[0][1]
                if span>=1:
                    window=ventana_uniforme(list(samples),32,min(6.,span)) or ventana_uniforme(list(samples),16,min(6.,span))
                    if window:
                        try:tasks.put_nowait((epoch,now,window));final_submitted=True
                        except Full:pass
            with lock:current=dict(status);objects=dict(obj_status);mic=dict(audio_status)
            if good and objects["epoch"]==epoch and objects["imagen"] is not None and now-objects["final"]<=2.5:
                view=objects["imagen"].copy()
                cv2.putText(view,f"Objetos: {objects['total']}  IDs: {objects['ids']}",(12,30),
                            cv2.FONT_HERSHEY_SIMPLEX,.7,(30,255,80),2)
            # Un panel de estado integra cámara, seguimiento y candidatos temporales.
            canvas=np.zeros((720,1280,3),np.uint8);canvas[:]=[31,25,20]
            cv2.putText(canvas,"SEGURIDAD CON VISION | FASE 8 - PRUEBA", (24,35),cv2.FONT_HERSHEY_SIMPLEX,.82,(245,245,245),2)
            cv2.putText(canvas,"F pantalla completa | Q/Esc salir | Indicadores sujetos a revision", (24,62),cv2.FONT_HERSHEY_SIMPLEX,.48,(180,190,195),1)
            from fase8.visor import dimensiones
            h,w=view.shape[:2];vw,vh,dx,dy=dimensiones(w,h,846,614)
            cv2.rectangle(canvas,(18,82),(882,712),(55,49,42),-1)
            canvas[90+dy:90+dy+vh,27+dx:27+dx+vw]=cv2.resize(view,(vw,vh))
            if not good:
                cv2.putText(canvas,"SIN VIDEO RECIENTE",(45,135),cv2.FONT_HERSHEY_SIMPLEX,.85,(0,180,255),2)
            valid_result=good and current["epoch"]==epoch and current["resultados"] and (ended_file or now-current["final"]<=15)
            def card(y,title,line,detail,color):
                cv2.rectangle(canvas,(900,y),(1263,y+79),(47,39,31),-1)
                cv2.rectangle(canvas,(900,y),(906,y+79),color,-1)
                cv2.putText(canvas,title,(916,y+20),cv2.FONT_HERSHEY_SIMPLEX,.52,(226,226,226),1)
                cv2.putText(canvas,line[:39],(916,y+47),cv2.FONT_HERSHEY_SIMPLEX,.56,color,1)
                cv2.putText(canvas,detail[:51],(916,y+67),cv2.FONT_HERSHEY_SIMPLEX,.37,(181,185,188),1)
            okcolor=(80,210,140);warn=(0,185,255);neutral=(162,169,177);red=(70,85,245)
            card(82,"CAMARA / OBJETOS",("VIDEO | "+str(objects["total"])+" objetos / "+str(objects["ids"])+" IDs") if good and objects["epoch"]==epoch and objects["imagen"] is not None and now-objects["final"]<=2.5 else ("VIDEO | "+objects["estado"] if good else "SIN VIDEO"),
                 "YOLO26 y ByteTrack; imagen reciente",okcolor if good else warn)
            types=["agresion","caidas","armas"]
            for k,i in zip(types,range(3)):
                name={"agresion":"PELEA / AGRESION (EXP)","caidas":"POSIBLE CAIDA (EXP)","armas":"OBJETO TIPO ARMA (EXP)"}[k]
                item=current["resultados"].get(k) if valid_result else None
                if k not in a.etapas:line,detail,color="NO ACTIVADO","Candidato disponible por separado",neutral
                elif item and item.get("error"):line,detail,color="ERROR DEL MODELO",item["error"],warn
                elif item and item.get("score") is not None:
                    line="INDICIO - REVISAR" if item["indicio"] else "SIN INDICIO EN VENTANA"
                    detail=f"Score {item['score']:.2f} | umbral {item['umbral']:.2f} | hace {max(0,now-current['final']):.0f}s"
                    color=red if item["indicio"] else neutral
                elif item:line,detail,color="COBERTURA INSUFICIENTE","No equivale a ausencia de riesgo",warn
                else:line,detail,color="SIN RESULTADO ACTUAL",current["estado"],warn
                if k=="armas":detail += " | NO OPERATIVO"
                card(168+i*86,name,line,detail,color)
            reciente=good and objects["epoch"]==epoch and now-objects["cruce_final"]<6 and objects["cruces"]>0
            card(426,"ZONA / INTRUSION", "CRUCE - REVISAR" if reciente else ("ZONA CONFIGURADA" if zona else "SIN ZONA CONFIGURADA"),
                 f"Cruces observados: {objects['cruces']} | no confirma robo",red if reciente else neutral)
            if a.microfono is not None and mic["score"] is not None and now-mic["final"]<=5:
                sound=mic["score"]>=.6
                card(512,"SONIDO COMPATIBLE (EXP)","INDICIO - REVISAR" if sound else "SIN INDICIO EN VENTANA",
                    f"Mic independiente | score {mic['score']:.2f} / .60",red if sound else neutral)
            else:card(512,"AUDIO / DISPAROS","SIN AUDIO RECIENTE" if a.microfono is not None else "SIN AUDIO HABILITADO",
                      mic["estado"] if a.microfono is not None else "Mic autorizado o analisis WAV separado",neutral)
            cv2.putText(canvas,"ESTADO EXPERIMENTAL", (912,628),cv2.FONT_HERSHEY_SIMPLEX,.55,warn,1)
            cv2.putText(canvas,"No envia alertas de IA ni emergencias.", (912,650),cv2.FONT_HERSHEY_SIMPLEX,.40,(230,230,230),1)
            cv2.putText(canvas,"Revisar evidencia y contexto humano.", (912,670),cv2.FONT_HERSHEY_SIMPLEX,.40,(230,230,230),1)
            visor.mostrar(canvas)
            if not visor.tecla():break
            if state=="error":break
            # Al terminar el archivo, esperar un resultado que ya esté en cálculo.
            time.sleep(.04)
    except KeyboardInterrupt:pass
    finally:
        stop.set();source.cerrar();cv2.destroyAllWindows()
        for thread in threads:thread.join(timeout=8)
    with lock:total=status["n"]
    print("FIN:",frames_seen,"cuadros muestreados,",total,"ventanas analizadas. Ningún envío.",flush=True)
    return 0 if total else 1


if __name__=="__main__":
    raise SystemExit(main())
