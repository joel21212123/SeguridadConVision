"""Pure rule tests and integration with the real Fase 6 app on a temporary repository."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "fase6"))
from fase8.zona_por_id import CrucePorID, zona_desde_texto
from fase8.sesion_camara import Sesion, instante_recepcion, MODELO
from fase8.monitor_camaras import resolver_fuente
from fase8.puente_api import validate_batch, camera_access, enviar
from scv6.main import create_app
from tests.support.local import LocalRepository
from tests.support.demo import init_demo
from fastapi.testclient import TestClient

F = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
OUT = dict(id=1, clase="person", xyxy=[10, 10, 30, 50])
INSIDE = dict(id=1, clase="person", xyxy=[65, 10, 85, 70])


def jpg():
    output = BytesIO()
    Image.new("RGB", (32,32), (50,80,100)).save(output, format="JPEG")
    return output.getvalue()


class ZonaTests(unittest.TestCase):
    def setUp(self):
        self.z = CrucePorID((.5, 0, 1, 1))
    def frame(self, o, t):
        return self.z.actualizar(o, t, 100, 100)
    def test_cruce_y_no_duplicacion(self):
        self.assertEqual([self.frame([o], i*.3) for i,o in enumerate([OUT,OUT,INSIDE,INSIDE,INSIDE,INSIDE])],
                         [[],[],[],[],[1],[]])
    def test_inicia_dentro_no_cruce(self):
        self.assertEqual([self.frame([INSIDE], t*.3) for t in range(6)], [[]]*6)
    def test_cruce_nuevo_tras_salida(self):
        o=[OUT,OUT,INSIDE,INSIDE,INSIDE,OUT,OUT,INSIDE,INSIDE,INSIDE]
        self.assertEqual(sum((self.frame([a], i*.3) for i,a in enumerate(o)), []), [1,1])
    def test_id_distinto_no_hereda(self):
        self.frame([OUT],0);self.frame([OUT],.3)
        for i in range(4):
            self.assertEqual(self.frame([{**INSIDE,"id":2}], .6+.3*i), [])
    def test_reconexion_y_gap(self):
        self.frame([OUT],0);self.frame([OUT],.3)
        self.z.reiniciar()
        self.assertEqual([self.frame([INSIDE], .6+.3*i) for i in range(4)],[[]]*4)
        self.z.reiniciar();self.frame([OUT],0);self.frame([OUT],.3)
        self.assertEqual([self.frame([INSIDE], 5+.3*i) for i in range(4)],[[]]*4)
    def test_ausencia_no_es_salida(self):
        for i in range(5):self.frame([INSIDE],i*.3)
        for i in range(3):self.frame([],1.5+.3*i)
        self.assertEqual([self.frame([INSIDE],2.4+.3*i) for i in range(4)],[[]]*4)
    def test_dos_ids_independientes(self):
        for i in range(2):
            self.frame([OUT,{**OUT,"id":2}],i*.3)
        self.frame([INSIDE,{**OUT,"id":2}],.6)
        self.frame([INSIDE,{**INSIDE,"id":2}],.9)
        self.assertEqual(self.frame([INSIDE,{**INSIDE,"id":2}],1.2),[1])
        self.assertEqual(self.frame([INSIDE,{**INSIDE,"id":2}],1.5),[2])
    def test_caja_y_zona_invalidas(self):
        with self.assertRaises(ValueError): zona_desde_texto("1,0,0,1")
        self.assertEqual(self.frame([{**INSIDE,"xyxy":[100,0,1,1]}],0),[])
        self.assertEqual(self.frame([{**INSIDE,"xyxy":[65,float("nan"),85,70]}],.2),[])
    def test_reloj(self):
        self.assertEqual(instante_recepcion(5.0,5.5,F),F-timedelta(seconds=.5))
        with self.assertRaises(ValueError): instante_recepcion(1,5,F)
    def test_fuentes_solo_vivas(self):
        self.assertEqual(resolver_fuente("0",None),"0")
        with self.assertRaises(ValueError): resolver_fuente("video.mp4",None)
        with patch.dict(os.environ,{"SCV_PRUEBA":"http://127.0.0.1:8770/video"}):
            self.assertEqual(resolver_fuente(None,"SCV_PRUEBA"),os.environ["SCV_PRUEBA"])
        with patch.dict(os.environ,{"SCV_PRUEBA":"file:///etc/passwd"}):
            with self.assertRaises(ValueError): resolver_fuente(None,"SCV_PRUEBA")


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.dir=Path(self.tmp.name)
        self.cam=str(uuid4())
        self.session=Sesion(self.dir,self.cam)
        self.row=self.session.registrar(1,5,F,jpg())
    def tearDown(self):self.tmp.cleanup()
    def change(self, update):
        p=deepcopy(self.row);update(p); self.session.archivo.write_text(json.dumps(p)+"\n",encoding="utf8")
    def test_foto_hash_y_api_schema(self):
        rows=validate_batch(self.session.archivo,self.cam,True,F)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][0]["model_name"],MODELO)
        self.assertIsNone(rows[0][0]["score"])
        self.assertEqual(rows[0][1],jpg())
    def test_metadata_sin_fotos(self):
        self.assertIsNone(validate_batch(self.session.archivo,self.cam,False,F)[0][1])
    def test_origen_simulado_rechazado(self):
        self.change(lambda p:p.update(origen="simulado"))
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,self.cam,False,F)
    def test_tipo_experimental_rechazado(self):
        self.change(lambda p:p["evento"].update(event_type="caida_visible"))
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,self.cam,False,F)
    def test_camara_equivocada(self):
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,str(uuid4()),False,F)
    def test_futuro_y_score_rechazados(self):
        self.change(lambda p:p["evento"].update(observed_at=(F+timedelta(hours=1)).isoformat()))
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,self.cam,False,F)
        self.change(lambda p:p["evento"].update(score=.99))
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,self.cam,False,F)
    def test_foto_modificada(self):
        (self.session.carpeta/self.row["evidencia"]["archivo"]).write_bytes(b"x")
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,self.cam,True,F)
    def test_duplicado_y_traversal(self):
        self.session.archivo.write_text((json.dumps(self.row)+"\n")*2)
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,self.cam,False,F)
        self.change(lambda p:p["evidencia"].update(archivo="../privado.jpg"))
        with self.assertRaises(ValueError):validate_batch(self.session.archivo,self.cam,False,F)
    def test_api_real_con_repositorio_aislado(self):
        with TemporaryDirectory() as tmp:
            repo=LocalRepository(Path(tmp));fixture=init_demo(Path(tmp))
            site=fixture["site_id"]
            h={"Authorization":"Bearer "+fixture["users"]["admin"]["token"]}
            with TestClient(create_app(repo,"test")) as c:
                cam=c.post("/api/v1/cameras",headers=h,json={"site_id":site,"name":"Prueba aislada","device_code":"test8"})
                self.assertEqual(cam.status_code,201)
                ident=cam.json()["id"]
                sess=Sesion(self.dir,ident)
                sess.registrar(1,5,F,jpg())
                rows=validate_batch(sess.archivo,ident,True,F)
                camera_access(c,h,site,ident,write=True)
                self.assertEqual(enviar(c,h,rows),{"creados":1,"reutilizados":0,"fotos":1,"errores":0})
                self.assertEqual(enviar(c,h,rows),{"creados":0,"reutilizados":1,"fotos":1,"errores":0})
                listado=c.get("/api/v1/events",headers=h,params={"site_id":site}).json()
                self.assertEqual(len(listado),1);e=listado[0]
                self.assertEqual(e["status"],"pendiente")
                self.assertEqual(c.get(f"/api/v1/events/{e['id']}/evidences",headers=h).status_code,200)
                self.assertEqual(c.get("/api/v1/events",params={"site_id":site}).status_code,401)
                rev=c.patch(f"/api/v1/events/{e['id']}/review",headers=h,json={"status":"descartado","note":"Prueba aislada","expected_version":1})
                self.assertEqual(rev.status_code,200)
                self.assertEqual(rev.json()["status"],"descartado")
                self.assertEqual(rev.json()["version"],2)
                self.assertEqual(enviar(c,h,rows)["errores"],1)
                self.assertEqual(c.get("/api/v1/audit",headers=h,params={"site_id":site}).status_code,200)
                viewer={"Authorization":"Bearer "+fixture["users"]["viewer"]["token"]}
                with self.assertRaises(RuntimeError):camera_access(c,viewer,site,ident,write=True)

class VisorYModelosTests(unittest.TestCase):
    def test_letterbox_cuatro_tres_en_pantalla_ancha(self):
        from fase8.visor import dimensiones
        self.assertEqual(dimensiones(640,480,1280,720),(960,720,160,0))
    def test_letterbox_rotacion(self):
        from fase8.visor import dimensiones
        self.assertEqual(dimensiones(480,640,1280,720),(540,720,370,0))
    def test_hash_pesos_no_carga_otros(self):
        import hashlib
        from fase8.evaluar_clip_experimental import check_hash
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"modelo.bin";p.write_bytes(b"prueba")
            self.assertEqual(check_hash(p,hashlib.sha256(b"prueba").hexdigest()),p)
            with self.assertRaises(ValueError):check_hash(p,"0"*64)

class VentanaTemporalTests(unittest.TestCase):
    def test_muestrea_cuadros_unicos(self):
        from fase8.monitor_experimental import ventana_uniforme
        samples=[(i,i*.1,i) for i in range(61)]
        r=ventana_uniforme(samples,32)
        self.assertEqual(len(r),32)
        self.assertEqual(len(set(r)),32)
        self.assertEqual((r[0],r[-1]),(0,60))
    def test_falta_tiempo_o_cuadros_no_predice(self):
        from fase8.monitor_experimental import ventana_uniforme
        self.assertIsNone(ventana_uniforme([(i,i*.03,i) for i in range(61)],32))
        self.assertIsNone(ventana_uniforme([(i,i*.4,i) for i in range(16)],32))
        self.assertEqual(len(ventana_uniforme([(i,i*.4,i) for i in range(16)],16)),16)
    def test_interrupcion_y_estado_obsoleto(self):
        from fase8.monitor_experimental import ventana_uniforme,formato_resultado
        m=[(i,i*.1+(2 if i>25 else 0),i) for i in range(61)]
        self.assertIsNone(ventana_uniforme(m,32))
        self.assertIn("SIN RESULTADO RECIENTE",formato_resultado("CAIDA",{"score":.99},40,1))
        self.assertIn("COBERTURA INSUFICIENTE",formato_resultado("CAIDA",{"score":None},10,9))
