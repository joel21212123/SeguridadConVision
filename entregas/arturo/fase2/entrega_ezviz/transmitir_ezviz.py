"""Puente opcional RTSP -> MJPEG, ligado a ZeroTier y limitado a una IP receptora."""
import argparse
import getpass
import ipaddress
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

os.environ.setdefault('OPENCV_LOG_LEVEL','SILENT')
os.environ.setdefault('OPENCV_FFMPEG_LOGLEVEL','-8')
os.environ.setdefault('OPENCV_FFMPEG_CAPTURE_OPTIONS','rtsp_transport;tcp')
import cv2

from video_fase2 import FuenteReciente


class Puente(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=4

    def __init__(self,direccion,permitida,fuente,fps=10,ancho=1280,calidad=85):
        self.permitida=str(ipaddress.IPv4Address(permitida))
        self.fuente=fuente
        self.fps=fps;self.ancho=ancho;self.calidad=calidad
        self.receptor=threading.Lock()
        super().__init__(direccion,Manejador)

    def verify_request(self,request,client_address):
        return client_address[0]==self.permitida


class Manejador(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        self.connection.settimeout(5)
        if self.path=='/health':
            frame,seq,_,estado=self.server.fuente.vista()
            contenido=json.dumps(dict(estado=estado,imagen_reciente=frame is not None,
                                      cuadros=seq)).encode()
            self.send_response(200);self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(contenido)))
            self.end_headers();self.wfile.write(contenido);return
        if self.path!='/video':
            self.send_error(404);return
        if not self.server.receptor.acquire(blocking=False):
            self.send_error(409,'Ya hay un receptor; cerrar la otra conexion');return
        try:
            self.send_response(200)
            self.send_header('Content-Type','multipart/x-mixed-replace; boundary=frame')
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            ultima=0;sin_imagen=time.monotonic()
            while True:
                frame,seq,_,_=self.server.fuente.vista()
                if frame is not None:
                    sin_imagen=time.monotonic()
                if frame is None or seq==ultima:
                    if time.monotonic()-sin_imagen>5:
                        return
                    time.sleep(.03);continue
                ultima=seq
                h,w=frame.shape[:2]
                if w>self.server.ancho:
                    frame=cv2.resize(frame,(self.server.ancho,max(1,round(h*self.server.ancho/w))))
                ok,jpeg=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,self.server.calidad])
                if not ok:
                    return
                b=jpeg.tobytes()
                self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: '+str(len(b)).encode()+b'\r\n\r\n'+b+b'\r\n')
                self.wfile.flush();time.sleep(1/self.server.fps)
        except (ConnectionError,TimeoutError):
            pass
        finally:
            self.server.receptor.release()
            self.close_connection=True


def direccion_privada(texto):
    ip=ipaddress.IPv4Address(texto)
    if not ip.is_private or ip.is_unspecified or ip.is_multicast or ip.is_loopback:
        raise ValueError('Usa la IPv4 privada de ZeroTier de ese equipo')
    return str(ip)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bind',help='IP ZeroTier de esta PC, no IP LAN de la camara')
    p.add_argument('--permitir',help='IP ZeroTier asignada a Arturo')
    p.add_argument('--puerto',type=int,default=8766)
    p.add_argument('--source-env',help='Variable con URL RTSP; de lo contrario se pide sin eco')
    p.add_argument('--fps',type=int,default=10)
    args=p.parse_args()
    if not 1024<=args.puerto<=65535 or not 1<=args.fps<=15:
        p.error('Puerto 1024..65535 y FPS 1..15')
    try:
        bind=direccion_privada(args.bind or input('IP ZeroTier de tu PC: ').strip())
        receptor=direccion_privada(args.permitir or input('IP ZeroTier de Arturo: ').strip())
    except (ValueError,ipaddress.AddressValueError) as exc:
        p.error(str(exc))
    origen=os.environ.get(args.source_env,'') if args.source_env else getpass.getpass('URL RTSP local completa (no se muestra ni guarda): ')
    u=urlsplit(origen)
    if u.scheme.lower() not in ('rtsp','rtsps') or not u.hostname:
        p.error('Se necesita la URL RTSP real que ya funciona localmente')
    fuente=FuenteReciente(origen)
    try:
        # Validar el enlace de salida antes de abrir la camara.
        servidor=Puente((bind,args.puerto),receptor,fuente,fps=args.fps)
    except OSError:
        p.error('No se pudo usar esa IP/puerto: verifica ZeroTier o si otro transmisor lo ocupa')
    try:
        fuente.iniciar()
        print('Esperando imagen RTSP local...',flush=True)
        limite=time.monotonic()+30
        while time.monotonic()<limite and fuente.vista()[0] is None:
            time.sleep(.1)
        if fuente.vista()[0] is None:
            raise RuntimeError('No llego imagen local. Revisar RTSP, IP LAN y credenciales en esta PC.')
        print(f'VIDEO PARA ARTURO: http://{bind}:{args.puerto}/video',flush=True)
        print(f'Solo se acepta {receptor}. Un receptor a la vez. Ctrl+C para detener.',flush=True)
        servidor.serve_forever(poll_interval=.25)
    except KeyboardInterrupt:
        print('Transmision detenida.')
    finally:
        servidor.server_close();fuente.cerrar()


if __name__=='__main__':
    try:
        main()
    except RuntimeError as exc:
        print(str(exc));raise SystemExit(1)
