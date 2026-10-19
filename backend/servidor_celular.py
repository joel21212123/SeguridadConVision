
"""Seguridad con Vision - Fase 1.3: video con guardado automatico."""

import json
import secrets
import struct
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np

PUERTO = 8765
FPS = 5.0
MAX_SEGUNDOS = 120
CLAVE = secrets.token_hex(16)

BASE = Path(__file__).resolve().parent / "datos"
FOTOS = BASE / "capturas_celular"
VIDEOS = BASE / "videos_celular"

FOTOS.mkdir(parents=True, exist_ok=True)
VIDEOS.mkdir(parents=True, exist_ok=True)


def plano_numpy(bytes_plano, ancho, alto, fila, pixel):
    minimo = (alto - 1) * fila + (ancho - 1) * pixel + 1

    if min(ancho, alto, fila, pixel) < 1 or len(bytes_plano) < minimo:
        raise ValueError("Plano YUV incompleto")

    return np.ndarray(
        (alto, ancho),
        dtype=np.uint8,
        buffer=bytes_plano,
        strides=(fila, pixel)
    ).copy()


def convertir_frame(contenido):
    if len(contenido) < 5:
        raise ValueError("Fotograma vacio")

    largo = struct.unpack(">I", contenido[:4])[0]

    if largo < 2 or largo > 2000 or 4 + largo >= len(contenido):
        raise ValueError("Cabecera de fotograma invalida")

    meta = json.loads(contenido[4:4 + largo])

    ancho = int(meta["width"])
    alto = int(meta["height"])

    if not (16 <= ancho <= 1920 and 16 <= alto <= 1080):
        raise ValueError("Resolucion no admitida")

    if ancho % 2 or alto % 2:
        raise ValueError("YUV necesita dimensiones pares")

    planos = meta["planes"]
    cursor = 4 + largo
    datos = []

    for info in planos:
        n = int(info["length"])

        if n <= 0 or cursor + n > len(contenido):
            raise ValueError("Plano incompleto")

        datos.append(
            memoryview(contenido)[cursor:cursor + n]
        )
        cursor += n

    if cursor != len(contenido):
        raise ValueError("Datos extra en fotograma")

    if len(planos) == 3:
        canales = []

        for i, info in enumerate(planos):
            w, h = (
                (ancho, alto) if i == 0
                else (ancho // 2, alto // 2)
            )

            canales.append(
                plano_numpy(
                    datos[i],
                    w,
                    h,
                    int(info["rowStride"]),
                    int(info["pixelStride"])
                )
            )

        yuv = np.concatenate(
            [c.ravel() for c in canales]
        ).reshape((alto * 3 // 2, ancho))

        imagen = cv2.cvtColor(
            yuv, cv2.COLOR_YUV2BGR_I420
        )

    elif len(planos) == 1:
        # Compatibilidad con dispositivos que envian NV21.
        cantidad = ancho * alto * 3 // 2

        if len(datos[0]) < cantidad:
            raise ValueError("Fotograma NV21 incompleto")

        yuv = np.frombuffer(
            datos[0], np.uint8, count=cantidad
        ).reshape((alto * 3 // 2, ancho))

        imagen = cv2.cvtColor(
            yuv, cv2.COLOR_YUV2BGR_NV21
        )

    else:
        raise ValueError("Formato YUV no compatible")

    angulo = int(meta.get("rotation", 0))

    giros = {
        90: cv2.ROTATE_90_CLOCKWISE,
        180: cv2.ROTATE_180,
        270: cv2.ROTATE_90_COUNTERCLOCKWISE,
    }

    if angulo in giros:
        imagen = cv2.rotate(imagen, giros[angulo])

    if meta.get("front", False):
        imagen = cv2.flip(imagen, 1)

    return imagen


def guardar_foto(imagen):
    nombre = datetime.now().strftime(
        "celular_%Y%m%d_%H%M%S_%f.jpg"
    )

    ruta = FOTOS / nombre

    if not cv2.imwrite(str(ruta), imagen):
        raise OSError("No se pudo guardar JPG")

    print("[FOTO]", ruta, flush=True)
    return nombre


class Sesion:
    def __init__(self):
        self.lock = threading.Lock()
        self.frame = None
        self.ultimo = 0.0
        self.recibidos = 0
        self.grabando = False
        self.escritor = None
        self.ruta = None
        self.tamano = None
        self.inicio = 0.0
        self.fotogramas = 0
        self.ultimo_archivo = None

    def iniciar(self):
        with self.lock:
            if self.grabando:
                return False

            self.grabando = True
            self.inicio = time.monotonic()
            self.ultimo = 0.0
            self.frame = None
            self.fotogramas = 0
            self.escritor = None
            self.ruta = None
            self.tamano = None
            self.ultimo_archivo = None

            print(
                "[VIDEO] Grabacion iniciada desde Android",
                flush=True
            )
            return True

    def recibir(self, imagen):
        with self.lock:
            self.frame = imagen
            self.ultimo = time.monotonic()
            self.recibidos += 1

            if not self.grabando:
                return

            if self.escritor is None:
                alto, ancho = imagen.shape[:2]

                nombre = datetime.now().strftime(
                    "video_%Y%m%d_%H%M%S_%f.mp4"
                )

                ruta = VIDEOS / nombre

                escritor = cv2.VideoWriter(
                    str(ruta),
                    cv2.VideoWriter_fourcc(*"mp4v"),
                    FPS,
                    (ancho, alto)
                )

                if not escritor.isOpened():
                    escritor.release()
                    self.grabando = False
                    raise OSError(
                        "No se pudo crear el video MP4"
                    )

                self.escritor = escritor
                self.ruta = ruta
                self.tamano = (ancho, alto)

                print("[VIDEO] Grabando:", ruta, flush=True)

            if (imagen.shape[1], imagen.shape[0]) != self.tamano:
                imagen = cv2.resize(imagen, self.tamano)

            self.escritor.write(imagen)
            self.fotogramas += 1

    def _finalizar(self, motivo):
        self.grabando = False

        if self.escritor is not None:
            # Cierra y finaliza el archivo MP4.
            self.escritor.release()
            self.escritor = None

        if (
            self.ruta is not None
            and self.ruta.exists()
            and self.fotogramas > 0
        ):
            self.ultimo_archivo = {
                "guardado": True,
                "archivo": self.ruta.name,
                "fotogramas": self.fotogramas,
                "bytes": self.ruta.stat().st_size,
                "motivo": motivo,
            }

            print(
                "[VIDEO] MP4 GUARDADO:",
                self.ruta,
                flush=True
            )

        else:
            self.ultimo_archivo = {
                "guardado": False,
                "error": "No llegaron fotogramas para crear el video",
                "motivo": motivo,
            }

            print(
                "[VIDEO] No se recibieron fotogramas",
                flush=True
            )

        self.ruta = None
        self.tamano = None

        return self.ultimo_archivo

    def detener(self):
        with self.lock:
            if self.grabando:
                return self._finalizar(
                    "Detenido desde Android"
                )

            return self.ultimo_archivo or {
                "guardado": False,
                "error": "No hay grabacion activa"
            }

    def revisar_timeout(self):
        with self.lock:
            if not self.grabando:
                return

            ahora = time.monotonic()

            sin_video = (
                ahora - self.ultimo > 12
                if self.ultimo
                else ahora - self.inicio > 15
            )

            if (
                ahora - self.inicio >= MAX_SEGUNDOS
                or sin_video
            ):
                self._finalizar(
                    "Limite de tiempo o desconexion"
                )

    def vista(self):
        with self.lock:
            nuevo = (
                self.frame is not None
                and time.monotonic() - self.ultimo < 3
            )

            imagen = self.frame.copy() if nuevo else None

            return imagen, self.grabando, self.fotogramas


sesion = Sesion()


class Receptor(BaseHTTPRequestHandler):
    def log_message(self, formato, *args):
        if self.path != "/frame":
            super().log_message(formato, *args)

    def responder(self, codigo, respuesta):
        cuerpo = json.dumps(respuesta).encode("utf-8")

        self.send_response(codigo)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if self.path != "/health":
            self.responder(
                404, {"error": "Ruta desconocida"}
            )
            return

        self.responder(200, {"estado": "activo"})

    def do_POST(self):
        rutas = (
            "/start",
            "/stop",
            "/frame",
            "/captura",
            "/snapshot"
        )

        if self.path not in rutas:
            self.responder(
                404, {"error": "Ruta desconocida"}
            )
            return

        if self.headers.get("X-Camera-Key") != CLAVE:
            self.responder(
                401, {"error": "Clave incorrecta"}
            )
            return

        try:
            if self.path == "/start":
                ok = sesion.iniciar()

                self.responder(
                    200 if ok else 409,
                    {
                        "grabando": ok,
                        "mensaje": (
                            "Iniciada" if ok
                            else "Ya esta grabando"
                        )
                    }
                )
                return

            if self.path == "/stop":
                respuesta = sesion.detener()

                self.responder(
                    200 if respuesta["guardado"] else 409,
                    respuesta
                )
                return

            if self.path == "/snapshot":
                imagen, _, _ = sesion.vista()

                if imagen is None:
                    self.responder(
                        409,
                        {"error": "No hay fotograma reciente"}
                    )
                else:
                    self.responder(
                        200,
                        {"archivo": guardar_foto(imagen)}
                    )
                return

            tamano = int(
                self.headers.get("Content-Length", "0")
            )

            if not (1 <= tamano <= 5_000_000):
                self.responder(
                    413, {"error": "Tamano de imagen invalido"}
                )
                return

            contenido = self.rfile.read(tamano)

            if len(contenido) != tamano:
                raise ValueError("Envio incompleto")

            if self.path == "/captura":
                imagen = cv2.imdecode(
                    np.frombuffer(contenido, np.uint8),
                    cv2.IMREAD_COLOR
                )

                if imagen is None:
                    raise ValueError("JPEG invalido")

                self.responder(
                    200,
                    {"archivo": guardar_foto(imagen)}
                )
                return

            imagen = convertir_frame(contenido)
            sesion.recibir(imagen)

            self.responder(
                200, {"recibido": True}
            )

        except (ValueError, TypeError, KeyError) as error:
            self.responder(
                400, {"error": str(error)}
            )

        except Exception as error:
            print("[ERROR]", error, flush=True)
            self.responder(
                500, {"error": str(error)}
            )


def ejecutar():
    servidor = ThreadingHTTPServer(
        ("0.0.0.0", PUERTO), Receptor
    )

    hilo = threading.Thread(
        target=servidor.serve_forever,
        daemon=True
    )
    hilo.start()

    print("Servidor de camaras en puerto", PUERTO)
    print("CLAVE DE CONEXION:", CLAVE)
    print("El video se guardara al detener desde Android.")

    titulo = "Seguridad con Vision - Video del Android"
    accion = {"valor": ""}

    def mouse(evento, x, y, flags, datos):
        if (
            evento == cv2.EVENT_LBUTTONDOWN
            and 5 <= y <= 50
        ):
            if 5 <= x < 130:
                accion["valor"] = "s"
            elif 145 <= x < 260:
                accion["valor"] = "q"

    cv2.namedWindow(titulo, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(titulo, 720, 540)
    cv2.setMouseCallback(titulo, mouse)

    try:
        while True:
            sesion.revisar_timeout()

            imagen, grabando, cantidad = sesion.vista()

            if imagen is None:
                imagen = np.zeros(
                    (480, 640, 3), np.uint8
                )

                cv2.putText(
                    imagen,
                    "Esperando video del celular...",
                    (15, 150),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

            vista = imagen.copy()

            cv2.rectangle(
                vista, (5, 5), (130, 50),
                (0, 120, 0), -1
            )
            cv2.rectangle(
                vista, (145, 5), (260, 50),
                (0, 0, 180), -1
            )

            cv2.putText(
                vista, "FOTO [S]", (14, 34),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, (255, 255, 255), 2
            )

            cv2.putText(
                vista, "SALIR [Q]", (151, 34),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, (255, 255, 255), 2
            )

            if grabando:
                cv2.putText(
                    vista,
                    f"REC - {cantidad} frames",
                    (10, imagen.shape[0] - 15),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 0, 255), 2
                )

            cv2.imshow(titulo, vista)

            tecla = cv2.waitKeyEx(30)
            comando = (
                chr(tecla).lower()
                if 0 <= tecla <= 255 else ""
            )

            if tecla == 27:
                comando = "q"

            if accion["valor"]:
                comando = accion["valor"]
                accion["valor"] = ""

            if comando == "s":
                frame, _, _ = sesion.vista()

                if frame is not None:
                    guardar_foto(frame)

            if (
                comando == "q"
                or cv2.getWindowProperty(
                    titulo, cv2.WND_PROP_VISIBLE
                ) < 1
            ):
                break

    finally:
        # Tambien guarda al cerrar el servidor.
        sesion.detener()
        cv2.destroyAllWindows()
        servidor.shutdown()
        servidor.server_close()

        print("Servidor finalizado")


if __name__ == "__main__":
    ejecutar()
