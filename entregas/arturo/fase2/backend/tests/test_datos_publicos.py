import unittest
from datos_basicos_publicos import cajas_validas


def fila(clase='persona',x='0.1'):
    return dict(LabelName=clase,XMin=x,XMax='0.8',YMin='0.1',YMax='0.8',IsGroupOf='0',IsDepiction='0')


class PruebasDatosPublicos(unittest.TestCase):
    def test_padre_e_hijo_no_duplican_persona(self):
        cajas=cajas_validas([fila(),fila('hombre','0.11')],{'persona':0,'hombre':0})
        self.assertEqual(len(cajas),1)

    def test_grupo_no_se_convierte_en_instancia(self):
        r=fila();r['IsGroupOf']='1'
        self.assertEqual(cajas_validas([r],{'persona':0}),[])

    def test_coordenadas_invalidas_se_rechazan(self):
        with self.assertRaises(ValueError):
            cajas_validas([fila(x='0.9')],{'persona':0})

    def test_clases_diferentes_no_se_fusionan(self):
        self.assertEqual(len(cajas_validas([fila(),fila('audifonos')],{'persona':0,'audifonos':1})),2)
