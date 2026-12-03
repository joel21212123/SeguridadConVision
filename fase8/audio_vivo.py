"""Captura efímera de audio autorizado (PCM 16 kHz mono). Sin guardar la señal."""
from collections import deque
from queue import Empty, Full, Queue
import shutil
import subprocess
import threading
import time
from urllib.parse import urlsplit

BYTES_BLOQUE=32000


def comando_ffmpeg(exe, origen):
    protocolo=urlsplit(origen).scheme.lower()
    if protocolo not in ("rtsp","rtsps","http","https"):
        raise ValueError("Se requiere flujo de red autorizado")
    cmd=[exe,"-nostdin","-hide_banner","-loglevel","error","-rw_timeout","5000000"]
    if protocolo in ("rtsp","rtsps"):
        cmd+=["-rtsp_transport","tcp"]
    return cmd+["-i",origen,"-map","0:a:0","-vn","-ac","1","-ar","16000","-f","s16le","pipe:1"]


def enviar_bloque(q,bloque):
    try:q.put_nowait(bloque)
    except Full:
        # Pérdida de audio: romper continuidad, nunca unir muestras discontinuas.
        try:
            while True:q.get_nowait()
        except Empty:pass
        q.put_nowait(None)
        if bloque is not None:q.put_nowait(bloque)


def bloques_red(origen, parar, obtener_epoch, estado):
    """Lee una pista de audio independiente del video; reloj de recepción aproximado."""
    exe=shutil.which("ffmpeg")
    if not exe:
        estado("FFmpeg no encontrado en PATH")
        return
    while not parar.is_set():
        q=Queue(maxsize=6)
        proc=None;hilo=None
        try:
            proc=subprocess.Popen(comando_ffmpeg(exe,origen),stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,bufsize=0)
            def lector(proc=proc,q=q):
                buf=bytearray()
                try:
                    while not parar.is_set():
                        b=proc.stdout.read(BYTES_BLOQUE-len(buf))
                        if not b:break
                        buf.extend(b)
                        if len(buf)==BYTES_BLOQUE:
                            enviar_bloque(q,(obtener_epoch(),time.monotonic(),bytes(buf)))
                            buf.clear()
                except (OSError,ValueError):pass
                finally:enviar_bloque(q,None)
            hilo=threading.Thread(target=lector,daemon=True);hilo.start()
            estado("Conectando audio de camara")
            yield None
            ultimo=time.monotonic()
            while not parar.is_set():
                try:b=q.get(timeout=.25)
                except Empty:
                    if proc.poll() is not None or not hilo.is_alive():break
                    # FFmpeg tiene tiempo de lectura acotado; además evitar espera indefinida.
                    if time.monotonic()-ultimo>8:break
                    continue
                if b is None:
                    yield None
                    if proc.poll() is not None or not hilo.is_alive():break
                else:
                    ultimo=time.monotonic()
                    yield b
        except (OSError,ValueError):
            estado("Audio de camara no disponible")
        finally:
            if proc is not None:
                if proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        proc.kill();proc.wait(timeout=2)
                if proc.stdout:proc.stdout.close()
                if hilo is not None:hilo.join(timeout=1)
            estado("Audio de camara sin senal / reconectando")
        yield None
        parar.wait(5)


class VentanaAudio:
    def __init__(self):
        self.bloques=deque(maxlen=4)
        self.discontinuidad=False

    def agregar(self,bloque,ahora):
        self.discontinuidad=False
        if bloque is None:
            self.bloques.clear();self.discontinuidad=True;return None
        ep,fin,pcm=bloque
        if len(pcm)!=BYTES_BLOQUE or not 0<=ahora-fin<=3:
            self.bloques.clear();self.discontinuidad=True;return None
        if self.bloques:
            anterior=self.bloques[-1]
            # El reloj de recepción puede fluctuar. No unir saltos/reconexiones.
            if ep!=anterior[0] or not 0<fin-anterior[1]<=1.8:
                self.bloques.clear();self.discontinuidad=True
        self.bloques.append(bloque)
        if len(self.bloques)!=4:return None
        if self.bloques[-1][1]-self.bloques[0][1]<2.0:
            return None  # llegada masiva/bufferizada: no declarar sincronía
        return ep,max(0.,self.bloques[0][1]-1),fin,b"".join(x[2] for x in self.bloques)


def clasificar_remoto(python,script,modelo,q,parar, publicar, estado):
    """Aislar MediaPipe de las dependencias OpenCV/PyTorch y acotar la cola."""
    import json
    proc=None
    try:
        proc=subprocess.Popen([str(python),"-u",str(script),"--modelo",str(modelo)],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        respuestas=Queue(maxsize=2)
        def lector():
            try:
                for linea in proc.stdout:
                    try:respuestas.put_nowait(json.loads(linea))
                    except (ValueError,Full):break
            finally:
                try:respuestas.put_nowait(None)
                except Full:pass
        hilo=threading.Thread(target=lector,daemon=True);hilo.start()
        def esperar(seg):
            deadline=time.monotonic()+seg
            while not parar.is_set() and time.monotonic()<deadline:
                try:
                    item=respuestas.get(timeout=.2)
                    if item is None:return None
                    return item
                except Empty:
                    if proc.poll() is not None:return None
            return None
        estado("Cargando YAMNet")
        listo=esperar(90)
        if not listo or listo.get("estado")!="listo":
            estado("YAMNet no disponible; preparar audio general");return
        estado("YAMNet activo")
        while not parar.is_set():
            try:ep,ini,fin,pcm=q.get(timeout=.2)
            except Empty:continue
            if time.monotonic()-fin>3:continue
            proc.stdin.write(pcm);proc.stdin.flush()
            result=esperar(10)
            if not result or not isinstance(result.get("resultados"),list):
                estado("YAMNet sin respuesta");break
            publicar(ep,ini,fin,result["resultados"])
    except (OSError,ValueError,RuntimeError):
        estado("ERROR YAMNet; comprobar entorno y modelo")
    finally:
        if proc is not None:
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill();proc.wait(timeout=2)
            if proc.stdin:proc.stdin.close()
            if proc.stdout:proc.stdout.close()
