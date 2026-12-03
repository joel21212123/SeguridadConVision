import unittest
from especialista_basicos import combinar_cajas


class PruebasFusion(unittest.TestCase):
    def test_persona_se_conserva_y_celular_viejo_se_sustituye(self):
        persona=[0,0,100,100,.9,0]
        filas,nombres=combinar_cajas([persona,[5,5,20,20,.8,1]],[[50,50,80,80,.7,0]],
            {0:'person',1:'iphone'},{0:'cell phone'},{'cell phone'})
        self.assertIn(persona,filas)
        self.assertEqual(len(filas),2)
        self.assertEqual(nombres[int(filas[1][-1])],'cell phone')

    def test_no_se_puede_sustituir_personas(self):
        with self.assertRaises(ValueError):
            combinar_cajas([],[],{0:'person'},{0:'person'},{'person'})

    def test_otras_clases_del_especialista_no_se_cuelan(self):
        filas,_=combinar_cajas([],[[0,0,1,1,.9,0]],{0:'person'},{0:'mouse'},{'headphones'})
        self.assertEqual(filas,[])

    def test_si_no_hay_celular_nuevo_no_reutiliza_un_iphone_descartado(self):
        filas,_=combinar_cajas([[0,0,1,1,.9,0]],[],{0:'iphone'},{},{'cell phone'})
        self.assertEqual(filas,[])
