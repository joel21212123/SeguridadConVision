import unittest
from criterios_armas import tipo_indicio


class PruebasIndicios(unittest.TestCase):
    def test_clasifica_objetos_no_incidentes(self):
        self.assertEqual(tipo_indicio('a handgun'),'posible_arma_de_fuego_visible')
        self.assertEqual(tipo_indicio('a kitchen knife'),'posible_objeto_cortante_visible')
    def test_no_hace_coincidencias_parciales_o_eventos(self):
        for etiqueta in ('computer mouse','headphones','hair comb','fan','knifeedge','violence','fighting'):
            self.assertIsNone(tipo_indicio(etiqueta))


if __name__=='__main__':
    unittest.main()
