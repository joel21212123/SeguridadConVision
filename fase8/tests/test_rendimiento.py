import sys
from pathlib import Path
from queue import Queue
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from fase8.rendimiento import perfil, ofrecer_reciente, modo_imagen, etapa_siguiente, ventana_reciente
from fase8.monitor_experimental import Candidatos, ventana_uniforme


class RendimientoTests(unittest.TestCase):
    def test_auto_cpu_ligero(self):
        p=perfil("auto","cpu")
        self.assertEqual(p.nombre,"ligero")
        self.assertEqual(p.imgsz,320)
        self.assertTrue(p.rotar_modelos)
    def test_auto_cuda_equilibrado(self):
        p=perfil("auto","cuda")
        self.assertEqual(p.nombre,"equilibrado")
        self.assertFalse(p.rotar_modelos)
    def test_configurable(self):
        p=perfil("ligero","cpu",416,2,16,10,3)
        self.assertEqual((p.imgsz,p.fps_objetos,p.fps_visor,p.intervalo_modelos,p.hilos),(416,2,16,10,3))
    def test_no_valores_invalidos(self):
        for options in ({"fps_visor":0},{"fps_objetos":float("nan")},{"intervalo_modelos":1},{"hilos":100},{"imgsz":128}):
            with self.assertRaises(ValueError):perfil("ligero","cpu",**options)
    def test_cola_no_acumula_fotogramas(self):
        q=Queue(maxsize=1)
        for i in range(100):ofrecer_reciente(q,i)
        self.assertEqual(q.qsize(),1)
        self.assertEqual(q.get_nowait(),99)
    def test_fotograma_analizado_exacto(self):
        o={"epoch":2,"seq":20,"imagen":object(),"final":8}
        self.assertEqual(modo_imagen(2,20,o,9),"exacto")
    def test_video_nuevo_no_se_sustituye(self):
        o={"epoch":2,"seq":20,"imagen":object(),"final":8}
        self.assertEqual(modo_imagen(2,21,o,9),"miniatura")
        self.assertEqual(modo_imagen(3,21,o,9),"vivo")
        self.assertEqual(modo_imagen(2,21,o,12),"vivo")
    def test_rotacion_incluye_todos_los_candidatos(self):
        steps=("caidas","agresion","armas")
        i=0;v=[]
        for _ in range(6):
            es,i=etapa_siguiente(steps,i);v.extend(es)
        self.assertEqual(v,list(steps)*2)
    def test_ventana_atrasada_o_fuente_distinta(self):
        self.assertTrue(ventana_reciente(1,1,10,8))
        self.assertFalse(ventana_reciente(1,1,10,4))
        self.assertFalse(ventana_reciente(2,1,10,9))
        self.assertFalse(ventana_reciente(1,1,10,11))
    def test_rotacion_no_duplica_cuadros(self):
        samples=[(i,i*.12,i) for i in range(51)]
        frames=ventana_uniforme(samples,32)
        self.assertEqual(len(frames),32)
        self.assertEqual(len(set(frames)),32)
    def test_cobertura_caidas_no_inventa_score(self):
        m=Candidatos.__new__(Candidatos)
        m.cv=m.np=m.torch=None
        m.etapas={"caidas"};m.errores={}
        item=m.evaluar([None]*16,("caidas",))["caidas"]
        self.assertIsNone(item["score"]);self.assertIsNone(item["indicio"])
    def test_error_modelo_es_independiente(self):
        m=Candidatos.__new__(Candidatos)
        m.cv=m.np=m.torch=None
        m.etapas=set();m.errores={"caidas":"ErrorA","armas":"ErrorB"}
        self.assertEqual(set(m.evaluar([],("armas",))),{"armas"})


if __name__=="__main__":unittest.main()
