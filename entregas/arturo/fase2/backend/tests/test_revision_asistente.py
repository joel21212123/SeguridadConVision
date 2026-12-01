import unittest

from revision_asistente_fase2 import evaluar


class PruebasAuditoria(unittest.TestCase):
    def test_neckband_no_cuenta_como_audifonos(self):
        r=evaluar([dict(id='a',predicciones=[dict(clase='neckband',confianza=.9)])],
                  {'a':dict(presentes=['headphones'])})['por_clase']
        self.assertEqual(r['headphones']['FN'],1)
        self.assertEqual(r['headphones']['TP'],0)
        self.assertEqual(r['neckband']['FP'],1)

    def test_iphone_es_falso_telefono_si_hay_mouse(self):
        r=evaluar([dict(id='a',predicciones=[dict(clase='iphone',confianza=.9)])],
                  {'a':dict(presentes=['mouse'])})['por_clase']
        self.assertEqual(r['phone']['FP'],1)
        self.assertEqual(r['mouse']['FN'],1)

    def test_objeto_borroso_excluido_no_inventa_etiqueta(self):
        r=evaluar([dict(id='a',predicciones=[])],
                  {'a':dict(presentes=[],ambiguas=['mouse'])})['por_clase']
        self.assertEqual(sum(r['mouse'].values()),0)

    def test_alias_y_umbral_sin_incluir_otras_clases(self):
        r=evaluar([dict(id='a',predicciones=[dict(clase='floor fan',confianza=.7),
                  dict(clase='headphones',confianza=.3),dict(clase='cabinet',confianza=.9)])],
                  {'a':dict(presentes=['fan','headphones'])})['por_clase']
        self.assertEqual(r['fan']['TP'],1)
        self.assertEqual(r['headphones']['FN'],1)
        self.assertNotIn('cabinet',r)
