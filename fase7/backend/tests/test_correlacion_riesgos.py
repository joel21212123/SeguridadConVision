import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from correlacion_riesgos import Signal,Correlator
class RiskTests(unittest.TestCase):
 def s(self,k,t=0,c='a',score=.8):return Signal(c,k,t,'experimental',score)
 def test_single_weapon_not_crime(self):
  r=Correlator().ingest(self.s('arma_visible'));self.assertEqual([x['tipo'] for x in r],['arma_visible'])
 def test_two_signals(self):
  c=Correlator();c.ingest(self.s('arma_visible',1));r=c.ingest(self.s('sonido_compatible_disparo',3))
  self.assertIn('posible_incidente_violento',[x['tipo'] for x in r])
 def test_camera_isolation(self):
  c=Correlator();c.ingest(self.s('arma_visible',1,'a'));r=c.ingest(self.s('agresion_visible',2,'b'))
  self.assertNotIn('posible_incidente_violento',[x['tipo'] for x in r])
 def test_expiry(self):
  c=Correlator();c.ingest(self.s('arma_visible',0));r=c.ingest(self.s('agresion_visible',6))
  self.assertNotIn('posible_incidente_violento',[x['tipo'] for x in r])
 def test_cooldown(self):
  c=Correlator();self.assertTrue(c.ingest(self.s('caida_visible')));self.assertFalse(c.ingest(self.s('caida_visible',1)));self.assertTrue(c.ingest(self.s('caida_visible',10)))
 def test_zone_alone_not_child(self):
  r=Correlator().ingest(self.s('zona_configurada'))
  self.assertEqual(r[0]['tipo'],'zona_configurada');self.assertNotIn('niño',r[0]['mensaje'])
 def test_fall_zone(self):
  c=Correlator();c.ingest(self.s('zona_configurada'));r=c.ingest(self.s('caida_visible',1))
  self.assertIn('posible_caida_en_zona',[x['tipo'] for x in r])
 def test_missing_signal_not_safe(self):
  r=Correlator().ingest(self.s('cobertura_insuficiente',score=None));self.assertIn('no determina seguridad',r[0]['mensaje'])
 def test_nonmonotonic(self):
  c=Correlator();c.ingest(self.s('arma_visible',2))
  with self.assertRaises(ValueError):c.ingest(self.s('agresion_visible',1))
 def test_invalid_score(self):
  with self.assertRaises(ValueError):self.s('arma_visible',score=1.2)
 def test_never_dispatch(self):
  c=Correlator();r=c.ingest(self.s('arma_visible'))+c.ingest(self.s('agresion_visible',1))
  self.assertTrue(all(x['revision_humana'] and not x['dispatch_automatico'] for x in r))
 def test_two_nonviolent_no_violent(self):
  c=Correlator();c.ingest(self.s('caida_visible'));r=c.ingest(self.s('zona_configurada',1))
  self.assertNotIn('posible_incidente_violento',[x['tipo'] for x in r])
if __name__=='__main__':unittest.main()
