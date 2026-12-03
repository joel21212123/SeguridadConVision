import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np

from video_fase2 import FuenteReciente,GrabadorTiempoReal


class PruebasVideoFase2(unittest.TestCase):
    def setUp(self):
        raiz=Path(__file__).resolve().parents[1]/'datos'
        raiz.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(prefix='test_video_',dir=raiz)
        self.addCleanup(self.tmp.cleanup)
        self.raiz=Path(self.tmp.name)
        self.assertTrue(self.raiz.resolve().is_relative_to(raiz.resolve()))
        self.frame=np.zeros((64,96,3),np.uint8)

    def test_mp4_reabrible_con_tiempo_real_aunque_lleguen_pocos_cuadros(self):
        g=GrabadorTiempoReal(self.raiz,fps=10,limite=10)
        g.iniciar(self.frame,100)
        g.escribir(self.frame+60,100.4)
        g.escribir(self.frame+120,100.9)
        r=g.detener('usuario',101)
        self.assertEqual(r['fotogramas'],10)
        self.assertAlmostEqual(r['duracion_mp4_s'],1)
        self.assertGreater(r['fotogramas_repetidos'],0)
        cap=cv2.VideoCapture(str(g.ruta))
        try:
            self.assertTrue(cap.isOpened())
            self.assertEqual(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),10)
            self.assertAlmostEqual(cap.get(cv2.CAP_PROP_FPS),10)
            self.assertTrue(cap.read()[0])
        finally:
            cap.release()

    def test_limite_finaliza_video_y_estado(self):
        g=GrabadorTiempoReal(self.raiz,fps=10,limite=1)
        g.iniciar(self.frame,100)
        r=g.escribir(self.frame,101.1)
        self.assertFalse(g.activa)
        self.assertEqual(r['motivo'],'limite_de_tiempo')
        self.assertEqual(r['fotogramas'],10)

    def test_interrupcion_no_se_rellena_como_si_hubiera_video(self):
        g=GrabadorTiempoReal(self.raiz,fps=10,limite=10)
        g.iniciar(self.frame,100)
        r=g.escribir(self.frame,103)
        self.assertEqual(r['motivo'],'interrupcion_de_fotogramas')
        self.assertLess(r['duracion_mp4_s'],.2)
        self.assertFalse(g.activa)

    def test_http_mjpeg_y_reconexion_sin_acumular_cuadros(self):
        jpeg=cv2.imencode('.jpg',self.frame)[1].tobytes()
        conexiones=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):
                pass
            def do_GET(self):
                conexiones.append(1)
                self.send_response(200)
                self.send_header('Content-Type','multipart/x-mixed-replace; boundary=frame')
                self.end_headers()
                try:
                    for _ in range(5):
                        self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\nContent-Length: '+str(len(jpeg)).encode()+b'\r\n\r\n'+jpeg+b'\r\n')
                        self.wfile.flush();time.sleep(.03)
                except (BrokenPipeError,ConnectionResetError):
                    pass
        servidor=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        servidor.daemon_threads=True
        hilo=threading.Thread(target=servidor.serve_forever,daemon=True);hilo.start()
        fuente=FuenteReciente(f'http://127.0.0.1:{servidor.server_port}/video').iniciar()
        try:
            limite=time.monotonic()+8
            while time.monotonic()<limite and fuente.secuencia<8:
                time.sleep(.05)
            self.assertGreaterEqual(fuente.secuencia,8)
            self.assertGreaterEqual(len(conexiones),2)
            self.assertGreaterEqual(fuente.reconexiones,1)
            self.assertFalse(hasattr(fuente,'cola'))
        finally:
            fuente.cerrar();servidor.shutdown();servidor.server_close();hilo.join(timeout=2)


if __name__=='__main__':
    unittest.main()
