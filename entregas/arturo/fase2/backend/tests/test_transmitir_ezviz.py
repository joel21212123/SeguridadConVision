import http.client
import json
import threading
import unittest

import cv2
import numpy as np

from transmitir_ezviz import Puente,direccion_privada


class FuentePrueba:
    secuencia=0

    def vista(self):
        self.secuencia+=1
        return np.zeros((64,96,3),np.uint8),self.secuencia,0,'video'


class PruebasPuenteEZVIZ(unittest.TestCase):
    def setUp(self):
        self.server=Puente(('127.0.0.1',0),'127.0.0.1',FuentePrueba())
        self.hilo=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.hilo.start()
        self.addCleanup(self.cerrar)

    def cerrar(self):
        self.server.shutdown();self.server.server_close();self.hilo.join(timeout=2)

    def conectar(self):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=2)
        self.addCleanup(c.close)
        return c

    def test_health_no_expone_url_ni_clave(self):
        c=self.conectar();c.request('GET','/health');r=c.getresponse()
        self.assertEqual(r.status,200)
        self.assertEqual(set(json.loads(r.read())),{'estado','imagen_reciente','cuadros'})

    def test_video_contiene_jpeg(self):
        c=self.conectar();c.request('GET','/video');r=c.getresponse()
        self.assertEqual(r.status,200)
        self.assertIn('multipart',r.getheader('Content-Type'))
        self.assertIn(b'\xff\xd8',r.read(100))

    def test_opencv_puede_recibir_el_video(self):
        cap=cv2.VideoCapture(f'http://127.0.0.1:{self.server.server_port}/video',cv2.CAP_FFMPEG,
                            [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,3000,cv2.CAP_PROP_READ_TIMEOUT_MSEC,3000])
        try:
            self.assertTrue(cap.isOpened())
            ok,frame=cap.read()
            self.assertTrue(ok)
            self.assertEqual(frame.shape,(64,96,3))
        finally:
            cap.release()

    def test_segundo_receptor_recibe_conflicto(self):
        self.server.receptor.acquire()
        try:
            c=self.conectar();c.request('GET','/video');r=c.getresponse()
            self.assertEqual(r.status,409)
        finally:
            self.server.receptor.release()

    def test_ip_no_permitida_se_rechaza(self):
        self.server.permitida='10.250.35.199'
        c=self.conectar();c.request('GET','/health')
        with self.assertRaises((http.client.RemoteDisconnected,ConnectionError)):
            c.getresponse()

    def test_no_permite_escuchar_en_todas_las_interfaces(self):
        with self.assertRaises(ValueError):
            direccion_privada('0.0.0.0')
        with self.assertRaises(ValueError):
            direccion_privada('8.8.8.8')
