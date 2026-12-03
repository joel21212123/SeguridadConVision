import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
from ultralytics.engine.results import Results

from evaluacion_local import EvaluacionLocal


class PruebasEvaluacion(unittest.TestCase):
    def test_error_sin_camara_no_se_reporta_como_validacion_exitosa(self):
        with tempfile.TemporaryDirectory() as carpeta:
            e = EvaluacionLocal('modelo.pt', 15, 90, .4, carpeta)
            e.finalizar('error', 'No se pudo abrir webcam')
            datos = json.loads(e.ruta.read_text(encoding='utf-8'))
            self.assertEqual(datos['motivo_fin'], 'error')
            self.assertEqual(datos['fotogramas'], 0)
            self.assertFalse(datos['precision_evaluada'])
            self.assertNotIn('latencia_ms_mediana', datos)

    def test_evidencia_conserva_prediccion_y_pide_revision(self):
        with tempfile.TemporaryDirectory() as carpeta:
            e = EvaluacionLocal('modelo.pt', 15, 90, .4, carpeta)
            imagen = np.zeros((32, 48, 3), dtype=np.uint8)
            r = Results(imagen, path='', names={0: 'mouse'},
                        boxes=np.array([[1, 2, 20, 25, .8, 0]], dtype=np.float32))
            e.guardar_ejemplo(imagen, imagen, r, 'candidato_automatico',
                              [{'motivo': 'confianza_baja_persistente'}])
            registro = json.loads((e.raiz / e.ejemplos[0]).read_text(encoding='utf-8'))
            self.assertEqual(registro['estado'], 'pendiente_revision_humana')
            self.assertIsNone(registro['correccion_humana'])
            self.assertEqual(registro['predicciones'][0]['clase'], 'mouse')
            self.assertEqual(registro['tipo'], 'candidato_automatico')
            self.assertEqual(registro['razones_sospecha'][0]['motivo'], 'confianza_baja_persistente')
            self.assertEqual(cv2.imread(str(e.raiz / registro['original'])).shape, imagen.shape)

    def test_latencias_excluyen_calentamiento(self):
        with tempfile.TemporaryDirectory() as carpeta:
            e = EvaluacionLocal('modelo.pt', 15, 90, .4, carpeta)
            imagen = np.zeros((32, 48, 3), dtype=np.uint8)
            r = Results(imagen, path='', names={}, boxes=np.empty((0, 6), dtype=np.float32))
            for latencia in (1000, 1000, 1000, 20, 40):
                e.registrar(latencia, r, imagen)
            datos = e.finalizar('limite_de_tiempo')
            self.assertEqual(datos['latencia_ms_mediana'], 30)
            self.assertEqual(datos['fotogramas'], 5)
            self.assertEqual(datos['resolucion'], [48, 32])
            self.assertFalse(datos['precision_evaluada'])


if __name__ == '__main__':
    unittest.main()
