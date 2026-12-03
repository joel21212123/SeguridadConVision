import tempfile
import unittest
from pathlib import Path
from fase4.evaluar_seguimiento import evaluar
from fase5.eventos import RegistroDemo
from integracion.contrato_backend import validar_evento, validar_metadatos_evidencia, MAX_BYTES
from demo import ejecutar


class SeguimientoTests(unittest.TestCase):
    def test_estable(self):
        self.assertEqual(evaluar([(0,'cubo',1),(1,'cubo',1)])['cambios_id_entre_observaciones'],0)
    def test_cambio_y_ausencia(self):
        r=evaluar([(0,'cubo',1),(1,'cubo',None),(2,'cubo',2)])
        self.assertEqual((r['sin_id'],r['cambios_id_entre_observaciones']),(1,1))
    def test_colision(self):
        self.assertEqual(evaluar([(0,'cubo',1),(0,'pelota',1)])['ids_compartidos_entre_objetos'],1)
    def test_duplicado(self):
        with self.assertRaises(ValueError): evaluar([(0,'cubo',1),(0,'cubo',2)])
    def test_orden(self):
        self.assertEqual(evaluar([(2,'cubo',1),(0,'cubo',1),(1,'cubo',2)])['cambios_id_entre_observaciones'],2)
    def test_id_invalido(self):
        with self.assertRaises(ValueError): evaluar([(0,'cubo',True)])


class EventosTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]); self.addCleanup(self.tmp.cleanup)
        self.ruta=Path(self.tmp.name)/'test.sqlite'
        self.reg=RegistroDemo(self.ruta)
        self.d={'camera_id':'00000000-0000-4000-8000-000000000001','source_event_id':'demo-1','fecha':'2026-12-03T08:00:00-05:00','estado':'pendiente','tipo':'evento_demo','origen':'simulado'}
        self.key=(self.d['camera_id'],self.d['source_event_id'])
    def test_alta_persistente(self):
        self.assertTrue(self.reg.registrar(self.d)); self.assertEqual(RegistroDemo(self.ruta).consultar(*self.key),self.d)
    def test_duplicado_persistente(self):
        self.reg.registrar(self.d); self.assertFalse(RegistroDemo(self.ruta).registrar(self.d)); self.assertEqual(len(self.reg.historial(*self.key)),1)
    def test_conflicto(self):
        self.reg.registrar(self.d)
        with self.assertRaises(ValueError): self.reg.registrar(dict(self.d,fecha='2026-12-03T09:00:00-05:00'))
        self.assertEqual(self.reg.consultar(*self.key),self.d)
    def test_revision(self):
        self.reg.registrar(self.d); self.reg.revisar(*self.key,'revisado','Prueba ficticia')
        self.assertEqual(self.reg.consultar(*self.key)['estado'],'revisado')
        self.assertEqual([x[0] for x in self.reg.historial(*self.key)],['pendiente','revisado'])
    def test_descarte_final(self):
        self.reg.registrar(self.d); self.reg.revisar(*self.key,'descartado','Prueba ficticia')
        with self.assertRaises(ValueError): self.reg.revisar(*self.key,'revisado','Otra prueba')
        self.assertEqual(self.reg.consultar(*self.key)['estado'],'descartado')
    def test_revision_sin_evento(self):
        with self.assertRaises(ValueError): self.reg.revisar(*self.key,'revisado','Prueba ficticia')
    def test_estado_inicial(self):
        with self.assertRaises(ValueError): self.reg.registrar(dict(self.d,estado='revisado'))
    def test_fecha_invalida(self):
        with self.assertRaises(ValueError): validar_evento(dict(self.d,fecha='2026-12-03T08:00:00'))
    def test_uuid_invalido(self):
        with self.assertRaises(ValueError): validar_evento(dict(self.d,camera_id='mal'))
    def test_origen_invalido(self):
        with self.assertRaises(ValueError): self.reg.registrar(dict(self.d,origen='real'))
    def test_evidencias_metadatos(self):
        validar_metadatos_evidencia('image/png',MAX_BYTES)
        for mime,tam in [('video/mp4',10),('image/png',MAX_BYTES+1),('image/jpeg',0)]:
            with self.subTest(mime=mime,tam=tam),self.assertRaises(ValueError): validar_metadatos_evidencia(mime,tam)
    def test_evidencia_sin_archivo(self):
        with self.assertRaises(ValueError): self.reg.registrar(dict(self.d,evidencia={'mime':'image/png','tamano':1,'archivo':'x'}))
    def test_demo_integrada(self):
        self.assertTrue(ejecutar()['eventos']['duplicado_rechazado'])

if __name__=='__main__': unittest.main()
