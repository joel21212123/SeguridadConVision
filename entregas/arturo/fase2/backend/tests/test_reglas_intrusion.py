import unittest
from reglas_intrusion import zona_desde_texto, dentro_de_zona, DetectorEntrada

class PruebasReglas(unittest.TestCase):
    def test_zona_valida(self):
        self.assertEqual(zona_desde_texto("0.5,0.2,0.9,1"),(0.5,0.2,0.9,1.0))
    def test_zona_invalida(self):
        for valor in ("1,2,3", "0.9,0.2,0.1,0.6", "a,b,c,d", "-1,0,0.5,1"):
            with self.assertRaises(ValueError):
                zona_desde_texto(valor)
    def test_pie_en_zona(self):
        z=(.5,.2,.9,.8)
        self.assertTrue(dentro_de_zona(600,500,z,1000,1000))
        self.assertFalse(dentro_de_zona(200,500,z,1000,1000))
    def test_alerta_no_se_repite_mientras_ocupada(self):
        d=DetectorEntrada(cuadros_entrada=3, cuadros_salida=2, enfriamiento_segundos=10)
        self.assertFalse(d.actualizar(True,0))
        self.assertFalse(d.actualizar(True,1))
        self.assertTrue(d.actualizar(True,2))
        self.assertFalse(d.actualizar(True,13))
        self.assertFalse(d.actualizar(False,14))
        self.assertFalse(d.actualizar(False,15))
        self.assertFalse(d.actualizar(True,16))
        self.assertFalse(d.actualizar(True,17))
        self.assertTrue(d.actualizar(True,18))
    def test_enfriamiento(self):
        d=DetectorEntrada(cuadros_entrada=1, cuadros_salida=1, enfriamiento_segundos=10)
        self.assertTrue(d.actualizar(True,1))
        self.assertFalse(d.actualizar(False,2))
        self.assertFalse(d.actualizar(True,3))
        self.assertFalse(d.actualizar(False,10))
        self.assertTrue(d.actualizar(True,12))

if __name__ == "__main__":
    unittest.main()
