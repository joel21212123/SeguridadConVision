import json,ssl,sys,tempfile,time,unittest,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from fase8.alertas_ui import CentroAlertas
from fase8.tablero import Tablero,ControlVista
from fase8.visor import mapear_click
from fase8.visor_movil import VisorMovil

class Alertas(unittest.TestCase):
    def test_distintas_no_repiten_por_frame(self):
        a=CentroAlertas()
        self.assertIsNotNone(a.condicion("audio","grito","Grito","Revisar","aviso",1))
        for i in range(2,30):self.assertIsNone(a.condicion("audio","grito","Grito","Revisar","aviso",i))
        a.condicion("audio",None,"","","",30)
        self.assertIsNotNone(a.condicion("audio","grito","Grito","Revisar","aviso",31))
        self.assertEqual(len(a.recientes()),2)
    def test_duracion_y_no_confirma_calma(self):
        a=CentroAlertas();f={"tipo":"agresion","accion":"sin_indicio_posterior","duracion_entre_indicios_s":12.5,"ventanas_positivas":2}
        r=a.episodio(f,5)
        self.assertIn("12.5",r["detalle"]);self.assertIn("No confirma calma",r["detalle"])
        f["accion"]="fin_no_determinado"
        self.assertIn("fin no determinado",a.episodio(f,6)["titulo"])
    def test_cola_toast_historial_acotado(self):
        a=CentroAlertas(3)
        for k in range(4):a.nueva(str(k),"Detalle","aviso",10)
        self.assertEqual(len(a.recientes()),3)
        self.assertEqual(a.toast(10)["titulo"],"0")
        self.assertEqual(a.toast(14)["titulo"],"1")
        self.assertEqual(a.recientes()[0]["titulo"],"3")

class Vista(unittest.TestCase):
    def test_ampliar_volver_comparar_historial(self):
        c=ControlVista()
        self.assertTrue(c.click(750,480));self.assertEqual(c.modo,"analisis")
        self.assertTrue(c.tecla(27));self.assertEqual(c.modo,"vivo")
        self.assertTrue(c.tecla(ord("b")));self.assertEqual(c.modo,"comparar")
        c.click(1000,30);self.assertEqual(c.modo,"historial")
        c.click(800,545);self.assertEqual(c.pagina,1)
        c.click(680,545);self.assertEqual(c.pagina,0)
    def test_coordenadas_con_margen(self):
        self.assertEqual(mapear_click(400,200,(80,20,640,360),1280,720),(640.,360.))
        self.assertIsNone(mapear_click(40,200,(80,20,640,360),1280,720))
    def test_render_real_todos_los_modos(self):
        import numpy as np
        live=np.zeros((180,320,3),np.uint8);anal=live.copy();anal[:,:,1]=180
        c=ControlVista();t=Tablero(c)
        a=CentroAlertas();a.nueva("Posible caída","Primera observación positiva. Revisión humana.","aviso",1)
        datos={"video":True,"edad_analisis":.3,"fps_video":14.,"fps_ia":1.5,"perfil":"ligero","cards":[
            {"titulo":"POSIBLE CAÍDA","estado":"Indicador experimental","detalle":"Verificar contexto antes de confirmar.","nivel":"aviso"}]*7}
        for m in ("vivo","analisis","comparar","historial"):
            c.elegir(m);img=t.render(datos,live,anal,a.recientes(),a.toast(1),1)
            self.assertEqual(img.shape,(720,1280,3));self.assertEqual(img.dtype,np.uint8)
        c.elegir("analisis");img=t.render(dict(datos,video=False,edad_analisis=None),None,None,[],None,2)
        self.assertEqual(img.shape,(720,1280,3))

class CanalMovil(unittest.TestCase):
    def test_vistas_separadas_y_no_disponibles(self):
        with tempfile.TemporaryDirectory() as td:
            srv=VisorMovil("127.0.0.1",0,Path(td))
            try:
                ctx=ssl.create_default_context(cafile=str(Path(srv.tmp.name)/"cert.pem"))
                jpg=b"\xff\xd8\xff\xd9";otro=b"\xff\xd8abc\xff\xd9"
                srv.publicar(jpg,{"video":True},vivo=jpg,analizado=otro)
                def get(ruta,auth=True):
                    req=urllib.request.Request(f"https://127.0.0.1:{srv.port}"+ruta,headers={"Authorization":"Bearer "+srv.token} if auth else {})
                    return urllib.request.urlopen(req,context=ctx,timeout=3).read()
                self.assertEqual(get("/v1/vivo"),jpg);self.assertEqual(get("/v1/analizado"),otro)
                self.assertTrue(json.loads(get("/v1/estado"))["vista_analizada"])
                with self.assertRaises(urllib.error.HTTPError) as e:get("/v1/analizado",False)
                self.assertEqual(e.exception.code,401)
                srv.publicar(jpg,{"video":True,"edad_analisis":3.1},vivo=jpg,analizado=otro)
                self.assertFalse(json.loads(get("/v1/estado"))["vista_analizada"])
                with self.assertRaises(urllib.error.HTTPError) as e:get("/v1/analizado")
                self.assertEqual(e.exception.code,503)
                srv.publicar(jpg,{"video":False})
                self.assertFalse(json.loads(get("/v1/estado"))["vista_vivo"])
                with self.assertRaises(urllib.error.HTTPError) as e:get("/v1/vivo")
                self.assertEqual(e.exception.code,503)
            finally:srv.cerrar()
if __name__=="__main__":unittest.main()
