import unittest
import numpy as np
from ultralytics.engine.results import Results
from seguimiento_fase2 import SeguimientoObjetos


def resultado(filas):
    return Results(np.zeros((240, 320, 3), dtype=np.uint8), 'prueba',
                   {0: 'person', 1: 'cell phone'}, boxes=np.array(filas, dtype=np.float32).reshape(-1, 6))


class PruebasSeguimiento(unittest.TestCase):
    def setUp(self):
        self.tracker = SeguimientoObjetos(fps=10)
        self.a = [10, 10, 70, 180, .9, 0]
        self.b = [200, 10, 260, 180, .9, 0]

    def test_ids_no_dependen_del_orden_de_deteccion(self):
        uno = self.tracker.actualizar(resultado([self.a, self.b]), 0)
        dos = self.tracker.actualizar(resultado([self.b, self.a]), .1)
        self.assertEqual([x['id'] for x in uno], list(reversed([x['id'] for x in dos])))

    def test_clase_distinta_no_hereda_id_de_persona(self):
        persona = self.tracker.actualizar(resultado([self.a]), 0)[0]['id']
        telefono = self.a.copy(); telefono[-1] = 1
        self.tracker.actualizar(resultado([telefono]), .1)
        nuevo = self.tracker.actualizar(resultado([telefono]), .2)
        self.assertNotEqual(persona, nuevo[0]['id'])

    def test_sin_deteccion_no_inventa_objetos_visibles(self):
        self.tracker.actualizar(resultado([self.a]), 0)
        self.assertEqual(self.tracker.actualizar(resultado([]), .1), [])

    def test_ocultamiento_corto_puede_recuperar_id(self):
        anterior = self.tracker.actualizar(resultado([self.a]), 0)[0]['id']
        self.tracker.actualizar(resultado([]), .1)
        actual = self.tracker.actualizar(resultado([self.a]), .2)[0]['id']
        self.assertEqual(anterior, actual)

    def test_corte_de_fuente_no_reutiliza_ids(self):
        anterior = self.tracker.actualizar(resultado([self.a]), 0)[0]['id']
        self.tracker.reiniciar()
        actual = self.tracker.actualizar(resultado([self.a]), .1)[0]['id']
        self.assertNotEqual(anterior, actual)

    def test_salto_temporal_no_conserva_identidad(self):
        anterior = self.tracker.actualizar(resultado([self.a]), 0)[0]['id']
        actual = self.tracker.actualizar(resultado([self.a]), 4)[0]['id']
        self.assertNotEqual(anterior, actual)

    def test_conserva_cajas_y_confianza_originales(self):
        original = resultado([self.a])
        antes = original.boxes.data.copy()
        traza = self.tracker.actualizar(original, 0)[0]
        np.testing.assert_array_equal(original.boxes.data, antes)
        self.assertEqual(traza['xyxy'], self.a[:4])
        self.assertAlmostEqual(traza['confianza'], .9, places=5)

    def test_movimiento_continuo_mantiene_id_y_trayectoria_acotada(self):
        ids = []
        for i in range(50):
            caja = self.a.copy()
            caja[0] += i * 2; caja[2] += i * 2
            objeto = self.tracker.actualizar(resultado([caja]), i / 10)[0]
            ids.append(objeto['id'])
        self.assertEqual(len(set(ids)), 1)
        self.assertEqual(len(objeto['trayectoria']), 30)

    def test_ausencia_prolongada_expira_id(self):
        anterior = self.tracker.actualizar(resultado([self.a]), 0)[0]['id']
        for i in range(1, 30):
            self.tracker.actualizar(resultado([]), i / 10)
        self.tracker.actualizar(resultado([self.a]), 3)
        nuevo = self.tracker.actualizar(resultado([self.a]), 3.1)[0]['id']
        self.assertNotEqual(anterior, nuevo)


if __name__ == '__main__':
    unittest.main()
