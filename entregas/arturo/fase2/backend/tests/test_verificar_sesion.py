import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from verificar_sesion_fase2 import verificar


class PruebasVerificarSesion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        carpeta = self.raiz / 'sesion'
        (carpeta / 'videos').mkdir(parents=True)
        imagen = np.zeros((64, 96, 3), np.uint8)
        cv2.imwrite(str(carpeta / 'foto.jpg'), imagen)
        (carpeta / 'foto.json').write_text(json.dumps(dict(original='sesion/foto.jpg', anotada='sesion/foto.jpg')))
        writer = cv2.VideoWriter(str(carpeta / 'videos/clip.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 10, (96, 64))
        self.assertTrue(writer.isOpened())
        for _ in range(5):
            writer.write(imagen)
        writer.release()
        self.datos = dict(id='sesion', error=None, fotogramas=20, dispositivo='cuda:0',
            ejemplos_revision=['sesion/foto.json'], configuracion=dict(segmentos_mp4=[
                dict(archivo='clip.mp4', fotogramas=5, duracion_mp4_s=.5)]))
        self.informe = self.raiz / 'sesion.json'

    def resultado(self):
        self.informe.write_text(json.dumps(self.datos))
        return verificar(self.informe)

    def test_evidencias_completas(self):
        self.assertEqual(self.resultado()['estado'], 'correcto')

    def test_video_truncado_no_pasa_por_primer_cuadro_legible(self):
        self.datos['configuracion']['segmentos_mp4'][0]['fotogramas'] = 8
        self.assertEqual(self.resultado()['estado'], 'incompleto')

    def test_foto_ausente_no_se_da_por_guardada(self):
        (self.raiz / 'sesion/foto.jpg').unlink()
        self.assertEqual(self.resultado()['estado'], 'incompleto')

    def test_inferencia_fallida_no_se_valida_por_tener_archivos(self):
        self.datos['error'] = 'sin fuente'
        self.assertEqual(self.resultado()['estado'], 'incompleto')
