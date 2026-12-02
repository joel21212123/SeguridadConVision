import unittest,sys,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from validar_cierre_fase7 import spans,sample32,episodes,persistence,visible,fall_features,negative_rate,check
class ReplayTests(unittest.TestCase):
 def test_short(self):self.assertEqual(spans(5,10,2),[(0,5)])
 def test_tail(self):self.assertEqual(spans(13,6,4),[(0,6),(4,10),(7,13)])
 def test_sample_distinct(self):
  v=sample32(2,39);self.assertEqual(len(set(v)),32);self.assertEqual((v[0],v[-1]),(2,38))
 def test_short_invalid(self):self.assertIsNone(sample32(0,31))
 def test_episode_merge(self):self.assertEqual(episodes([0,1,2,4],[True,True,False,True],1.1),[[0.,1.],[4.,4.]])
 def test_persistence_reset(self):self.assertEqual(persistence([1,0,1,1,0,1,1]),[False,False,False,True,False,False,True])
 def test_visibility(self):
  self.assertTrue(visible(3,[[3,5]]));self.assertFalse(visible(6,[[3,5]]))
 def test_box_only(self):
  raw={i:(np.array([[10,10,70,90]]),np.array([.9]),None,(100,100,3)) for i in range(32)}
  f,c=fall_features(raw,list(range(32)));self.assertEqual(f.shape,(40,));self.assertEqual(c,1.)
 def test_neg_rate(self):
  r=[dict(clase=0,duracion_s=60,episodios=[[1,2]]),dict(clase=1,duracion_s=60,episodios=[[1,2]])]
  self.assertEqual(negative_rate(r,'episodios')['extrapolacion_episodios_hora'],60)
 def test_hash(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'data';p.write_bytes(b'abc')
   with self.assertRaises(ValueError):check(p,'0'*64)
if __name__=='__main__':unittest.main()
