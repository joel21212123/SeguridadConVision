import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dataset_objetos import lineas_yolo, exportar_revisadas
from comparar_capturas import evaluar_referencia


class PruebasReferencias(unittest.TestCase):
    def test_no_cuenta_iphone_como_mouse_aunque_caja_coincida(self):
        a = dict(clase=0, xyxy=[0, 0, 100, 100], origen='borrador_visual_asistente')
        r = evaluar_referencia(a, [dict(clase='iphone', confianza=.9, xyxy=[0, 0, 100, 100])])
        self.assertEqual(r['estado'], 'clase_incorrecta')
        self.assertTrue(r['referencia_provisional'])

    def test_registra_caja_falsa_aunque_tambien_haya_correcta(self):
        a = dict(clase=2, xyxy=[0, 0, 100, 100], origen='revisada_por_usuario')
        preds = [dict(clase=c, confianza=.8, xyxy=[0, 0, 100, 100]) for c in ('floor fan', 'chair')]
        r = evaluar_referencia(a, preds)
        self.assertEqual(r['estado'], 'clase_correcta_presente')
        self.assertTrue(r['otras_clases_solapadas'])

    def test_normalizacion_y_limites(self):
        registro = dict(ancho=200, alto=100, anotaciones=[dict(clase=0, xyxy=[0,0,100,100])])
        self.assertEqual(lineas_yolo(registro), ['0 0.250000 0.500000 0.500000 1.000000'])
        registro['anotaciones'][0]['xyxy'][2] = 201
        with self.assertRaises(ValueError):
            lineas_yolo(registro)

    def test_borradores_no_se_exportan_para_evaluacion_humana(self):
        raiz = Path(__file__).resolve().parents[1] / 'datos'
        raiz.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='test_dataset_', dir=raiz) as temp:
            self.assertTrue(Path(temp).resolve().is_relative_to(raiz.resolve()))
            with patch('dataset_objetos.DESTINO', Path(temp)):
                carpeta, total = exportar_revisadas(dict(imagenes=[dict(estado='pendiente_revision_usuario')]))
                self.assertEqual(total, 0)
                self.assertEqual(list((carpeta/'labels').glob('*.txt')), [])


if __name__ == '__main__':
    unittest.main()
