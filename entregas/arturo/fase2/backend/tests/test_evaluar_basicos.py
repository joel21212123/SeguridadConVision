import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from evaluar_basicos_fase2 import coincidencias,metricas,conocidas_por_imagen


class PruebasEvaluacionCajas(unittest.TestCase):
    def test_clase_correcta_en_lugar_equivocado_es_falso(self):
        r=coincidencias([dict(clase=2,confianza=.9,xyxy=[.7,.7,.9,.9])],[[2,.1,.1,.3,.3]])
        self.assertFalse(r[0]['tp'])

    def test_no_cuenta_dos_cajas_para_el_mismo_objeto(self):
        p=dict(clase=2,confianza=.9,xyxy=[.1,.1,.3,.3])
        r=coincidencias([p,dict(p,confianza=.8)],[[2,.1,.1,.3,.3]])
        self.assertEqual(sum(b['tp'] for b in r),1)

    def test_celular_sobre_mouse_es_error(self):
        r=coincidencias([dict(clase=1,confianza=.9,xyxy=[.1,.1,.3,.3])],[[2,.1,.1,.3,.3]])
        m=metricas(r,Counter({2:1}))
        self.assertEqual(m['cell phone']['FP'],1)
        self.assertEqual(m['mouse']['FN'],1)

    def test_prediccion_perfecta_tiene_ap_uno(self):
        r=coincidencias([dict(clase=2,confianza=.9,xyxy=[.1,.1,.3,.3])],[[2,.1,.1,.3,.3]])
        self.assertAlmostEqual(metricas(r,Counter({2:1}))['mouse']['AP50'],1)

    def test_no_inventa_negativos_de_clases_sin_verificar(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            meta=root/'backend/datos/fase_02/openimages/meta';meta.mkdir(parents=True)
            (meta/'classes.csv').write_text('/p,Person\n/m,Man\n/c,Mobile phone\n')
            (meta/'verified.csv').write_text('ImageID,Source,LabelName,Confidence\na,verification,/m,0\na,verification,/c,0\n')
            with patch('evaluar_basicos_fase2.ROOT',root):
                r=conocidas_por_imagen(dict(imagenes={'a':dict(particion='val',cajas=[[2,.1,.1,.3,.3]])}))
            self.assertEqual(r['a'],{1,2})
