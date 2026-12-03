import csv,hashlib,json,ssl,sys,tempfile,time,unittest,urllib.request,urllib.error
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/"fase7"/"backend"))
from fase8.episodios import SeguimientoEpisodio,fechas_episodio
from fase8.contexto_escena import ContextoEscena,AccesoObservador
from fase8.visor_movil import VisorMovil,ip_local
from entrenar_contexto import leer_manifest,indices_segmento,CLASES,metricas

def o(i,x,y,clase="person"):
    return dict(id=i,clase=clase,xyxy=[x,y,x+20,y+50])

class Episodios(unittest.TestCase):
    def test_inicia_persistencia_y_cierre_real_distinto(self):
        e=SeguimientoEpisodio("agresion")
        self.assertEqual(e.observar(1,1.,7.,True,7.)[0]["accion"],"indicio_inicial")
        self.assertEqual(e.observar(1,7.,13.,True,13.)[0]["accion"],"persistencia")
        self.assertEqual(e.observar(1,13.,19.,False,19.),[])
        self.assertEqual(e.observar(1,13.,19.,False,20.),[])
        r=e.observar(1,19.,25.,False,25.)[0]
        self.assertEqual(r["accion"],"sin_indicio_posterior")
        self.assertEqual(r["duracion_entre_indicios_s"],6.)
        self.assertEqual(r["primer_negativo_fin"],19.)
    def test_perdida_no_declara_fin(self):
        e=SeguimientoEpisodio("agresion")
        e.observar(1,1.,7.,True,7.)
        self.assertEqual(e.fuente(2,8.,False)[0]["accion"],"fin_no_determinado")
        self.assertIsNone(e.actual)
    def test_cobertura_no_es_negativo(self):
        e=SeguimientoEpisodio("agresion")
        e.observar(1,1.,7.,True,7.)
        e.observar(1,7.,13.,False,13.)
        e.observar(1,13.,19.,None,19.)
        e.observar(1,19.,25.,False,25.)
        self.assertIsNotNone(e.actual);self.assertEqual(e.actual.negativos,1)
    def test_atrasado_no_activa(self):
        e=SeguimientoEpisodio("agresion")
        self.assertEqual(e.observar(1,1.,7.,True,40.),[])
        self.assertIsNone(e.actual)
    def test_sin_cobertura_final_incierto(self):
        e=SeguimientoEpisodio("agresion")
        e.observar(1,1.,7.,True,7.)
        e.observar(1,7.,13.,None,13.)
        self.assertEqual(e.fuente(1,33.,True)[0]["accion"],"fin_no_determinado")
    def test_utc_aproximada(self):
        e=SeguimientoEpisodio("agresion")
        f=e.observar(1,1.,7.,True,7.)[0]
        data=fechas_episodio(f,0.,datetime(2026,12,3,tzinfo=timezone.utc))
        self.assertEqual(data["primer_indicio_fin_utc"],"2026-12-03T00:00:07+00:00")

class Contexto(unittest.TestCase):
    def test_transito_y_objetos(self):
        e=ContextoEscena()
        e.observar(1,1.,[o(1,10,10),o(2,20,30,"car")],["person","car","dog"],200,150)
        r=e.observar(1,2.,[o(1,30,10),o(2,45,30,"car")],["person","car","dog"],200,150)
        self.assertEqual((r["personas"],r["vehiculos"],r["otros"],r["personas_mov"],r["vehiculos_mov"]),(1,1,1,1,1))
    def test_entrada_y_detencion_cercana_no_identifica_roles(self):
        e=ContextoEscena()
        e.observar(1,1.,[o(1,10,10),o(2,60,10)],["person"]*2,200,150)
        e.observar(1,2.,[o(1,45,10),o(2,60,10)],["person"]*2,200,150,[1])
        e.observar(1,3.,[o(1,45,10),o(2,60,10)],["person"]*2,200,150)
        r=e.observar(1,4.,[o(1,45,10),o(2,60,10)],["person"]*2,200,150)
        self.assertTrue(r["interaccion_posterior_cruce"])
        r=e.observar(2,5.,[o(1,45,10),o(2,60,10)],["person"]*2,200,150)
        self.assertFalse(r["interaccion_posterior_cruce"])
    def test_acceso_local_y_movimiento_global(self):
        import numpy as np
        a=AccesoObservador((.25,.25,.75,.75))
        z=np.zeros((90,160),dtype=np.uint8)
        self.assertIsNone(a.observar(1,1.,z,[o(1,40,30)],160,90)["indicio"])
        z2=z.copy();z2[23:67,40:120]=200
        self.assertTrue(a.observar(1,2.,z2,[o(1,50,30)],160,90)["indicio"])
        self.assertIsNone(a.observar(1,3.,np.full_like(z,255),[o(1,50,30)],160,90)["indicio"])
    def test_acceso_sin_persona_no_concluye(self):
        import numpy as np
        a=AccesoObservador((.25,.25,.75,.75));z=np.zeros((90,160),dtype=np.uint8)
        a.observar(1,1.,z,[],160,90);z[23:67,40:120]=255
        self.assertIsNone(a.observar(1,2.,z,[],160,90)["indicio"])

class Entrenamiento(unittest.TestCase):
    def test_muestras_16_unicas(self):
        self.assertEqual(len(set(indices_segmento(20,200,1,7))),16)
        with self.assertRaises(ValueError):indices_segmento(1,20,1,3)
    def test_metricas_abstencion_no_es_acierto(self):
        m=metricas([0,0,1],[0,-1,1],len(CLASES))
        self.assertAlmostEqual(m["accuracy"],2/3);self.assertEqual(m["abstenciones"],1)
    def test_manifiesto_fuentes_y_hash(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);f=root/"m.csv";rows=[]
            for p,n in [("train",5),("val",2),("test",2)]:
                for c in CLASES:
                    for i in range(n):
                        filename=f"{p}_{c}_{i}.mp4";(root/filename).write_text(filename)
                        rows.append([filename,f"{p}_{c}_{i}",p,c,0,6])
            def escribir():
                with f.open("w",newline="") as fp:
                    wr=csv.writer(fp);wr.writerow(["ruta","fuente","particion","clase","inicio_s","fin_s"]);wr.writerows(rows)
            escribir();self.assertEqual(len(leer_manifest(f,root)),63)
            rows[-1][1]=rows[0][1];escribir()
            with self.assertRaisesRegex(ValueError,"Fuga de fuente"):leer_manifest(f,root)
            rows[-1][1]="test_unica";(root/rows[-1][0]).write_bytes((root/rows[0][0]).read_bytes());escribir()
            with self.assertRaisesRegex(ValueError,"Video duplicado"):leer_manifest(f,root)

class Movil(unittest.TestCase):
    def test_ip_privada_explica_limite(self):
        self.assertEqual(str(ip_local("192.168.1.10")),"192.168.1.10")
        with self.assertRaises(ValueError):ip_local("0.0.0.0")
        with self.assertRaises(ValueError):ip_local("8.8.8.8")
    def test_https_real_token_y_caducidad(self):
        with tempfile.TemporaryDirectory() as td:
            v=VisorMovil("127.0.0.1",0,Path(td))
            try:
                ctx=ssl.create_default_context(cafile=str(Path(v.tmp.name)/"cert.pem"))
                import socket
                with socket.create_connection(("127.0.0.1",v.port)) as raw,ctx.wrap_socket(raw,server_hostname="127.0.0.1") as s:
                    self.assertEqual(hashlib.sha256(s.getpeercert(binary_form=True)).hexdigest(),v.huella)
                jpeg=b"\xff\xd8\xff\xd9"
                v.publicar(jpeg,{"video":True})
                def get(path,token=None):
                    req=urllib.request.Request(f"https://127.0.0.1:{v.port}"+path,headers={"Authorization":"Bearer "+token} if token else {})
                    return urllib.request.urlopen(req,context=ctx,timeout=3).read()
                with self.assertRaises(urllib.error.HTTPError) as ex:get("/v1/estado")
                self.assertEqual(ex.exception.code,401)
                self.assertTrue(json.loads(get("/v1/estado",v.token))["video"])
                self.assertEqual(get("/v1/imagen",v.token),jpeg)
                with v.lock:v.recibido=time.monotonic()-4
                with self.assertRaises(urllib.error.HTTPError) as ex:get("/v1/imagen",v.token)
                self.assertEqual(ex.exception.code,503)
            finally:v.cerrar()

if __name__=="__main__":unittest.main()
