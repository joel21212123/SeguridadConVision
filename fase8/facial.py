"""Verificación facial voluntaria 1:1 y detección anónima local.
Sin búsqueda de identidad, base de desconocidos, listas de vigilancia o eventos.
"""
from pathlib import Path
import argparse
import base64
import getpass
import hashlib
import json
import math
import os
import secrets
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
DATOS = ROOT / "datos"
MODELOS = DATOS / "modelos" / "facial"
BOVEDA = DATOS / "facial" / "perfiles.enc"
PESOS = {
    "face_detection_yunet_2023mar.onnx": ("face_detection_yunet", "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    "face_recognition_sface_2021dec.onnx": ("face_recognition_sface", "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"),
}
UMBRAL = .50  # provisional: no calibrado en las cámaras del proyecto
AAD = b"scv-facial-v1"
MAX_BOVEDA = 2_000_000

def verificar_peso(path, sha):
    if not path.is_file() or path.stat().st_size > 50_000_000:
        raise ValueError("Peso ausente o de tamaño inválido")
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError("SHA-256 de peso no coincide")
    return str(path)

def descargar():
    MODELOS.mkdir(parents=True, exist_ok=True)
    for nombre, (carpeta, sha) in PESOS.items():
        destino = MODELOS / nombre
        if destino.exists():
            verificar_peso(destino, sha)
            print("Peso verificado:", nombre)
            continue
        url = f"https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/{carpeta}/{nombre}"
        tmp = destino.with_suffix(".part")
        try:
            with urllib.request.urlopen(url, timeout=60) as r, tmp.open("wb") as f:
                total = 0
                while True:
                    b = r.read(1024 * 1024)
                    if not b: break
                    total += len(b)
                    if total > 50_000_000: raise ValueError("Descarga demasiado grande")
                    f.write(b)
            verificar_peso(tmp, sha)
            os.replace(tmp, destino)
            print("Peso verificado:", nombre)
        finally:
            tmp.unlink(missing_ok=True)

def normalizar(vector):
    import numpy as np
    v = np.asarray(vector, dtype=np.float32).reshape(-1)
    if v.shape != (128,) or not np.isfinite(v).all():
        raise ValueError("Rasgo facial inválido")
    n = float(np.linalg.norm(v))
    if not math.isfinite(n) or n < 1e-8: raise ValueError("Rasgo vacío")
    return v / n

def score_1a1(vector, muestras):
    import numpy as np
    if not 3 <= len(muestras) <= 8: raise ValueError("Se necesitan 3 a 8 referencias")
    v = normalizar(vector)
    # Mediana: una sola referencia no puede decidir la coincidencia.
    return float(np.median([np.dot(v, normalizar(m)) for m in muestras]))

def referencias_validas(muestras):
    if not 3 <= len(muestras) <= 8: raise ValueError("Se necesitan 3 a 8 referencias")
    import numpy as np
    vecs = [normalizar(v) for v in muestras]
    if any(float(np.dot(a,b)) < UMBRAL for i,a in enumerate(vecs) for b in vecs[i+1:]):
        raise ValueError("Referencias inconsistentes; repetir captura")
    return [v.tolist() for v in vecs]

def _clave(password, salt):
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    if not isinstance(password, str) or len(password) < 12: raise ValueError("Frase mínima de 12 caracteres")
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode("utf-8"))

def _cod(b): return base64.b64encode(b).decode("ascii")
def _dec(s): return base64.b64decode(s, validate=True)

def validar_perfiles(data):
    if not isinstance(data, dict) or len(data) > 200: raise ValueError("Bóveda inválida")
    for alias, muestras in data.items():
        validar_alias(alias)
        referencias_validas(muestras)
    return data

def validar_alias(alias):
    if not isinstance(alias, str) or not 1 <= len(alias) <= 32 or not all(c.isalnum() or c in "-_" for c in alias):
        raise ValueError("Alias: 1–32 letras, números, guion o subrayado")
    return alias

def leer_boveda(path, password):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not path.is_file() or path.stat().st_size > MAX_BOVEDA: raise ValueError("Bóveda ausente o inválida")
    try:
        e = json.loads(path.read_text(encoding="utf8"))
        if e["v"] != 1: raise ValueError()
        salt, nonce = _dec(e["salt"]), _dec(e["nonce"])
        if len(salt) != 16 or len(nonce) != 12: raise ValueError()
        raw = AESGCM(_clave(password, salt)).decrypt(nonce, _dec(e["cipher"]), AAD)
        return validar_perfiles(json.loads(raw))
    except Exception as exc:
        raise ValueError("No se pudo abrir la bóveda (clave o integridad)") from exc

def escribir_boveda(path, password, data):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    validar_perfiles(data)
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    raw = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
    e = {"v":1,"salt":_cod(salt),"nonce":_cod(nonce),"cipher":_cod(AESGCM(_clave(password,salt)).encrypt(nonce,raw,AAD))}
    payload = json.dumps(e, separators=(",",":")).encode()
    if len(payload) > MAX_BOVEDA: raise ValueError("Bóveda demasiado grande")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".scv-", suffix=".tmp")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(payload);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

class Detector:
    def __init__(self, reconocer=False):
        import cv2
        self.cv = cv2
        name = "face_detection_yunet_2023mar.onnx"
        self.detector = cv2.FaceDetectorYN.create(verificar_peso(MODELOS/name,PESOS[name][1]), "", (320,320), .85, .3, 100)
        self.rec = None
        if reconocer:
            name = "face_recognition_sface_2021dec.onnx"
            self.rec = cv2.FaceRecognizerSF.create(verificar_peso(MODELOS/name,PESOS[name][1]), "")
    def detectar(self, frame):
        cv = self.cv
        if frame is None or frame.ndim != 3 or frame.shape[2] != 3: raise ValueError("Imagen inválida")
        h,w = frame.shape[:2]
        if min(h,w) < 40: return frame, []
        escala = min(1.,640/max(h,w))
        small = cv.resize(frame,(max(1,round(w*escala)),max(1,round(h*escala))),interpolation=cv.INTER_AREA) if escala < 1 else frame
        if min(small.shape[:2]) < 40: return small,[]
        self.detector.setInputSize((small.shape[1],small.shape[0]))
        _, faces = self.detector.detect(small)
        return small, [] if faces is None else list(faces)
    def contar(self, frame):
        _, faces = self.detectar(frame)
        return len(faces)
    def rasgo(self, frame):
        small, faces = self.detectar(frame)
        if len(faces) != 1: raise ValueError("Debe haber exactamente un rostro")
        face = faces[0]
        x,y,w,h=map(float,face[:4])
        if min(w,h)<80 or x<0 or y<0 or x+w>small.shape[1] or y+h>small.shape[0]:
            raise ValueError("Rostro pequeño o incompleto; acercarse")
        crop=small[int(y):int(y+h),int(x):int(x+w)]
        if self.cv.Laplacian(self.cv.cvtColor(crop,self.cv.COLOR_BGR2GRAY),self.cv.CV_64F).var()<35:
            raise ValueError("Imagen desenfocada; repetir")
        if self.rec is None: raise ValueError("Reconocedor no cargado")
        return normalizar(self.rec.feature(self.rec.alignCrop(small,face)))

def recortar(frame, zona):
    h,w=frame.shape[:2]
    x,y,x2,y2=zona
    return frame[round(y*h):round(y2*h),round(x*w):round(x2*w)]

def configuracion_valida(activado, zona, autorizado, archivo):
    if activado and (not zona or not autorizado or archivo):
        raise ValueError("Detección facial requiere cámara privada en vivo, zona y consentimiento")
    if not activado and (zona or autorizado):
        raise ValueError("Opciones faciales requieren --facial")

def estado_facial(activo, resultado, epoch, ahora, video):
    if not activo: return {"estado":"desactivado","rostros":None}
    if not video: return {"estado":"sin señal","rostros":None}
    if resultado.get("error"): return {"estado":"no disponible","rostros":None}
    if resultado.get("epoch") != epoch or not 0 <= ahora-resultado.get("recibido",-1e9) <= 2.5:
        return {"estado":"sin análisis reciente","rostros":None}
    return {"estado":"detección anónima","rostros":resultado["rostros"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="accion",required=True)
    sub.add_parser("descargar")
    sub.add_parser("listar")
    r=sub.add_parser("revocar");r.add_argument("alias")
    for accion in ("registrar","verificar"):
        s=sub.add_parser(accion);s.add_argument("alias");s.add_argument("fotos",nargs="+" if accion=="registrar" else 1,type=Path)
    live=sub.add_parser("verificar-camara");live.add_argument("alias");live.add_argument("--source",type=int,choices=range(10),default=0)
    a=p.parse_args()
    if a.accion=="descargar": descargar();return 0
    if a.accion in ("registrar","verificar","verificar-camara"):
        if input("Solo persona adulta presente y voluntaria; sin decisión de acceso. Escribe CONSENTIMIENTO: ").strip()!="CONSENTIMIENTO":
            print("Cancelado.");return 1
    password=getpass.getpass("Frase de la bóveda (mín. 12 caracteres): ")
    data=leer_boveda(BOVEDA,password) if BOVEDA.exists() else {}
    if a.accion=="listar":
        for alias in sorted(data):print(alias)
        print("Perfiles:",len(data));return 0
    alias=validar_alias(a.alias)
    if a.accion=="revocar":
        if alias not in data:raise ValueError("Alias inexistente")
        if input("Escribe REVOCAR para eliminar la referencia local: ").strip()!="REVOCAR":return 1
        del data[alias];escribir_boveda(BOVEDA,password,data);print("Referencia eliminada.");return 0
    if a.accion=="registrar" and alias in data:raise ValueError("Alias existente; revocar antes de volver a registrar")
    if a.accion in ("verificar","verificar-camara") and alias not in data:raise ValueError("Alias inexistente")
    if a.accion=="registrar" and not 3<=len(a.fotos)<=8:raise ValueError("Indica 3 a 8 fotos distintas")
    det=Detector(reconocer=True)
    def cargar(path):
        if not path.is_file() or path.stat().st_size>20_000_000:raise ValueError("Foto ausente o demasiado grande")
        import numpy as np
        return det.cv.imdecode(np.frombuffer(path.read_bytes(),dtype=np.uint8),det.cv.IMREAD_COLOR)
    if a.accion=="registrar":
        if len({hashlib.sha256(p.read_bytes()).digest() for p in a.fotos if p.is_file() and p.stat().st_size<=20_000_000})!=len(a.fotos):raise ValueError("Fotos duplicadas o inválidas")
        if not BOVEDA.exists() and password!=getpass.getpass("Repite la frase: "):raise ValueError("Frases diferentes")
        data[alias]=referencias_validas([det.rasgo(cargar(p)) for p in a.fotos])
        escribir_boveda(BOVEDA,password,data);print("Perfil cifrado guardado; no se copiaron fotos.")
    else:
        if a.accion=="verificar-camara":
            cv=det.cv;cap=cv.VideoCapture(a.source);inicio=time.monotonic();vector=None
            try:
                if not cap.isOpened():raise ValueError("Cámara local no disponible")
                print("Colócate a solas frente a la cámara. ESPACIO para verificar; Q/Esc para salir (30 s).")
                while time.monotonic()-inicio<30:
                    ok,frame=cap.read()
                    if not ok or frame is None:raise ValueError("Sin cuadro de cámara")
                    cv.imshow("SCV - Verificacion facial voluntaria",frame)
                    tecla=cv.waitKey(20) & 255
                    if tecla in (27,ord("q")):return 1
                    if tecla==32:
                        vector=det.rasgo(frame);break
                if vector is None:raise ValueError("Tiempo de verificación agotado")
            finally:
                cap.release();cv.destroyAllWindows()
        else:vector=det.rasgo(cargar(a.fotos[0]))
        score=score_1a1(vector,data[alias])
        print("Coincidencia candidata" if score>=UMBRAL else "Sin coincidencia suficiente", f"| similitud {score:.3f} | umbral provisional {UMBRAL:.2f}")
        print("No verifica presencia real ni identidad legal. No activa alertas ni acceso.")
    return 0

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,OSError,ImportError) as exc: print("No completado:",str(exc));raise SystemExit(1)
