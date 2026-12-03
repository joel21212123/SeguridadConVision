import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from recolectar_objetos import Recoleccion, CLASES
from dataset_objetos import lineas_yolo, exportar_revisadas


class PruebasRecoleccion(unittest.TestCase):
    def setUp(self):
        raiz = Path(__file__).resolve().parents[1] / 'datos'
        raiz.mkdir(exist_ok=True)
        self.temporal = tempfile.TemporaryDirectory(prefix='test_recoleccion_', dir=raiz)
        self.addCleanup(self.temporal.cleanup)
        self.raiz = Path(self.temporal.name)
        self.assertTrue(self.raiz.resolve().is_relative_to(raiz.resolve()))

    def test_fotos_no_inventan_cajas_ni_aprobacion(self):
        sesion = Recoleccion('entrenamiento', self.raiz)
        ok, _ = sesion.capturar(np.zeros((40,60,3),np.uint8),0,0)
        self.assertTrue(ok)
        d = json.loads(sesion.ruta.read_text(encoding='utf-8'))
        r = d['imagenes'][0]
        self.assertEqual(r['estado'],'pendiente_revision_usuario')
        self.assertEqual(r['anotaciones'],[])
        self.assertEqual(r['particion'],'entrenamiento')
        self.assertTrue((sesion.carpeta/r['imagen']).exists())

    def test_no_guarda_rafaga_repetida(self):
        s = Recoleccion('entrenamiento', self.raiz)
        imagen = np.zeros((40,60,3),np.uint8)
        self.assertTrue(s.capturar(imagen,0,0)[0])
        self.assertFalse(s.capturar(imagen+20,0,1)[0])
        self.assertFalse(s.capturar(imagen,0,3)[0])
        self.assertTrue(s.capturar(imagen+30,0,4)[0])
        self.assertEqual(len(s.datos['imagenes']),2)

    def test_validacion_tiene_otro_grupo_y_particion(self):
        a = Recoleccion('entrenamiento', self.raiz)
        b = Recoleccion('validacion', self.raiz)
        self.assertNotEqual(a.sesion,b.sesion)
        self.assertEqual(b.datos['particion'],'validacion')
        with self.assertRaises(ValueError):
            Recoleccion('evaluacion_reservada', self.raiz)

    def test_exportacion_preserva_seis_clases_y_validacion(self):
        s = Recoleccion('validacion', self.raiz)
        s.capturar(np.zeros((40,60,3),np.uint8),5,0)
        r=s.datos['imagenes'][0]
        r['estado']='revisada_por_usuario'
        r['anotaciones']=[dict(clase=5,xyxy=[0,0,60,40],origen='usuario')]
        self.assertTrue(lineas_yolo(r,CLASES)[0].startswith('5 '))
        carpeta,total=exportar_revisadas(s.datos,s.carpeta)
        self.assertEqual(total,1)
        meta=json.loads((carpeta/'exportacion.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['uso'],'validacion')
        self.assertEqual(meta['grupo_sesion'],s.sesion)
        self.assertEqual((carpeta/'classes.txt').read_text(encoding='utf-8').splitlines(),CLASES)


if __name__=='__main__':
    unittest.main()
