from pathlib import Path
import sys
from queue import Queue
from types import SimpleNamespace as NS
import unittest
import tempfile
import threading
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from fase8.riesgo_armado import PersistenciaArma,evaluar_riesgo
from fase8.audio_vivo import VentanaAudio,enviar_bloque,comando_ffmpeg,BYTES_BLOQUE,clasificar_remoto,bloques_red
from fase8.clasificar_audio import resumir

def visual(ini,fin,epoch=2,positivo=True,persistente=False):
    return dict(inicio=ini,final=fin,epoch=epoch,item=dict(indicio=positivo,persistente=persistente,score=.7))
def audio(ini=9,fin=13,epoch=2,modo="camara",score=.8):
    return dict(inicio=ini,final=fin,epoch=epoch,modo=modo,score=score)
class Riesgo(unittest.TestCase):
    def test_arma_sola_no_asalto(self):
        r=evaluar_riesgo(2,14,True,{"armas":visual(12,13,persistente=True)}, {})
        self.assertEqual(r["tipo"],"arma")
    def test_arma_agresion_coincidente(self):
        r=evaluar_riesgo(2,14,True,{"armas":visual(12,13,persistente=True),"agresion":visual(7,13)}, {})
        self.assertEqual(r["tipo"],"arma_agresion")
    def test_arma_no_persistente(self):
        r=evaluar_riesgo(2,14,True,{"armas":visual(12,13),"agresion":visual(7,13)}, {})
        self.assertEqual(r["tipo"],"arma")
    def test_arma_disparo(self):
        r=evaluar_riesgo(2,14,True,{"armas":visual(12,13,persistente=True)},audio())
        self.assertEqual(r["tipo"],"arma_disparo")
    def test_sonido_sin_arma(self):
        self.assertEqual(evaluar_riesgo(2,14,True,{},audio())["tipo"],"sonido")
    def test_agresion_sonido(self):
        self.assertEqual(evaluar_riesgo(2,14,True,{"agresion":visual(7,13)},audio())["tipo"],"agresion_sonido")
    def test_mic_independiente_no_correlaciona(self):
        r=evaluar_riesgo(2,14,True,{"armas":visual(12,13,persistente=True)},audio(modo="mic"))
        self.assertEqual(r["tipo"],"arma")
    def test_ventanas_vencidas_y_fuente_distinta(self):
        self.assertIsNone(evaluar_riesgo(2,20,True,{"armas":visual(12,13,persistente=True)},audio())["tipo"])
        self.assertIsNone(evaluar_riesgo(3,14,True,{"armas":visual(12,13,persistente=True)},audio())["tipo"])
    def test_ventanas_no_coinciden(self):
        r=evaluar_riesgo(2,14,True,{"armas":visual(12,13,persistente=True),"agresion":visual(1,5)}, {})
        self.assertEqual(r["tipo"],"arma")
    def test_sin_video_no_fusion_visual(self):
        r=evaluar_riesgo(2,14,False,{"armas":visual(12,13,persistente=True)},audio())
        self.assertEqual(r["tipo"],"sonido")
    def test_persistencia_dos_cuadros_unicos(self):
        p=PersistenciaArma()
        self.assertFalse(p.observar(1,1.,True)[0])
        self.assertTrue(p.observar(1,2.,True)[0])
        self.assertFalse(p.observar(1,2.,True)[0])
        self.assertFalse(p.observar(2,3.,True)[0])
        self.assertFalse(p.observar(2,7.,True)[0])
        self.assertFalse(p.observar(2,8.,False)[0])
        self.assertFalse(p.observar(2,9.,True)[0])

class Audio(unittest.TestCase):
    pcm=b"\x00"*BYTES_BLOQUE
    def test_cuatro_bloques_sin_duplicar(self):
        v=VentanaAudio()
        for i in range(3):self.assertIsNone(v.agregar((1,10.+i,self.pcm),10+i))
        r=v.agregar((1,13.,self.pcm),13.)
        self.assertEqual((r[0],r[1],r[2],len(r[3])),(1,9.,13.,128000))
    def test_interrupcion_recorta(self):
        v=VentanaAudio()
        for i in range(3):v.agregar((1,10.+i,self.pcm),10+i)
        self.assertIsNone(v.agregar(None,13.))
        self.assertTrue(v.discontinuidad)
        self.assertIsNone(v.agregar((1,13.,self.pcm),13.))
    def test_no_mezcla_epoch_ni_bloque_obsoleto(self):
        v=VentanaAudio()
        for i in range(3):v.agregar((1,10.+i,self.pcm),10+i)
        self.assertIsNone(v.agregar((2,13.,self.pcm),13.))
        self.assertTrue(v.discontinuidad)
        self.assertIsNone(v.agregar((2,14.,self.pcm),20.))
    def test_llegada_masiva_no_correlaciona(self):
        v=VentanaAudio()
        for i in range(4):self.assertIsNone(v.agregar((1,10+i*.1,self.pcm),10+i*.1))
    def test_cola_acotada_marca_corte(self):
        q=Queue(maxsize=2);enviar_bloque(q,1);enviar_bloque(q,2);enviar_bloque(q,3)
        self.assertIsNone(q.get_nowait());self.assertEqual(q.get_nowait(),3)
    def test_comando_red_no_shell_ni_video_ni_archivo(self):
        cmd=comando_ffmpeg("ffmpeg","rtsp://192.0.2.1:554/stream")
        self.assertEqual(cmd[-1],"pipe:1");self.assertIn("0:a:0",cmd);self.assertIn("-vn",cmd)
        self.assertIn("-rtsp_transport",cmd)
        with self.assertRaises(ValueError):comando_ffmpeg("ffmpeg","file:///x")
    def test_clasificacion_general_deduplica_y_prioriza(self):
        cats=[NS(category_name="Speech",score=.9),NS(category_name="Screaming",score=.6)]
        cats2=[NS(category_name="Speech",score=.4),NS(category_name="Siren",score=.7)]
        rs=[NS(classifications=[NS(categories=cats)]),NS(classifications=[NS(categories=cats2)])]
        a=resumir(rs)
        self.assertEqual(a[0]["etiqueta"],"Voces");self.assertEqual(a[0]["score"],.9)
        self.assertTrue(a[1]["revisar"]);self.assertTrue(a[2]["revisar"])
    def test_ffmpeg_ausente_declara_sin_audio(self):
        estados=[]
        with patch("fase8.audio_vivo.shutil.which",return_value=None):
            self.assertEqual(list(bloques_red("http://192.0.2.1",threading.Event(),lambda:1,estados.append)),[])
        self.assertIn("FFmpeg no encontrado",estados[0])
    def test_protocolo_subproceso_general(self):
        import time
        parar=threading.Event();cola=Queue(maxsize=1);recibido=[]
        with tempfile.TemporaryDirectory() as tmp:
            child=Path(tmp)/"child.py"
            child.write_text('import json,sys\nprint(json.dumps({"estado":"listo"}),flush=True)\n'
                             'if len(sys.stdin.buffer.read(128000))==128000: print(json.dumps({"resultados":[{"clase":"Test","score":0.7}]}),flush=True)\n')
            now=time.monotonic();cola.put((1,now-4,now,self.pcm*4))
            def publicar(ep,ini,fin,rows):
                recibido.append((ep,rows));parar.set()
            clasificar_remoto(sys.executable,child,Path(tmp)/"m",cola,parar,publicar,lambda x:None)
        self.assertEqual(recibido,[(1,[{"clase":"Test","score":.7}])])
    def test_clasificacion_rechaza_scores_invalidos(self):
        with self.assertRaises(ValueError):
            resumir([NS(classifications=[NS(categories=[NS(category_name="X",score=float("nan"))])])])

if __name__=="__main__":unittest.main()
