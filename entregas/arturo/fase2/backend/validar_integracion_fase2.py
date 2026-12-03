"""Prueba reproducible HTTP local -> IA -> JPG/MP4. No usa camaras reales."""
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np


def main():
    raiz=Path(__file__).resolve().parent.parent
    fin=threading.Event()
    class Emisor(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def do_GET(self):
            if self.path!='/video':
                self.send_error(404);return
            self.send_response(200)
            self.send_header('Content-Type','multipart/x-mixed-replace; boundary=frame')
            self.end_headers()
            cuadro=0
            try:
                while not fin.is_set():
                    imagen=np.full((240,320,3),(30,50,80),np.uint8)
                    x=(cuadro*7)%240
                    cv2.rectangle(imagen,(x,70),(x+60,150),(70,200,100),-1)
                    cv2.putText(imagen,f'PRUEBA LOCAL {cuadro}',(10,30),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),1)
                    jpeg=cv2.imencode('.jpg',imagen)[1].tobytes()
                    self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: '+str(len(jpeg)).encode()+b'\r\n\r\n'+jpeg+b'\r\n')
                    self.wfile.flush();cuadro+=1;fin.wait(1/15)
            except ConnectionError:
                pass
    servidor=ThreadingHTTPServer(('127.0.0.1',0),Emisor)
    servidor.daemon_threads=True
    hilo=threading.Thread(target=servidor.serve_forever,daemon=True);hilo.start()
    env=os.environ.copy()
    env['YOLO_CONFIG_DIR']=str(raiz/'.config-yolo')
    env['FASE2_FUENTE_PRUEBA']=f'http://127.0.0.1:{servidor.server_port}/video'
    comando=[sys.executable,'-u',str(raiz/'backend/monitor_fase2.py'),
        '--source-env','FASE2_FUENTE_PRUEBA','--nombre','prueba_integracion_local',
        '--segundos','70','--sin-ventana','--grabar','--limite-video','8','--foto-inicial','--captura-automatica']
    inicio=time.time()
    print('[PRUEBA] HTTP localhost -> YOLOE CUDA -> foto y MP4 de ocho segundos',flush=True)
    try:
        proceso=subprocess.run(comando,cwd=raiz,env=env,capture_output=True,text=True,timeout=110)
    finally:
        fin.set();servidor.shutdown();servidor.server_close();hilo.join(timeout=2)
    print(proceso.stdout,flush=True)
    if proceso.returncode:
        print(proceso.stderr[-3000:],flush=True)
        raise RuntimeError('El monitor no completo la integracion')
    carpeta=raiz/'backend/datos/fase_02/evaluaciones'
    informes=[p for p in carpeta.glob('*.json') if p.stat().st_mtime>=inicio]
    candidatos=[(p,json.loads(p.read_text(encoding='utf-8'))) for p in informes]
    p,d=next((p,d) for p,d in candidatos if d['configuracion'].get('nombre_fuente')=='prueba_integracion_local')
    if not str(d['dispositivo']).startswith('cuda') or not d['fotogramas'] or d['error']:
        raise AssertionError('No se confirmo inferencia en CUDA')
    if not d['ejemplos_revision']:
        raise AssertionError('No se guardo la foto de prueba')
    if not d['configuracion'].get('capturas_automaticas',0):
        raise AssertionError('No se guardaron muestras automaticas de revision')
    comprobados=[]
    for ruta in (carpeta/d['id']/'videos').glob('*.mp4'):
        cap=cv2.VideoCapture(str(ruta))
        try:
            fps=cap.get(cv2.CAP_PROP_FPS)
            cantidad=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if not cap.isOpened() or not cap.read()[0] or not fps:
                raise AssertionError('MP4 ilegible')
            duracion=cantidad/fps
            if abs(duracion-8)>.2:
                raise AssertionError('Duracion MP4 no corresponde al limite de ocho segundos')
            comprobados.append(dict(archivo=ruta.name,fps=fps,cuadros=cantidad,duracion_s=duracion))
        finally:
            cap.release()
    if not comprobados:
        raise AssertionError('No se encontro MP4 para verificar')
    resultado=dict(fecha=datetime.now().astimezone().isoformat(),estado='correcto',
        tipo='simulacion_HTTP_local_no_camara_remota',informe=str(p),mp4=comprobados,
        fps_efectivos=d['fps_promedio'],cuadros_IA=d['fotogramas'],
        limitaciones='No mide precision ni latencia real de red. No valida el telefono ni ZeroTier.')
    destino=raiz/'backend/datos/fase_02/integracion_local.json'
    destino.write_text(json.dumps(resultado,ensure_ascii=False,indent=2),encoding='utf-8')
    print('[VERIFICADO]',json.dumps(resultado,ensure_ascii=True),flush=True)


if __name__=='__main__':
    main()
