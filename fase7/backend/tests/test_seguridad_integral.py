import unittest,sys,json,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from entrenar_caidas_pose import resumen_temporal, medida, metricas, elegir_umbral, iou
from zonas_riesgo import Zona
from entrenar_armas_yolo26 import preparar

class Seguridad(unittest.TestCase):
    def test_features(self):
        self.assertEqual(resumen_temporal([[.5,.4,.5,.1,.8]]*5).shape,(30,))
        self.assertIsNone(resumen_temporal([[.5,.4,.5,.1,.8]]*3))
    def test_invisible_pose(self):
        self.assertIsNone(medida([0,0,10,10],np.zeros((17,3)),(20,20,3)))
    def test_pose(self):
        k=np.ones((17,3));k[[5,6],:2]=[5,2];k[[11,12],:2]=[5,8]
        self.assertAlmostEqual(medida([0,0,10,10],k,(20,20,3))[3],0)
    def test_missing_pose_as_omission(self):
        self.assertEqual(metricas([1,0],[False,False])['FN'],1)
    def test_threshold_validation_only(self):
        t,m=elegir_umbral(np.array([1,1,0,0]),np.array([.8,.7,.2,.1]))
        self.assertEqual(m['recall'],1);self.assertEqual(m['FP'],0)
    def test_iou(self):
        self.assertEqual(iou(np.array([0,0,1,1]),np.array([0,0,1,1])),1)
    def test_zone_persistence(self):
        z=Zona('escalera',[(.25,.25),(.75,.25),(.75,.75),(.25,.75)])
        for t in [0,.4,.8]:self.assertEqual(z.actualizar(t,{1:(.5,.5,.9)}),[])
        self.assertEqual(len(z.actualizar(1.2,{1:(.5,.5,.9)})),1)
        self.assertEqual(z.actualizar(1.5,{1:(.5,.5,.9)}),[])
    def test_zone_missing_track(self):
        z=Zona('zona',[(0,0),(1,0),(1,1),(0,1)])
        z.actualizar(0,{1:(.5,.5,.9)})
        self.assertEqual(z.actualizar(1.2,{1:(.5,.5,.9)}),[])
    def test_zone_low_confidence(self):
        z=Zona('zona',[(0,0),(1,0),(1,1),(0,1)])
        for t in [0,.4,.8,1.2]:self.assertEqual(z.actualizar(t,{1:(.5,.5,.2)}),[])
    def test_zone_exit(self):
        z=Zona('zona',[(.25,.25),(.75,.25),(.75,.75),(.25,.75)])
        z.actualizar(0,{1:(.5,.5,.9)});z.actualizar(.4,{1:(.1,.1,.9)})
        self.assertEqual(z.actualizar(.8,{1:(.5,.5,.9)}),[])
    def test_weapon_invalid_source(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):preparar(Path(d),Path(d)/'out')

if __name__=='__main__':unittest.main()
