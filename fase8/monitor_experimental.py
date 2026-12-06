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
from fase8.tablero import Tablero, ControlVista
from fase8.alertas_ui import CentroAlertas
from fase8.rendimiento import perfil, ofrecer_reciente, etapa_siguiente, ventana_reciente
from fase8.zona_por_id import CrucePorID, zona_desde_texto
from fase8.sesion_camara import Sesion, instante_recepcion, MAX_FOTO
from uuid import UUID
from fase8.riesgo_armado import PersistenciaArma, evaluar_riesgo
from fase8.audio_vivo import VentanaAudio, bloques_red, enviar_bloque, clasificar_remoto
from fase8.episodios import SeguimientoEpisodio, fechas_episodio
from fase8.contexto_escena import ContextoEscena, AccesoObservador, VEHICULOS
from fase8.facial import configuracion_valida, estado_facial, recortar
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
    def __init__(self,base,etapas,device,contexto_peso=None,contexto_hash=None):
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
        self.contexto=None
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
        if contexto_peso and "agresion" in self.etapas:
            try:
                from entrenar_contexto import SCHEMA,CLASES,UMBRAL
                c=torch.load(check_hash(contexto_peso,contexto_hash),map_location="cpu",weights_only=True)
                if c["schema"]!=SCHEMA or tuple(c["clases"])!=CLASES or c["threshold"]!=UMBRAL:raise ValueError("Contexto incompatible")
                if any(tuple(c[k].shape)!=(512,) or not torch.isfinite(c[k]).all() for k in ("mean","scale")) or (c["scale"]<=0).any():raise ValueError("Rasgos incompatibles")
                head=nn.Linear(512,len(CLASES));head.load_state_dict(c["head"]);head.eval()
                self.contexto=(c,head)
                print("CANDIDATO CONTEXTO CARGADO (experimental)",flush=True)
            except Exception as exc:print("CONTEXTO NO DISPONIBLE",type(exc).__name__,flush=True)

    def evaluar(self,frames,etapas=None):
        cv,np,torch=self.cv,self.np,self.torch
        seleccion=set(etapas) if etapas is not None else self.etapas|set(self.errores)
        activas=self.etapas & seleccion
        result={k:{"score":None,"error":v,"indicio":None} for k,v in self.errores.items() if k in seleccion}
        if "caidas" in activas and len(frames)<32:
            result["caidas"]={"score":None,"umbral":.9,"cobertura":0,"indicio":None}
        if "caidas" in activas and len(frames)>=32:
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
        if "agresion" in activas:
            idx=[round(i*(len(frames)-1)/15) for i in range(16)]
            video=torch.stack([torch.from_numpy(cv.resize(cv.cvtColor(frames[i],cv.COLOR_BGR2RGB),(171,128))).permute(2,0,1) for i in idx])
            with torch.inference_mode():
                feat=self.r3d(self.transform(video).unsqueeze(0).to(self.device))[0].cpu()
                score=float(torch.sigmoid(self.head((feat-self.aggr["mean"])/self.aggr["scale"])).item())
            threshold=float(self.aggr["threshold"])
            result["agresion"]={"score":score,"umbral":threshold,"indicio":score>=threshold}
            if getattr(self,"contexto",None):
                c,head=self.contexto
                with torch.inference_mode():prob=head((feat-c["mean"])/c["scale"]).softmax(0)
                v,i=prob.max(0);v=float(v.item())
                result["contexto"]={"score":v,"umbral":c["threshold"],"clase":c["clases"][int(i.item())],
                                      "indicio":v>=c["threshold"]}
        if "armas" in activas:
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
    p.add_argument("--contexto-peso",type=Path,help="Candidato contextual entrenado y verificado (opcional)")
    p.add_argument("--contexto-sha256",help="SHA-256 exacto del candidato contextual")
    p.add_argument("--etapas",nargs="+",choices=["caidas","agresion","armas"],default=["caidas","agresion","armas"])
    p.add_argument("--device",choices=["cpu","auto"],default="auto")
    m=p.add_mutually_exclusive_group()
    m.add_argument("--sin-objetos",action="store_true",help="Candidatos temporales solamente")
    m.add_argument("--solo-objetos",action="store_true",help="Video fluido y YOLO26/IDs, sin candidatos temporales")
    p.add_argument("--perfil",choices=["auto","ligero","equilibrado","potente","rapido"],default="auto")
    p.add_argument("--imgsz",type=int,choices=[320,416,640],help="Resolución del detector general; no modifica los candidatos")
    p.add_argument("--fps-objetos",type=float)
    p.add_argument("--fps-visor",type=float)
    p.add_argument("--intervalo-modelos",type=float)
    p.add_argument("--hilos",type=int)
    p.add_argument("--zona",help="Rectángulo normalizado para cruces observados")
    p.add_argument("--acceso",help="Rectángulo normalizado de puerta/acceso fijo; actividad localizada experimental")
    p.add_argument("--camara",type=UUID,help="UUID autorizado Fase 6; requiere zona y cámara en vivo")
    p.add_argument("--guardar-foto",action="store_true",help="Guardar foto solo si hay cruce local autorizado")
    p.add_argument("--duracion",type=int,default=180)
    p.add_argument("--guardar-resultados",action="store_true",help="Guardar scores locales, no fotos/video")
    ag=p.add_mutually_exclusive_group()
    ag.add_argument("--microfono",type=int,help="Entrada de audio 16 kHz autorizada; independiente de cámara")
    ag.add_argument("--audio-camara",action="store_true",help="Pista de audio del flujo de red autorizado (FFmpeg)")
    p.add_argument("--audio-general",action="store_true",help="YAMNet opcional: clases ambientales, voces y ruidos")
    p.add_argument("--fps-armas",type=float,help="Límite de análisis de arma en vivo; 0.5 a 3 FPS")
    p.add_argument("--movil-host",help="IP privada de esta PC para habilitar visor móvil HTTPS; desactivado por defecto")
    p.add_argument("--movil-port",type=int,default=8766)
    p.add_argument("--facial",action="store_true",help="Detección facial anónima local en cámara privada")
    p.add_argument("--zona-facial",help="Zona privada normalizada; no usar cámaras públicas")
    p.add_argument("--consentimiento-facial",action="store_true",help="Confirma cámara privada con consentimiento de todas las personas")
    a=p.parse_args()
    try:
        zona_facial=zona_desde_texto(a.zona_facial) if a.zona_facial else None
        configuracion_valida(a.facial,zona_facial,a.consentimiento_facial,a.archivo)
    except ValueError as exc:p.error(str(exc))
    if a.facial and (a.movil_host or a.guardar_foto or a.camara or a.guardar_resultados):p.error("Sesión facial local aislada; desactiva visor móvil, evidencias y registro")
    if not 10<=a.duracion<=1800:p.error("Duración fuera de rango")
    if a.solo_objetos:a.etapas=[]
    a.etapas=list(dict.fromkeys(a.etapas))
    if a.contexto_peso:
        if not a.contexto_sha256 or len(a.contexto_sha256)!=64 or any(c not in "0123456789abcdef" for c in a.contexto_sha256.lower()) or "agresion" not in a.etapas:
            p.error("El contexto exige SHA256 y etapa agresion")
        a.contexto_peso=a.contexto_peso.resolve();a.contexto_sha256=a.contexto_sha256.lower()
    elif a.contexto_sha256:p.error("Falta --contexto-peso")
    if a.audio_camara and not a.source_env:p.error("--audio-camara requiere --source-env")
    if a.audio_general and not (a.audio_camara or a.microfono is not None):p.error("--audio-general requiere audio autorizado")
    if a.fps_armas is not None and not .5<=a.fps_armas<=3:p.error("FPS de armas fuera de rango")
    arma_vivo="armas" in a.etapas and not a.archivo
    temporales=[e for e in a.etapas if not (arma_vivo and e=="armas")]
    try:perfil("ligero","cpu",a.imgsz,a.fps_objetos,a.fps_visor,a.intervalo_modelos,a.hilos)
    except ValueError:p.error("Parámetros de rendimiento fuera de rango")
    if a.camara and (not a.zona or a.archivo or a.sin_objetos):p.error("Registro requiere zona y cámara en vivo con objetos")
    if a.guardar_foto and not a.camara:p.error("Para guardar foto requiere cámara registrada")
    if a.acceso and a.sin_objetos:p.error("--acceso requiere detección de objetos")
    if a.movil_host:
        try:
            from fase8.visor_movil import ip_local
            ip_local(a.movil_host)
            if a.archivo or not 1024<=a.movil_port<=65535:raise ValueError
        except ValueError:p.error("Visor móvil requiere fuente viva, IP privada explícita y puerto válido")
    try:
        zona=zona_desde_texto(a.zona) if a.zona else None
        acceso=zona_desde_texto(a.acceso) if a.acceso else None
    except ValueError:p.error("Zona o acceso inválidos")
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
    # Limitar pools nativos antes de importar NumPy/PyTorch.
    os.environ.setdefault("OMP_NUM_THREADS",str(a.hilos or 2))
    os.environ.setdefault("MKL_NUM_THREADS",str(a.hilos or 2))
    os.chdir(cache)
    sys.path.insert(0,str(ROOT/"fase7"/"backend"))
    sys.path.insert(0,str(ROOT/"entregas"/"arturo"/"fase2"/"backend"))
    try:
        import cv2,numpy as np,torch
        from video_fase2 import FuenteReciente
    except ImportError as exc:
        print("Faltan dependencias de visión experimental:",type(exc).__name__);return 1
    device="cuda" if a.device=="auto" and torch.cuda.is_available() else "cpu"
    cfg=perfil(a.perfil,device,a.imgsz,a.fps_objetos,a.fps_visor,a.intervalo_modelos,a.hilos)
    a.imgsz,a.fps_objetos=cfg.imgsz,cfg.fps_objetos
    fps_armas=a.fps_armas or {"ligero":1.,"equilibrado":2.,"potente":3.,"rapido":2. if device=="cuda" else 1.}[cfg.nombre]
    obj_max_edad=1.5 if cfg.nombre=="rapido" else 3.
    torch.set_num_threads(cfg.hilos)
    try:torch.set_num_interop_threads(1)
    except RuntimeError:pass
    cv2.setNumThreads(1)
    print(f"PERFIL {cfg.nombre} | {device.upper()} | visor {cfg.fps_visor:g} FPS objetivo | objetos {cfg.fps_objetos:g} FPS max | candidatos {'rotativos' if cfg.rotar_modelos else 'secuenciales'}",flush=True)
    class FuenteSCV(FuenteReciente):
        def vista(self):
            # La captura reemplaza self.frame, nunca lo modifica en sitio.
            # Solo los consumidores que modifican el cuadro hacen su propia copia.
            with self.lock:
                estado=self.estado
                if self.frame is not None and time.monotonic()-self.recibido>3:
                    estado="sin_video_reciente"
                imagen=self.frame if estado in ("video","fin_archivo") else None
                return imagen,self.secuencia,self.recibido,estado
        def _abrir(self):
            if not self.origen.isdecimal():return super()._abrir()
            cap=cv2.VideoCapture(int(self.origen),cv2.CAP_DSHOW if sys.platform=="win32" else cv2.CAP_ANY)
            if not cap.isOpened() and sys.platform=="win32":
                cap.release();cap=cv2.VideoCapture(int(self.origen),cv2.CAP_MSMF)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,640);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
            return cap
    source=FuenteSCV(origen);visor=Visor(cv2,"Seguridad con Vision - Centro de monitoreo",1280,720)
    control=ControlVista();tablero=Tablero(control);visor.configurar_click(control.click)
    movil=None
    if a.movil_host:
        try:
            from fase8.visor_movil import VisorMovil
            movil=VisorMovil(a.movil_host,a.movil_port,DATOS)
            print(f"VISOR MOVIL HTTPS: {movil.host}:{movil.port}",flush=True)
            print("CODIGO DE SESION (no compartir fuera del equipo):",movil.token,flush=True)
            print("HUELLA SHA256 (copiar desde esta PC):",movil.huella,flush=True)
        except Exception as exc:
            print("VISOR MOVIL NO DISPONIBLE:",type(exc).__name__,"| comprobar IP/puerto y requirements-movil.txt",flush=True)
            source.cerrar() if source.hilo.is_alive() else None
            cv2.destroyAllWindows();return 1
    tasks=Queue(maxsize=1);lock=threading.Lock();stop=threading.Event()
    status={"estado":"cargando pesos" if a.etapas else "candidatos desactivados","resultados":{},"n":0}
    epoch=0;results_path=None;log_lock=threading.Lock()
    estado_arma="cargando arma" if arma_vivo else "sin candidato de arma"
    if a.guardar_resultados:
        results_path=DATOS/("scores_exp_"+datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")+".jsonl")
        results_path.touch(exist_ok=False)
        print("Scores locales:",results_path,flush=True)
    def guardar_resultado(datos,**meta):
        if not results_path:return
        with log_lock,results_path.open("a",encoding="utf8") as f:
            f.write(json.dumps({"estado":"experimental_revision_humana","origen":"archivo" if a.archivo else "camara",
                              "resultados":datos,"perfil":cfg.nombre,"fecha_procesado":datetime.now(timezone.utc).isoformat(),
                              "enviado_api":False,**meta},ensure_ascii=False,allow_nan=False)+"\n")
    def worker():
        try:
            models=Candidatos(base,set(temporales),device,a.contexto_peso,a.contexto_sha256)
            with lock:status["estado"]="esperando ventana de 6 segundos"
            print("CARGA DE CANDIDATOS FINALIZADA",flush=True)
            indice=0
            while not stop.is_set():
                try:task=tasks.get(timeout=.2)
                except Empty:continue
                seq_epoch,began,ended,frames=task
                if not a.archivo and not ventana_reciente(epoch,seq_epoch,time.monotonic(),ended):continue
                etapas=tuple(temporales)
                if not a.archivo:
                    if cfg.rotar_modelos:
                        etapas,indice=etapa_siguiente(etapas,indice)
                    elif etapas:
                        etapas=etapas[indice:]+etapas[:indice]
                        indice=(indice+1)%len(etapas)
                for etapa in etapas:
                    if stop.is_set() or seq_epoch!=epoch:break
                    if not a.archivo and time.monotonic()-ended>15:break
                    with lock:status["estado"]="analizando "+etapa
                    inicio_ia=time.monotonic()
                    try:
                        data=models.evaluar(frames,(etapa,))
                        item=data.get(etapa,{"score":None,"error":"Sin resultado","indicio":None})
                        elapsed=time.monotonic()-inicio_ia
                        with lock:
                            status["resultados"][etapa]={"item":item,"inicio":began,"final":ended,"epoch":seq_epoch,"segundos":elapsed}
                            if "contexto" in data:
                                status["resultados"]["contexto"]={"item":data["contexto"],"inicio":began,"final":ended,"epoch":seq_epoch}
                            status.update(estado="resultado experimental",n=status["n"]+1)
                        guardar_resultado(data,segundos_inferencia=elapsed,edad_ventana_s=max(0,time.monotonic()-ended))
                        print("RESULTADO EXP (no alerta):",etapa,f"{elapsed:.2f}s",json.dumps(data,ensure_ascii=False),flush=True)
                    except Exception as exc:
                        with lock:
                            status["resultados"][etapa]={"item":{"score":None,"error":type(exc).__name__},"inicio":began,"final":ended,"epoch":seq_epoch,"segundos":0}
                            status["estado"]="ERROR INFERENCIA "+type(exc).__name__
                        print("ERROR INFERENCIA",etapa,type(exc).__name__,flush=True)
        except Exception as exc:
            with lock:
                status["estado"]="ERROR PESOS/DEPENDENCIAS "+type(exc).__name__
                for etapa in temporales:status["resultados"].pop(etapa,None)
            print("ERROR CARGA",type(exc).__name__,"| comprobar ZIP y dependencias.",flush=True)
    obj_tasks=Queue(maxsize=1)
    obj_status={"estado":"desactivado" if a.sin_objetos else "cargando YOLO26", "imagen":None,
                "epoch":-1,"seq":-1,"final":0.,"total":0,"ids":0,"cruces":0,"cruce_final":0.,"fps":0.,"contexto":None,"acceso":None}
    session=Sesion(DATOS/"sesiones",a.camara) if a.camara else None
    if session: print("Cruces pendientes en:",session.archivo,flush=True)
    arm_tasks=Queue(maxsize=1)
    def weapon_worker():
        nonlocal estado_arma
        persistencia=PersistenciaArma()
        try:
            from ultralytics import YOLO
            from validar_cierre_fase7 import MODEL_WEAPON,MODEL_WEAPON_HASH
            model=YOLO(str(check_hash(base/MODEL_WEAPON,MODEL_WEAPON_HASH)))
            with lock:estado_arma="arma activa"
            print("CANDIDATO DE ARMA EN VIVO | no operativo",flush=True)
            while not stop.is_set():
                try:ep,received,frame=arm_tasks.get(timeout=.2)
                except Empty:continue
                if not ventana_reciente(epoch,ep,time.monotonic(),received):continue
                try:
                    t=time.monotonic()
                    r=model.predict(frame.copy(),imgsz=640,device=device,conf=.001,verbose=False)[0]
                    score=float(r.boxes.conf.max().item()) if r.boxes is not None and len(r.boxes) else 0.
                    if not math.isfinite(score) or not 0<=score<=1:raise ValueError("Score invalido")
                    if not ventana_reciente(epoch,ep,time.monotonic(),received,5.):continue
                    positivo=score>=.05
                    persistente,ini=persistencia.observar(ep,received,positivo)
                    item={"score":score,"umbral":.05,"indicio":positivo,"persistente":persistente,
                          "advertencia":"NO OPERATIVO; falsas alarmas conocidas"}
                    with lock:
                        status["resultados"]["armas"]={"item":item,"inicio":ini,"final":received,"epoch":ep,"segundos":time.monotonic()-t}
                        status["n"]+=1
                        estado_arma="arma activa"
                    guardar_resultado({"armas":item},segundos_inferencia=time.monotonic()-t)
                except Exception as exc:
                    persistencia=PersistenciaArma()
                    with lock:
                        status["resultados"].pop("armas",None)
                        estado_arma="ERROR ARMA "+type(exc).__name__
        except Exception as exc:
            with lock:estado_arma="ERROR PESO ARMA "+type(exc).__name__
            print("ARMA NO DISPONIBLE",type(exc).__name__,flush=True)

    audio_mode="camara" if a.audio_camara else ("mic" if a.microfono is not None else "ninguno")
    audio_status={"estado":"sin audio habilitado","score":None,"inicio":0.,"final":0.,"epoch":-1,"modo":audio_mode}
    general_status={"estado":"YAMNet desactivado","resultados":[],"final":0.,"epoch":-1}
    audio_tasks=Queue(maxsize=1)
    def estado_audio(t):
        with lock:
            audio_status.update(estado=t,score=None,epoch=-1)
            general_status.update(resultados=[],epoch=-1)
    def estado_general(t):
        with lock:general_status.update(estado=t,resultados=[],epoch=-1)
    def publicar_general(ep,ini,fin,rows):
        if not ventana_reciente(epoch,ep,time.monotonic(),fin,5.):return
        with lock:general_status.update(estado="YAMNet activo",resultados=rows,final=fin,epoch=ep)
        guardar_resultado({"audio_general":rows},modelo="YAMNet",audio_origen=audio_mode)
    def general_worker():
        env=ROOT/"fase8"/".venv-audio"
        python=env/("Scripts/python.exe" if sys.platform=="win32" else "bin/python")
        modelo=DATOS/"modelos"/"yamnet.tflite"
        if not python.is_file() or not modelo.is_file():
            estado_general("Ejecutar preparar_audio_general.ps1");return
        clasificar_remoto(python,ROOT/"fase8"/"clasificar_audio.py",modelo,audio_tasks,stop,publicar_general,estado_general)
    def audio_worker():
        # El clasificador general sigue disponible si falla el peso SESA.
        from tempfile import TemporaryDirectory
        q=Queue(maxsize=6);ventana=VentanaAudio();modelo_sesa=None
        try:
            import joblib
            from scipy.io import wavfile
            from entrenar_audio_sesa import extraer
            from validar_cierre_fase7 import MODEL_AUDIO,MODEL_AUDIO_HASH,score_model
            modelo_sesa=joblib.load(check_hash(base/MODEL_AUDIO,MODEL_AUDIO_HASH))
            if abs(modelo_sesa["umbral"]-.6)>1e-9:raise ValueError("Umbral de audio")
        except Exception as exc:
            modelo_sesa=None
            estado_audio("SESA no disponible: "+type(exc).__name__)
            if not a.audio_general:return
        def procesar(b,temp):
            if b is None:
                ventana.agregar(None,time.monotonic())
                estado_audio("Audio discontinuo / esperando")
                return
            res=ventana.agregar(b,time.monotonic())
            if ventana.discontinuidad:estado_audio("Audio discontinuo / esperando")
            if res is None:return
            ep,ini,fin,pcm=res
            if a.audio_general:ofrecer_reciente(audio_tasks,res)
            if modelo_sesa is None:return
            try:
                samples=np.frombuffer(pcm,dtype="<i2")
                wavfile.write(temp,16000,samples)
                feat,_=extraer(temp);score=score_model(modelo_sesa["modelo"],feat)
                if score is None or not math.isfinite(score) or not 0<=score<=1:raise ValueError("Audio score")
                if not ventana_reciente(epoch,ep,time.monotonic(),fin,5.):return
                with lock:audio_status.update(estado="audio "+audio_mode+" activo",score=score,inicio=ini,final=fin,epoch=ep)
                guardar_resultado({"audio":{"score":score,"umbral":.6,"indicio":score>=.6}},audio_origen=audio_mode)
            except Exception as exc:
                estado_audio("ERROR SESA "+type(exc).__name__)
            finally:
                # El extractor original requiere WAV temporal; eliminar después de cada ventana.
                temp.unlink(missing_ok=True)
        try:
            with TemporaryDirectory(dir=DATOS) as td:
                temp=Path(td)/"ventana.wav"
                if a.audio_camara:
                    red=bloques_red(origen,stop,lambda:epoch,estado_audio)
                    try:
                        for b in red:
                            if stop.is_set():break
                            procesar(b,temp)
                    finally:red.close()
                else:
                    import sounddevice as sd
                    def cb(indata,frames,ti,st):
                        enviar_bloque(q,None if st else (epoch,time.monotonic(),bytes(indata)))
                    with sd.RawInputStream(device=a.microfono,samplerate=16000,channels=1,dtype="int16",blocksize=16000,callback=cb):
                        estado_audio("Mic autorizado activo")
                        while not stop.is_set():
                            try:b=q.get(timeout=.2)
                            except Empty:continue
                            procesar(b,temp)
        except Exception as exc:
            estado_audio("ERROR AUDIO "+type(exc).__name__)
            print("AUDIO NO DISPONIBLE",type(exc).__name__,flush=True)

    facial_tasks=Queue(maxsize=1);facial_status={}
    def facial_worker():
        try:
            from fase8.facial import Detector
            detector=Detector()
            while not stop.is_set():
                try:ep,recibido,frame=facial_tasks.get(timeout=.2)
                except Empty:continue
                if not ventana_reciente(epoch,ep,time.monotonic(),recibido,2.5):continue
                n=detector.contar(recortar(frame,zona_facial))
                if ventana_reciente(epoch,ep,time.monotonic(),recibido,2.5):
                    with lock:facial_status.update(epoch=ep,recibido=recibido,rostros=n,error=False)
        except Exception as exc:
            with lock:facial_status.update(error=True)
            print("DETECCION FACIAL NO DISPONIBLE:",type(exc).__name__,flush=True)

    def object_worker():
        try:
            from ultralytics import YOLO
            from seguimiento_fase2 import SeguimientoObjetos
            model=YOLO("yolo26n.pt")
            tracker=SeguimientoObjetos(fps=a.fps_objetos,retencion_s=3.)
            gate=CrucePorID(zona, gap_max=3.) if zona else None
            contexto=ContextoEscena();obs_acceso=AccesoObservador(acceso) if acceso else None
            previous_epoch=-1; detecciones=deque(maxlen=20)
            with lock:obj_status["estado"]="deteccion activa"
            print("YOLO26 Y SEGUIMIENTO CARGADOS",flush=True)
            while not stop.is_set():
                try:ep,seq,received,fecha,frame=obj_tasks.get(timeout=.2)
                except Empty:continue
                try:
                    if not a.archivo and not ventana_reciente(epoch,ep,time.monotonic(),received,obj_max_edad):continue
                    if ep!=previous_epoch:
                        tracker.reiniciar();detecciones.clear()
                        if gate:gate.reiniciar()
                        with lock:obj_status["cruce_final"]=0.
                        previous_epoch=ep
                    t_inferencia=time.monotonic()
                    r=model.predict(frame.copy(),imgsz=a.imgsz,conf=.30,device=device,verbose=False)[0]
                    ms_inferencia=(time.monotonic()-t_inferencia)*1000
                    if not a.archivo and not ventana_reciente(epoch,ep,time.monotonic(),received,obj_max_edad):
                        tracker.reiniciar()
                        if gate:gate.reiniciar()
                        continue
                    tracks=tracker.actualizar(r,received)
                    h,w=frame.shape[:2]
                    hits=gate.actualizar(tracks,received,w,h) if gate else []
                    # Render ligero con cajas reales en el mismo instante, no r.plot() a resolución completa.
                    cajas=r.boxes.cpu().numpy()
                    clases=[r.names[int(c)] for c in cajas.cls]
                    contexto_actual=contexto.observar(ep,received,tracks,clases,w,h,hits)
                    acceso_actual=None
                    if obs_acceso:
                        gris=cv2.cvtColor(cv2.resize(frame,(160,90),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
                        acceso_actual=obs_acceso.observar(ep,received,gris,tracks,w,h)
                    scale=min(1.,720/max(h,w))
                    aw,ah=max(1,round(w*scale)),max(1,round(h*scale))
                    annotated=cv2.resize(frame,(aw,ah),interpolation=cv2.INTER_AREA) if scale<1 else frame.copy()
                    ids={x["indice"]:x["id"] for x in tracks}
                    for i,(box,clase,conf) in enumerate(zip(cajas.xyxy,clases,cajas.conf)):
                        x1,y1,x2,y2=(round(float(v)*scale) for v in box)
                        color=(50,220,130) if clase=="person" else (240,170,80) if clase in VEHICULOS else (175,175,175)
                        cv2.rectangle(annotated,(x1,y1),(x2,y2),color,2)
                        label={"person":"Persona","car":"Auto","motorcycle":"Moto","bus":"Bus","truck":"Camion","bicycle":"Bici"}.get(clase,clase)
                        label+=f" {float(conf):.2f}"+(f" ID {ids[i]}" if i in ids else "")
                        cv2.putText(annotated,label,(max(0,x1),max(14,y1-5)),cv2.FONT_HERSHEY_SIMPLEX,.45,color,1)
                    for rect,color in ((zona,(0,165,255)),(acceso,(255,190,60))):
                        if rect:
                            x,y,x2,y2=rect
                            cv2.rectangle(annotated,(round(x*aw),round(y*ah)),(round(x2*aw),round(y2*ah)),color,2)
                    # Nunca guardar si la fuente cambió durante la inferencia.
                    if hits and ventana_reciente(epoch,ep,time.monotonic(),received,obj_max_edad) and not stop.is_set():
                        foto=None
                        if session and a.guardar_foto:
                            ok,buf=cv2.imencode(".jpg",frame,[cv2.IMWRITE_JPEG_QUALITY,80])
                            if ok and 0<len(buf)<=MAX_FOTO:foto=buf.tobytes()
                        for ident in hits:
                            if session:session.registrar(ident,seq,fecha,foto)
                        print("INDICIO: CRUCE DE ZONA | revision humana",flush=True)
                    detecciones.append(time.monotonic())
                    fps_ia=(len(detecciones)-1)/max(.001,detecciones[-1]-detecciones[0]) if len(detecciones)>1 else 0.
                    with lock:
                        obj_status.update(estado="deteccion activa",imagen=annotated,epoch=ep,seq=seq,final=received,
                                          total=len(r.boxes),ids=len(tracks),fps=fps_ia,contexto=contexto_actual,acceso=acceso_actual,inferencia_ms=ms_inferencia,latencia_s=time.monotonic()-received)
                        if hits and ventana_reciente(epoch,ep,time.monotonic(),received,obj_max_edad) and not stop.is_set():
                            obj_status["cruces"]+=len(hits);obj_status["cruce_final"]=received
                except Exception as exc:
                    with lock:obj_status.update(estado="ERROR DETECCION "+type(exc).__name__,imagen=None,final=0.)
                    print("ERROR DETECCION",type(exc).__name__,flush=True)
                    tracker.reiniciar()
                    if gate:gate.reiniciar()
        except Exception as exc:
            with lock:obj_status.update(estado="ERROR YOLO/SEGUIMIENTO "+type(exc).__name__,imagen=None)
            print("ERROR OBJETOS",type(exc).__name__,flush=True)
    threads=[]
    if a.facial:
        fthread=threading.Thread(target=facial_worker,daemon=True);fthread.start();threads.append(fthread)
    if temporales:
        th=threading.Thread(target=worker,daemon=True);th.start();threads.append(th)
    if not a.sin_objetos:
        othread=threading.Thread(target=object_worker,daemon=True);othread.start();threads.append(othread)
    if arma_vivo:
        wthread=threading.Thread(target=weapon_worker,daemon=True);wthread.start();threads.append(wthread)
    if a.audio_general:
        gthread=threading.Thread(target=general_worker,daemon=True);gthread.start();threads.append(gthread)
    if audio_mode!="ninguno":
        athread=threading.Thread(target=audio_worker,daemon=True);athread.start();threads.append(athread)
    source.iniciar()

    print("A: análisis | V: directo | B: comparar | H: historial | F: pantalla completa | Q: salir",flush=True)
    samples=deque(maxlen=80);last_seq=-1;last_time=-1.;last_submission=0.;last_rec=0
    start=time.monotonic();frames_seen=0;ended_file=False;last_obj=0.;last_objseq=-1;last_file_frame=None;final_submitted=False
    last_weapon=0.;last_weapon_seq=-1;ultimo_riesgo={};riesgo_epoch=-1
    reloj_mono=time.monotonic();reloj_utc=datetime.now(timezone.utc)
    # La vida del episodio tolera la cadencia de CPU; la tarjeta sigue mostrando cobertura vencida.
    gap_temporal=min(65.,max(25.,cfg.intervalo_modelos*(2 if cfg.rotar_modelos else 1)+12))
    episodios={k:SeguimientoEpisodio(k,max_gap=gap_temporal,max_edad=15.) for k in ("agresion","caidas") if k in a.etapas}
    if arma_vivo:episodios["armas"]=SeguimientoEpisodio("armas",max_gap=8.,max_edad=5.)
    if acceso:episodios["acceso"]=SeguimientoEpisodio("acceso",min_positivos=3,max_gap=8.,max_edad=3.)
    last_facial=0.;last_face_seq=-1
    alertas=CentroAlertas();cruces_vistos=0;video_previo=None
    def registrar_aviso(item):
        if item:
            print("AVISO LOCAL:",item["titulo"],"|",item["detalle"],flush=True)
            guardar_resultado({"notificacion":item},revision_humana=True)
    def emitir_episodios(rows):
        for fila in rows:
            data=fechas_episodio(fila,reloj_mono,reloj_utc)
            print("EPISODIO EXP:",fila["tipo"],fila["accion"],"duracion entre indicios:",
                  fila["duracion_entre_indicios_s"],"s | inicio",data["primer_indicio_fin_utc"],
                  "| ultimo",data["ultimo_indicio_fin_utc"],"| cierre",data["fin_decision_utc"],flush=True)
            guardar_resultado({"episodio":data},revision_humana=True)
            registrar_aviso(alertas.episodio(data,time.monotonic()))
    movil_tasks=Queue(maxsize=1);ultimo_movil=0.
    def publicar_movil():
        while not stop.is_set():
            try:frame_movil,vivo_movil,analisis_movil,datos,t_movil=movil_tasks.get(timeout=.2)
            except Empty:continue
            try:
                mini=cv2.resize(frame_movil,(960,540),interpolation=cv2.INTER_AREA)
                ok,buf=cv2.imencode(".jpg",mini,[cv2.IMWRITE_JPEG_QUALITY,72])
                def jpeg(frame):
                    if frame is None:return None
                    h,w=frame.shape[:2];escala=min(1.,960/max(h,w))
                    if escala<1:frame=cv2.resize(frame,(max(1,round(w*escala)),max(1,round(h*escala))),interpolation=cv2.INTER_AREA)
                    valido,b=cv2.imencode(".jpg",frame,[cv2.IMWRITE_JPEG_QUALITY,76])
                    return b.tobytes() if valido else None
                if ok:movil.publicar(buf.tobytes(),datos,t_movil,vivo=jpeg(vivo_movil),analizado=jpeg(analisis_movil))
            except Exception:pass
    if movil:
        mthread=threading.Thread(target=publicar_movil,daemon=True);mthread.start();threads.append(mthread)
    dibujados=deque(maxlen=30);last_preview_seq=-1;vista_previa=None;clave_previa=None
    try:
        while time.monotonic()-start<a.duracion:
            frame,seq,received,state=source.vista();now=time.monotonic();tick=now
            if a.archivo and state=="fin_archivo" and frame is not None:
                last_file_frame=frame.copy();ended_file=True
            if ended_file and frame is None and last_file_frame is not None:
                frame=last_file_frame;state="fin_archivo";seq=last_seq;received=last_time
            good=state in ("video","fin_archivo") and frame is not None
            if not good or source.reconexiones!=last_rec:
                if samples or source.reconexiones!=last_rec or last_preview_seq!=-1:
                    samples.clear();dibujados.clear();epoch+=1;last_preview_seq=-1
                last_rec=source.reconexiones
            if good:
                if a.facial and seq!=last_face_seq and now-last_facial>=1.:
                    ofrecer_reciente(facial_tasks,(epoch,received,frame));last_face_seq=seq;last_facial=now
                if temporales and seq!=last_seq and received-last_time>=.065:
                    if samples and received-samples[-1][1]>1.5:
                        samples.clear();epoch+=1
                    # Mantener memoria acotada; la inferencia de pose usa 640.
                    h,w=frame.shape[:2];scale=min(1,640/max(h,w))
                    small=cv2.resize(frame,(max(1,round(w*scale)),max(1,round(h*scale))),interpolation=cv2.INTER_AREA) if scale<1 else frame.copy()
                    samples.append((seq,received,small));last_seq=seq;last_time=received;frames_seen+=1
                    while samples and received-samples[0][1]>6.5:samples.popleft()
                    if now-last_submission>=(1. if tasks.full() else cfg.intervalo_modelos) and not ended_file:
                        window=ventana_uniforme(list(samples),32) or ventana_uniforme(list(samples),16)
                        if window:
                            ofrecer_reciente(tasks,(epoch,samples[0][1],received,window));last_submission=now
                if arma_vivo and seq!=last_weapon_seq and now-last_weapon>=1/fps_armas:
                    ofrecer_reciente(arm_tasks,(epoch,received,frame))
                    last_weapon=now;last_weapon_seq=seq
                if not a.sin_objetos and seq!=last_objseq and now-last_obj>=1/a.fps_objetos:
                    try:
                        fecha=instante_recepcion(received,time.monotonic(),datetime.now(timezone.utc))
                        ofrecer_reciente(obj_tasks,(epoch,seq,received,fecha,frame))
                        last_obj=now;last_objseq=seq
                    except (ValueError,Full):pass
                if seq!=last_preview_seq:
                    dibujados.append(now);last_preview_seq=seq
            if temporales and ended_file and not final_submitted and len(samples)>=16:
                span=samples[-1][1]-samples[0][1]
                if span>=1:
                    window=ventana_uniforme(list(samples),32,min(6.,span)) or ventana_uniforme(list(samples),16,min(6.,span))
                    if window:
                        try:tasks.put_nowait((epoch,samples[0][1],now,window));final_submitted=True
                        except Full:pass
            with lock:
                current=dict(status);current["resultados"]=dict(status["resultados"])
                objects=dict(obj_status);mic=dict(audio_status);general=dict(general_status);arma_estado=estado_arma;facial_actual=dict(facial_status)
            alertas.cambiar_fuente(epoch)
            # Solo consumir cada ventana de inferencia una vez; no confundir los fotogramas del visor con evidencia.
            if not a.archivo:
                for k,ep_track in episodios.items():
                    emitir_episodios(ep_track.fuente(epoch,now,good))
                    if not good:continue
                    r=current["resultados"].get(k)
                    if k=="acceso" and objects["epoch"]==epoch and objects.get("acceso") is not None:
                        r={"epoch":epoch,"inicio":objects["final"],"final":objects["final"],"item":objects["acceso"]}
                    if r and r["epoch"]==epoch:
                        item=r["item"];positivo=item.get("indicio") if not item.get("error") else None
                        emitir_episodios(ep_track.observar(epoch,r.get("inicio",r["final"]),r["final"],positivo,now))
            contexto_actual=objects.get("contexto") if good and objects["epoch"]==epoch and 0<=now-objects["final"]<=obj_max_edad else None
            fps_video=0.;fps_reciente=0.;texto=""
            vivo_view=None;analizado_view=None;edad_analisis=None
            if good:
                while dibujados and now-dibujados[0]>3:dibujados.popleft()
                fps_video=(len(dibujados)-1)/max(.001,dibujados[-1]-dibujados[0]) if len(dibujados)>1 else 0.
                fps_reciente=objects["fps"] if objects["epoch"]==epoch and now-objects["final"]<=obj_max_edad else 0.
                clave=(epoch,seq)
                if clave!=clave_previa:
                    h,w=frame.shape[:2];scale=min(1.,960/max(h,w))
                    vista_previa=cv2.resize(frame,(max(1,round(w*scale)),max(1,round(h*scale))),interpolation=cv2.INTER_AREA) if scale<1 else frame.copy()
                    if acceso:
                        h,w=vista_previa.shape[:2];x1,y1,x2,y2=acceso
                        cv2.rectangle(vista_previa,(round(x1*w),round(y1*h)),(round(x2*w),round(y2*h)),(255,190,60),2)
                    clave_previa=clave
                vivo_view=vista_previa
                if objects["epoch"]==epoch and objects["imagen"] is not None and 0<=now-objects["final"]<=obj_max_edad:
                    analizado_view=objects["imagen"];edad_analisis=max(0,now-objects["final"])
                if contexto_actual:
                    ctx=contexto_actual
                    if ctx["interaccion_posterior_cruce"]:
                        texto="Interacción posterior al cruce · revisar; no identifica roles"
                    elif ctx["persona_se_detiene_cerca_de_otra"] and any(
                        e.actual or (e.ultimo_cierre and now-e.ultimo_cierre["fin_decision"]<=30)
                        for k,e in episodios.items() if k in ("agresion","armas")):
                        texto="Personas se detienen cerca tras indicio · revisar"
                    else:
                        texto=f"Tránsito observado: {ctx['personas_mov']} personas / {ctx['vehiculos_mov']} vehículos en movimiento"
            cards=[]
            def card(y,title,line,detail,color):
                nivel={(70,85,245):"alto",(0,185,255):"aviso",(80,210,140):"ok"}.get(color,"neutro")
                cards.append({"titulo":title,"estado":line,"detalle":detail,"nivel":nivel})
            okcolor=(80,210,140);warn=(0,185,255);neutral=(162,169,177);red=(70,85,245)
            if contexto_actual:
                ctx=contexto_actual
                if ctx["otros"]==0 and (ctx["personas_mov"] or ctx["vehiculos_mov"]):
                    escena="TRANSITO OBSERVADO"
                elif ctx["personas"] or ctx["vehiculos"]:escena="PERSONAS / VEHICULOS"
                elif ctx["otros"]:escena="OTROS OBJETOS DETECTADOS"
                else:escena="SIN OBJETOS DETECTADOS"
                card(82,"ACTIVIDAD DE CAMARA",escena,f"Personas {ctx['personas']} | Vehiculos {ctx['vehiculos']} | Otros {ctx['otros']}",neutral)
            else:
                card(82,"CAMARA / OBJETOS","VIDEO | "+objects["estado"] if good else "SIN VIDEO",
                     "Sin recuento reciente" if good else "No equivale a ausencia de riesgo",warn)
            types=["agresion","caidas","armas"]
            for k,i in zip(types,range(3)):
                name={"agresion":"PELEA / AGRESION (EXP)","caidas":"POSIBLE CAIDA (EXP)","armas":"OBJETO TIPO ARMA (EXP)"}[k]
                saved=current["resultados"].get(k) if good else None
                item=saved["item"] if saved and saved["epoch"]==epoch else None
                age=max(0,now-saved["final"]) if saved else 0.
                if k not in a.etapas:line,detail,color="NO ACTIVADO","Candidato disponible por separado",neutral
                elif item and item.get("error"):line,detail,color="ERROR DEL MODELO",item["error"],warn
                elif item and age>(5 if k=="armas" and arma_vivo else 15) and not ended_file:
                    line,detail,color="ULTIMO RESULTADO VENCIDO",f"hace {age:.0f}s | esperando ventana nueva",warn
                elif item and item.get("score") is not None:
                    line="INDICIO - REVISAR" if item["indicio"] else "SIN INDICIO EN VENTANA"
                    detail=f"Score {item['score']:.2f} | umbral {item['umbral']:.2f} | hace {age:.0f}s"
                    if k=="armas" and arma_vivo and item.get("persistente"):
                        detail=f"Persistente | score {item['score']:.2f} | no operativo"
                    color=red if item["indicio"] else neutral
                elif item:line,detail,color="COBERTURA INSUFICIENTE","No equivale a ausencia de riesgo",warn
                else:line,detail,color="SIN RESULTADO ACTUAL",arma_estado if k=="armas" and arma_vivo else current["estado"],warn
                if not a.archivo and k in episodios and good and not (item and item.get("error")):
                    line,detail,nivel=episodios[k].vista(now)
                    color=red if nivel=="alto" else warn if nivel=="aviso" else neutral
                if k=="armas" and "no operativo" not in detail.lower():detail += " | NO OPERATIVO"
                card(168+i*86,name,line,detail,color)
            reciente=good and objects["epoch"]==epoch and now-objects["cruce_final"]<6 and objects["cruces"]>0
            if acceso and not a.archivo:
                linea,detalle,nivel=episodios["acceso"].vista(now)
                if linea=="INDICIO PERSISTENTE":linea="ACTIVIDAD EN ACCESO - REVISAR"
                if reciente:detalle="Cruce observado | "+detalle
                card(426,"PUERTA / ACCESO (EXP)",linea,detalle,red if nivel=="alto" else warn if nivel=="aviso" else neutral)
            else:
                card(426,"ZONA / INTRUSION", "CRUCE - REVISAR" if reciente else ("ZONA CONFIGURADA" if zona else "SIN ZONA CONFIGURADA"),
                     f"Cruces observados: {objects['cruces']} | no confirma robo",red if reciente else neutral)
            s_sound=mic["score"] is not None and mic["epoch"]==epoch and 0<=now-mic["final"]<=5
            gen_ok=bool(general["resultados"] and general["epoch"]==epoch and 0<=now-general["final"]<=5)
            top=general["resultados"][0] if gen_ok else None
            prioridad=next((r for r in general["resultados"] if r.get("revisar")),None) if gen_ok else None
            if s_sound and mic["score"]>=.6:
                card(512,"AUDIO / DISPAROS (EXP)","REVISAR POSIBLE DISPARO",
                     f"{audio_mode} | SESA {mic['score']:.2f} | "+(top["etiqueta"] if top else "sin YAMNet"),red)
            elif prioridad:
                card(512,"SONIDO AMBIENTAL (YAMNET)",f"REVISAR: {prioridad['etiqueta']} {prioridad['score']:.2f}",
                     "Candidato no calibrado | "+audio_mode,warn)
            elif top:
                card(512,"SONIDO AMBIENTAL (YAMNET)",f"{top['etiqueta']} {top['score']:.2f}",
                     "Candidato, no confirmacion | "+audio_mode,neutral)
            elif s_sound:
                card(512,"AUDIO / DISPAROS (EXP)","SIN INDICIO EN VENTANA",
                     f"SESA {mic['score']:.2f} / .60 | "+audio_mode,neutral)
            else:
                card(512,"AUDIO / DISPAROS","SIN AUDIO RECIENTE" if audio_mode!="ninguno" else "SIN AUDIO HABILITADO",
                     mic["estado"] if audio_mode!="ninguno" else general["estado"],warn if audio_mode!="ninguno" else neutral)
            riesgo=evaluar_riesgo(epoch,now,good and not a.archivo,current["resultados"],mic) if not a.archivo else {
                "tipo":None,"linea":"SOLO EVALUACION DE CLIP","detalle":"Sin correlacion de riesgo en vivo","nivel":"neutro"}
            card(598,"ASALTO / RIESGO ARMADO (EXP)",riesgo["linea"],riesgo["detalle"],
                 red if riesgo["nivel"]=="alto" else warn if riesgo["nivel"]=="aviso" else neutral)
            if riesgo_epoch!=epoch:ultimo_riesgo.clear();riesgo_epoch=epoch
            tipo=riesgo["tipo"]
            if tipo and now-ultimo_riesgo.get(tipo,-1000)>=10:
                ultimo_riesgo[tipo]=now
                print("REVISION HUMANA:",riesgo["linea"],"|",riesgo["detalle"],flush=True)
                guardar_resultado({"riesgo_armado":riesgo},revision_humana=True)
            if not a.archivo:
                if video_previo is not None and video_previo!=good:
                    registrar_aviso(alertas.nueva("Señal de cámara restablecida" if good else "Señal de cámara perdida",
                        "Video disponible nuevamente." if good else "No se confirma el final de los episodios sin cobertura.","info" if good else "aviso",now,tipo="conexion"))
                video_previo=good
                if reciente and objects["cruces"]>cruces_vistos:
                    registrar_aviso(alertas.nueva("Cruce de zona observado",f"{objects['cruces']-cruces_vistos} nuevo(s) cruce(s). No confirma intrusión delictiva.","aviso",now,tipo="zona"))
                cruces_vistos=max(cruces_vistos,objects["cruces"])
                registrar_aviso(alertas.condicion("riesgo",riesgo["tipo"],riesgo["linea"],riesgo["detalle"]+" · revisión humana",riesgo["nivel"],now))
                registrar_aviso(alertas.condicion("disparo","sesa" if s_sound and mic["score"]>=.6 else None,
                    "Posible sonido de disparo",f"SESA {mic['score']:.2f}; fuente {audio_mode}. No confirma disparo." if s_sound else "",
                    "alto",now))
                registrar_aviso(alertas.condicion("audio",prioridad["etiqueta"] if prioridad else None,
                    f"Sonido para revisar: {prioridad['etiqueta']}" if prioridad else "",
                    f"YAMNet {prioridad['score']:.2f}; candidato acústico no calibrado." if prioridad else "","aviso",now))
                registrar_aviso(alertas.condicion("contexto","cruce" if contexto_actual and contexto_actual["interaccion_posterior_cruce"] else None,
                    "Interacción posterior al cruce","Cercanía y detención observadas; no identifica personas ni roles.","aviso",now))
            c=current["resultados"].get("contexto")
            if good and c and c["epoch"]==epoch and 0<=now-c["final"]<=15 and c["item"].get("indicio"):
                texto=(texto+" · " if texto else "")+f"Contexto EXP: {c['item']['clase'].replace('_',' ')} {c['item']['score']:.2f}"
            tarjetas={k:{"estado":e.vista(now)[0],"detalle":e.vista(now)[1],"nivel":e.vista(now)[2]} for k,e in episodios.items()}
            ultimos=[fechas_episodio(e.ultimo_cierre,reloj_mono,reloj_utc) for e in episodios.values() if e.ultimo_cierre]
            datos={"video":bool(good),"archivo":bool(a.archivo),"perfil":cfg.nombre,"fps_video":round(fps_video,1),
                   "fps_ia":round(fps_reciente,1),"contexto":contexto_actual,"contexto_texto":texto,
                   "edad_analisis":edad_analisis,"edad_vivo":max(0,now-received) if good else None,"episodios":tarjetas,"ultimos":ultimos,"riesgo":riesgo,
                   "audio":top["etiqueta"] if top else ("SESA" if s_sound else "sin audio reciente"),
                   "cards":cards,"notificaciones":alertas.recientes(),
                   "facial":estado_facial(a.facial,facial_actual,epoch,now,good),
                   "rendimiento":{"inferencia_ms":round(objects["inferencia_ms"],1),"latencia_s":round(objects["latencia_s"],3)} if edad_analisis is not None and "inferencia_ms" in objects else None,
                   "aviso":"Experimental: revisar; no confirma delitos ni emergencias"}
            ui_now=time.monotonic()
            canvas=tablero.render(datos,vivo_view,analizado_view,datos["notificaciones"],alertas.toast(ui_now),ui_now)
            if movil and now-ultimo_movil>=.5:
                ultimo_movil=now
                ofrecer_reciente(movil_tasks,(canvas.copy(),vivo_view,analizado_view,datos,now))
            visor.mostrar(canvas)
            if not visor.tecla(control.tecla):break
            if state=="error":break
            # Al terminar el archivo, esperar un resultado que ya esté en cálculo.
            time.sleep(max(.001,1/cfg.fps_visor-(time.monotonic()-tick)))
    except KeyboardInterrupt:pass
    finally:
        for ep_track in episodios.values():
            emitir_episodios(ep_track.interrumpir(time.monotonic(),"fin_de_sesion"))
        stop.set();source.cerrar();cv2.destroyAllWindows()
        for thread in threads:thread.join(timeout=8)
        if movil:movil.cerrar()
    with lock:total=status["n"];obj_total=obj_status["seq"]
    print("FIN:",frames_seen,"cuadros muestreados,",total,"resultados de candidatos. Ningún envío.",flush=True)
    return 0 if total or (a.solo_objetos and obj_total>=0) else 1


if __name__=="__main__":
    raise SystemExit(main())
