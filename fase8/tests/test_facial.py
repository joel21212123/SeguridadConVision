import hashlib
from pathlib import Path
import tempfile
import unittest
import numpy as np
from fase8.facial import (score_1a1, referencias_validas, escribir_boveda, leer_boveda,
    normalizar, verificar_peso, configuracion_valida, estado_facial, recortar, validar_alias)
from fase8.rendimiento import perfil

def vec(i):
    a=np.zeros(128,dtype=np.float32);a[i]=1;return a
class FacialTests(unittest.TestCase):
    def test_1a1_no_hay_busqueda(self):
        self.assertAlmostEqual(score_1a1(vec(0),[vec(0)]*3),1)
        self.assertEqual(score_1a1(vec(1),[vec(0)]*3),0)
    def test_mediana_resiste_una_muestra(self):
        self.assertEqual(score_1a1(vec(1),[vec(0),vec(0),vec(1)]),0)
    def test_referencias_inconsistentes(self):
        with self.assertRaises(ValueError):referencias_validas([vec(0),vec(0),vec(1)])
    def test_referencias_insuficientes(self):
        with self.assertRaises(ValueError):referencias_validas([vec(0)])
    def test_invalidos(self):
        for v in (np.zeros(128),[1],np.full(128,np.nan),np.full(128,np.inf)):
            with self.assertRaises(ValueError):normalizar(v)
    def test_alias(self):
        self.assertEqual(validar_alias("voluntario_1"),"voluntario_1")
        for alias in ("","../usuario","a b","a"*33):
            with self.assertRaises(ValueError):validar_alias(alias)
    def test_boveda_cifrada_revocacion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"perfiles.enc";passphrase="contraseña-voluntaria-test"
            escribir_boveda(p,passphrase,{"voluntario_1":[v.tolist() for v in [vec(0)]*3]})
            self.assertNotIn(b"voluntario_1",p.read_bytes())
            self.assertIn("voluntario_1",leer_boveda(p,passphrase))
            with self.assertRaises(ValueError):leer_boveda(p,"otra-clave-larga")
            escribir_boveda(p,passphrase,{})
            self.assertEqual(leer_boveda(p,passphrase),{})
            p.write_bytes(p.read_bytes()[:-10])
            with self.assertRaises(ValueError):leer_boveda(p,passphrase)
    def test_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a";p.write_bytes(b"test")
            self.assertEqual(verificar_peso(p,hashlib.sha256(b"test").hexdigest()),str(p))
            with self.assertRaises(ValueError):verificar_peso(p,"0"*64)
    def test_autorizacion_explicita(self):
        z=(0,0,1,1)
        configuracion_valida(True,z,True,False)
        configuracion_valida(False,None,False,False)
        for params in [(True,None,True,False),(True,z,False,False),(True,z,True,True),(False,z,True,False)]:
            with self.assertRaises(ValueError):configuracion_valida(*params)
    def test_estado_desconectado_y_vencido(self):
        r={"epoch":2,"recibido":9,"rostros":0}
        self.assertEqual(estado_facial(True,r,2,10,True)["rostros"],0)
        for e,t,v in [(1,10,True),(2,12,True),(2,10,False),(2,8,True)]:
            self.assertIsNone(estado_facial(True,r,e,t,v)["rostros"])
        self.assertIsNone(estado_facial(False,r,2,10,True)["rostros"])
    def test_recorte(self):
        f=np.zeros((100,200,3));self.assertEqual(recortar(f,(.25,.25,.75,.75)).shape,(50,100,3))
    def test_rapido(self):
        cpu=perfil("rapido","cpu");gpu=perfil("rapido","cuda")
        self.assertEqual((cpu.imgsz,cpu.fps_objetos,cpu.fps_visor),(320,4,20))
        self.assertTrue(cpu.rotar_modelos)
        self.assertEqual((gpu.imgsz,gpu.fps_objetos,gpu.fps_visor),(416,8,26))
        self.assertFalse(gpu.rotar_modelos)
if __name__=="__main__":unittest.main()
