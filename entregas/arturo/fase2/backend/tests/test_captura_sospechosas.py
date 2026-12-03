import unittest

from captura_sospechosas import CapturaSospechosas


def caja(clase='mouse', confianza=.8, xyxy=None):
    return dict(clase=clase, confianza=confianza, xyxy=xyxy or [0, 0, 50, 50])


class PruebasCapturaAutomatica(unittest.TestCase):
    def test_cambio_etiqueta_conserva_ambas_predicciones(self):
        c = CapturaSospechosas()
        self.assertEqual(c.analizar([caja()], 0), [])
        motivos = c.analizar([caja('phone')], .5)
        self.assertEqual(motivos[0]['anterior']['clase'], 'mouse')
        self.assertEqual(motivos[0]['actual']['clase'], 'phone')
        self.assertEqual(c.guardadas, 0)  # Solo se cuenta tras guardar en disco.

    def test_no_confunde_objetos_en_zonas_diferentes(self):
        c = CapturaSospechosas()
        c.analizar([caja()], 0)
        self.assertEqual(c.analizar([caja('phone', xyxy=[100, 100, 150, 150])], .5), [])

    def test_confianza_baja_requiere_dos_observaciones(self):
        c = CapturaSospechosas()
        self.assertEqual(c.analizar([caja(confianza=.45)], 0), [])
        self.assertEqual(c.analizar([caja(confianza=.45)], .1), [])
        self.assertEqual(c.analizar([caja(confianza=.5)], .5)[0]['motivo'],
                         'confianza_baja_persistente')

    def test_no_marca_como_error_una_prediccion_estable_confiada(self):
        c = CapturaSospechosas()
        c.analizar([caja()], 0)
        self.assertEqual(c.analizar([caja()], .5), [])
        self.assertEqual(c.analizar([], 1), [])

    def test_limite_de_capturas(self):
        c = CapturaSospechosas(maximo=1)
        c.analizar([caja()], 0)
        razones = c.analizar([caja('phone')], .5)
        c.confirmar_guardado(razones, .5)
        self.assertEqual(c.analizar([caja()], 20), [])
        self.assertEqual(c.guardadas, 1)

    def test_enfriamiento_y_deduplicacion(self):
        c = CapturaSospechosas()
        c.analizar([caja(confianza=.5)], 0)
        razones = c.analizar([caja(confianza=.5)], .5)
        c.confirmar_guardado(razones, .5)
        self.assertEqual(c.analizar([caja(confianza=.5)], 1), [])
        c.analizar([caja(confianza=.5)], 16)
        self.assertEqual(c.analizar([caja(confianza=.5)], 16.5), [])
        c.analizar([caja(confianza=.5)], 121)
        self.assertTrue(c.analizar([caja(confianza=.5)], 121.5))

    def test_pausa_no_compara_con_imagenes_antiguas(self):
        c = CapturaSospechosas()
        c.analizar([caja()], 0)
        c.reiniciar_comparacion()
        self.assertEqual(c.analizar([caja('phone')], .5), [])


if __name__ == '__main__':
    unittest.main()
