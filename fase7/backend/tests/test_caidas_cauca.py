import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from entrenar_caidas_cauca import resumen_box,seleccionar
from entrenar_caidas_pose import elegir_umbral,metricas

class FallCaucaTests(unittest.TestCase):
 def test_box_only_without_pose(self):
  rows=[(i,.5,.5,.5,.8,.2) for i in range(16)]
  f=resumen_box(rows,[])
  self.assertEqual(f.shape,(40,));self.assertTrue(np.isfinite(f).all())
  self.assertEqual(f[-2],.5);self.assertEqual(f[-1],0)
 def test_missing_box(self):
  self.assertIsNone(resumen_box([(i,.5,.5,.5,.8,.2) for i in range(15)],[]))
 def test_pose_coverage(self):
  rows=[(i,.5,.5,.5,.8,.2) for i in range(32)]
  f=resumen_box(rows,[(0,.5,.7),(2,.3,.8)])
  self.assertEqual(f.shape,(40,));self.assertEqual(f[-1],2/32)
 def test_select_track(self):
  b=np.array([[15,15,50,55],[80,80,90,90]])
  c=np.array([.7,.95])
  self.assertEqual(seleccionar(b,c,None,(100,100,3),0),0)
  self.assertEqual(seleccionar(b,c,b[1],(100,100,3),0),1)
 def test_reacquisition(self):
  b=np.array([[80,80,90,90]])
  prev=np.array([0,0,10,10])
  self.assertIsNone(seleccionar(b,np.array([.9]),prev,(100,100,3),0))
  self.assertEqual(seleccionar(b,np.array([.9]),prev,(100,100,3),3),0)
 def test_missing_coverage_counts_omission(self):
  y=np.array([1,1,0,0]);s=np.array([.9,np.nan,.1,.2])
  t,m=elegir_umbral(y,s)
  self.assertEqual(m['FN'],1);self.assertEqual(m['recall'],.5)
if __name__=='__main__':unittest.main()
