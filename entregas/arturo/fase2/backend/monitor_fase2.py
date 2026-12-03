"""Monitor de Fase 2: fuente USB/HTTP/RTSP/archivo, IA, fotos, MP4 y metricas."""
import argparse
import json
import math
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

os.environ.setdefault('OPENCV_LOG_LEVEL','SILENT')
os.environ.setdefault('YOLO_CONFIG_DIR',str(Path(__file__).resolve().parent.parent/'.config-yolo'))
import cv2
import numpy as np
import torch
from especialista_basicos import cargar_detector

from evaluacion_local import EvaluacionLocal
from fase_02_deteccion import dibujar_detecciones
from video_fase2 import FuenteReciente, GrabadorTiempoReal
from captura_sospechosas import CapturaSospechosas


def argumentos():
    p=argparse.ArgumentParser(description=__doc__)
    fuente=p.add_mutually_exclusive_group()
    fuente.add_argument('--source')
    fuente.add_argument('--source-env')
    p.add_argument('--nombre',default='camara_fase2')
    p.add_argument('--modelo',default='yoloe-11s-seg-pf.pt')
    p.add_argument('--perfil-especialista',type=Path,help='Perfil de clases evaluadas; opcional')
    p.add_argument('--fps',type=int,default=10)
    p.add_argument('--conf',type=float,default=.40)
    p.add_argument('--segundos',type=float,default=0)
    p.add_argument('--limite-video',type=int,default=120)
    p.add_argument('--espera-inicial',type=int,default=30)
    p.add_argument('--sin-ventana',action='store_true')
    p.add_argument('--grabar',action='store_true')
    p.add_argument('--foto-inicial',action='store_true',help='Guarda el primer cuadro procesado')
    p.add_argument('--captura-automatica',action='store_true',help='Guarda candidatos y muestras periodicas para revision; maximo 20')
    p.add_argument('--sin-seguimiento',action='store_true',help='Desactiva IDs y trayectorias; conserva la deteccion')
    p.add_argument('--revision-riesgos',action='store_true',help='Guarda candidatos locales para revision humana')
    a=p.parse_args()
    if a.revision_riesgos and a.sin_seguimiento:
        p.error('La revision de riesgos requiere seguimiento')
    if not 1<=a.fps<=30 or not 0<a.conf<=1 or not math.isfinite(a.segundos) or a.segundos<0:
        p.error('FPS 1..30, confianza 0..1 y duracion finita no negativa')
    if not 1<=a.limite_video<=3600 or not 1<=a.espera_inicial<=300:
        p.error('Limite video 1..3600 y espera 1..300 segundos')
    if a.sin_ventana and not a.segundos:
        p.error('La prueba sin ventana requiere --segundos')
    origen=os.environ.get(a.source_env,'').strip() if a.source_env else (a.source or '0').strip()
    if not origen:
        p.error('La fuente esta vacia')
    if '://' in origen and urlsplit(origen).scheme.lower() not in ('http','https','rtsp','rtsps'):
        p.error('Protocolo de video no admitido')
    return a,origen


def main():
    args,origen=argumentos()
    raiz=Path(__file__).resolve().parent.parent
    ruta=Path(args.modelo)
    if not ruta.is_absolute():
        ruta=raiz/ruta
    if not ruta.exists():
        raise FileNotFoundError('Modelo local no disponible')
    dispositivo=0 if torch.cuda.is_available() else 'cpu'
    print('[CARGA]',ruta.name,'| dispositivo',dispositivo,flush=True)
    modelo=cargar_detector(ruta,args.perfil_especialista)
    clases=[modelo.names[i] for i in range(len(modelo.names))]
    evaluacion=EvaluacionLocal(ruta.name,args.fps,args.segundos,args.conf)
    seguimiento=None
    registro_seguimiento=None
    if not args.sin_seguimiento:
        from seguimiento_fase2 import SeguimientoObjetos, dibujar_seguimiento
        seguimiento=SeguimientoObjetos(args.fps)
        carpeta=evaluacion.raiz/evaluacion.id
        carpeta.mkdir(parents=True,exist_ok=True)
        ruta_seguimiento=carpeta/'seguimiento.jsonl'
        registro_seguimiento=ruta_seguimiento.open('w',encoding='utf-8')
        evaluacion.config['registro_seguimiento']=str(ruta_seguimiento.relative_to(evaluacion.raiz))
    evaluacion.config.update(nombre_fuente=args.nombre,
        perfil_especialista=str(args.perfil_especialista) if args.perfil_especialista else None,
        tipo_fuente='red' if '://' in origen else ('webcam' if origen.isdecimal() else 'archivo'),
        nota_fuente='La URL y sus credenciales no se registran en el informe.')
    revision=None
    if args.revision_riesgos:
        from revision_riesgos_fase3 import RevisionRiesgos
        revision=RevisionRiesgos()
        evaluacion.config['revision_riesgos']='candidatos locales y marcas manuales'
    fuente=FuenteReciente(origen).iniciar()
    grabador=GrabadorTiempoReal(evaluacion.raiz/evaluacion.id/'videos',args.fps,args.limite_video)
    intencion_grabar=args.grabar
    ultimo_seq=0
    ultimo_frame=None
    ultimo_resultado=None
    ultima_vista=None
    ultima_recepcion=0.
    segmentos=[]
    latencias=[]
    motivo='limite_de_tiempo'
    error=None
    titulo='Fase 2 | S: foto | V: video | F: error | Q: salir'
    inicio=time.monotonic()
    contador_ia=0
    automaticas=CapturaSospechosas()
    auto_activa=args.captura_automatica
    ultimo_muestreo=time.monotonic()
    ultimo_estado=inicio
    evaluacion.config.update(captura_automatica_inicial=auto_activa,
        muestreo_periodico_s=60,limite_capturas_automaticas=20)
    estado_anterior=None
    try:
        if not args.sin_ventana:
            cv2.namedWindow(titulo,cv2.WINDOW_NORMAL)
        print('[CONTROLES] S foto | V iniciar/detener MP4 | F guardar error | A captura automatica | Q/ESC salir',flush=True)
        if revision is not None:
            print('[FASE 3] R: marcar un incidente para revision humana',flush=True)
        while not args.segundos or time.monotonic()-inicio<args.segundos:
            ciclo=time.perf_counter()
            frame,secuencia,recibido,estado=fuente.vista()
            if estado!=estado_anterior:
                print('[FUENTE]',estado,flush=True);estado_anterior=estado
            if frame is not None and secuencia!=ultimo_seq:
                resultado=modelo.predict(frame,device=dispositivo,imgsz=640,conf=args.conf,verbose=False)[0]
                vista=frame.copy()
                cantidad,personas,_=dibujar_detecciones(vista,resultado,clases)
                if seguimiento is not None:
                    objetos=seguimiento.actualizar(resultado,recibido)
                    dibujar_seguimiento(vista,objetos)
                    if revision is not None:
                        candidatos=revision.actualizar(objetos,recibido)
                        if candidatos:
                            ruta_evento=evaluacion.guardar_ejemplo(
                                frame,vista,resultado,'indicio_para_revision',
                                [dict(o,camara=args.nombre) for o in candidatos])
                            print('[REVISION] Indicio pendiente de comprobacion:',ruta_evento.name,flush=True)
                    registro_seguimiento.write(json.dumps(dict(cuadro=contador_ia+1,
                        tiempo_s=round(time.monotonic()-inicio,3),objetos=objetos),ensure_ascii=False)+'\n')
                    if contador_ia%args.fps==0:
                        registro_seguimiento.flush()
                contador_ia+=1
                if contador_ia>3:
                    latencias.append((time.monotonic()-recibido)*1000)
                    if len(latencias)>10000:
                        latencias.pop(0)
                evaluacion.registrar((time.perf_counter()-ciclo)*1000,resultado,frame)
                ultimo_frame=frame;ultimo_resultado=resultado;ultima_vista=vista
                ultimo_seq=secuencia;ultima_recepcion=recibido
                if intencion_grabar:
                    if not grabador.activa:
                        grabador.iniciar(vista,time.monotonic())
                        print('[VIDEO] Grabacion iniciada',flush=True)
                    else:
                        fin=grabador.escribir(vista,time.monotonic())
                        if fin:
                            segmentos.append(fin)
                            print('[VIDEO]',fin['motivo'],flush=True)
                            if fin['motivo']=='limite_de_tiempo':
                                intencion_grabar=False
                if args.foto_inicial and contador_ia==1:
                    evaluacion.guardar_ejemplo(frame,vista,resultado,'foto_inicial')
                if contador_ia==1:
                    print('[OK] Primera imagen procesada en',modelo.predictor.model.device,flush=True)
                ahora=time.monotonic()
                if auto_activa and automaticas.guardadas<automaticas.maximo:
                    if automaticas.ultimo_analisis is None or ahora-automaticas.ultimo_analisis>=automaticas.intervalo:
                        detecciones=[dict(xyxy=b[:4],confianza=b[-2],clase=resultado.names[int(b[-1])])
                                     for b in resultado.boxes.data.cpu().tolist()]
                        razones=automaticas.analizar(detecciones,ahora)
                        periodica=ahora-ultimo_muestreo>=60
                        if razones or (periodica and (automaticas.ultimo_guardado is None or ahora-automaticas.ultimo_guardado>=15)):
                            try:
                                evaluacion.guardar_ejemplo(frame,vista,resultado,
                                    'candidato_automatico' if razones else 'muestra_periodica',razones)
                                automaticas.confirmar_guardado(razones,ahora)
                                ultimo_muestreo=ahora
                            except OSError:
                                auto_activa=False
                                print('[REVISION] Captura automatica pausada: no se pudo guardar',flush=True)
                if ahora-ultimo_estado>=60:
                    print(f'[ESTADO] {contador_ia} cuadros | {evaluacion.fps:.2f} FPS | capturas auto {automaticas.guardadas}',flush=True)
                    ultimo_estado=ahora
            elif estado not in ('video','fin_archivo'):
                ultimo_frame=None;ultimo_resultado=None;ultima_vista=None
                automaticas.reiniciar_comparacion()
                if seguimiento is not None:
                    seguimiento.reiniciar()
                if revision is not None:
                    revision.reiniciar()
                if grabador.activa:
                    segmentos.append(grabador.detener('fuente_interrumpida'))
            if estado=='fin_archivo' and secuencia==ultimo_seq:
                motivo='fin_archivo';break
            if estado=='error':
                raise RuntimeError('No se pudo leer la fuente de video')
            if not contador_ia and time.monotonic()-inicio>args.espera_inicial:
                raise TimeoutError('No llego video dentro del tiempo de espera')
            tecla=255
            if not args.sin_ventana:
                pantalla=ultima_vista.copy() if ultima_vista is not None else np.zeros((480,640,3),np.uint8)
                cv2.rectangle(pantalla,(0,0),(pantalla.shape[1],65),(25,25,25),-1)
                lineas=[f'{estado} | IA: {evaluacion.fps:.1f}/{args.fps} FPS | REC: {"SI" if grabador.activa else "NO"}',
                        f'S foto | V video | F error | A auto {"ON" if auto_activa else "OFF"} {automaticas.guardadas}/20 | Q salir']
                for i,linea in enumerate(lineas):
                    cv2.putText(pantalla,linea,(8,24+25*i),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1)
                cv2.imshow(titulo,pantalla)
                tecla=cv2.waitKey(1)&0xff
                if cv2.getWindowProperty(titulo,cv2.WND_PROP_VISIBLE)<1:
                    motivo='ventana_cerrada';break
            if tecla in (ord('q'),27):
                motivo='cerrado_por_usuario';break
            if tecla==ord('a'):
                auto_activa=not auto_activa
                automaticas.reiniciar_comparacion()
                ultimo_muestreo=time.monotonic()
            if tecla==ord('v'):
                intencion_grabar=not intencion_grabar
                if not intencion_grabar and grabador.activa:
                    segmentos.append(grabador.detener('usuario',time.monotonic()))
            marca_manual=revision is not None and tecla==ord('r')
            if tecla in (ord('s'),ord('f')) or marca_manual:
                if ultimo_frame is not None and time.monotonic()-ultima_recepcion<3:
                    evaluacion.guardar_ejemplo(ultimo_frame,ultima_vista,ultimo_resultado,
                        'incidente_marcado_por_operador' if marca_manual else
                        ('error_observado' if tecla==ord('f') else 'foto_usuario'),
                        [dict(camara=args.nombre)] if marca_manual else None)
                else:
                    print('[FOTO] No hay imagen reciente',flush=True)
            time.sleep(max(0,1/args.fps-(time.perf_counter()-ciclo)))
    except KeyboardInterrupt:
        motivo='interrumpido_por_usuario'
    except Exception as exc:
        motivo='error';error=str(exc);raise
    finally:
        if registro_seguimiento is not None:
            registro_seguimiento.close()
            evaluacion.config['seguimiento']=seguimiento.resumen()
        if grabador.activa:
            segmentos.append(grabador.detener('fin_sesion'))
        fuente.cerrar()
        if not args.sin_ventana:
            cv2.destroyAllWindows()
        evaluacion.config.update(segmentos_mp4=segmentos,reconexiones=fuente.reconexiones,
            capturas_automaticas=automaticas.guardadas,
            cuadros_recibidos=fuente.secuencia,buffer_maximo_cuadros=1,
            latencia_local_ms_mediana=round(float(np.median(latencias)),2) if latencias else None,
            nota_latencia='Desde recepcion local hasta resultado; no incluye tiempo previo en telefono/red.')
        evaluacion.finalizar(motivo,error)


if __name__=='__main__':
    main()
