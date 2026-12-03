
"""Seguridad con Vision - Fase 1.4.
Prueba fuentes USB, RTSP, HTTP, DVR y videos locales.
Solo conecta dispositivos autorizados.
"""

import argparse
import os
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

BASE = Path(__file__).resolve().parent / "datos" / "fuentes_externas"
FOTOS = BASE / "capturas"
VIDEOS = BASE / "videos"
VENTANA = "Seguridad con Vision - Fuente externa"


def resolver_fuente(args):
    origen = (
        os.environ.get(args.source_env, "")
        if args.source_env else args.source
    )

    if not origen or not origen.strip():
        raise ValueError("Indica --source o --source-env")

    origen = origen.strip()

    if origen.isdecimal():
        return int(origen), "usb"

    protocolos = ("rtsp://", "rtsps://", "http://", "https://")

    if origen.lower().startswith(protocolos):
        return origen, "red"

    archivo = Path(origen).expanduser()

    if not archivo.is_file():
        raise FileNotFoundError(
            "No existe el archivo. Las camaras IP y DVR "
            "requieren una URL de video compatible."
        )

    return str(archivo), "archivo"


def abrir(origen, tipo, ancho, alto):
    if tipo == "usb":
        apis = (
            [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
            if os.name == "nt"
            else [cv2.CAP_ANY]
        )
    else:
        apis = [cv2.CAP_FFMPEG, cv2.CAP_ANY]

    for api in apis:
        cap = cv2.VideoCapture(origen, api)

        if cap.isOpened():
            if tipo == "usb":
                cap.set(
                    cv2.CAP_PROP_FOURCC,
                    cv2.VideoWriter_fourcc(*"MJPG")
                )
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)

            return cap

        cap.release()

    return None


def guardar_foto(frame):
    FOTOS.mkdir(parents=True, exist_ok=True)

    ruta = FOTOS / datetime.now().strftime(
        "foto_%Y%m%d_%H%M%S_%f.jpg"
    )

    if not cv2.imwrite(str(ruta), frame):
        raise OSError("No se pudo guardar la fotografia")

    print(f"[FOTO] {ruta}", flush=True)


class Grabacion:
    def __init__(self, fps=10, limite=120):
        self.fps = fps
        self.limite = limite
        self.escritor = None
        self.ruta = None
        self.inicio = None
        self.siguiente = 0.0
        self.cantidad = 0
        self.tamano = None

    @property
    def activa(self):
        return self.escritor is not None

    def iniciar(self, frame):
        VIDEOS.mkdir(parents=True, exist_ok=True)

        self.ruta = VIDEOS / datetime.now().strftime(
            "video_%Y%m%d_%H%M%S_%f.mp4"
        )

        alto, ancho = frame.shape[:2]
        self.tamano = (ancho, alto)

        self.escritor = cv2.VideoWriter(
            str(self.ruta),
            cv2.VideoWriter_fourcc(*"mp4v"),
            self.fps,
            self.tamano
        )

        if not self.escritor.isOpened():
            self.escritor.release()
            self.escritor = None
            raise OSError(
                "No se pudo crear MP4. Revisa el soporte mp4v."
            )

        self.inicio = time.monotonic()
        self.siguiente = self.inicio
        self.cantidad = 0

        print(f"[VIDEO] Grabando: {self.ruta}", flush=True)

    def escribir(self, frame):
        if not self.activa:
            return

        ahora = time.monotonic()

        if ahora - self.inicio >= self.limite:
            self.detener()
            print(
                "[VIDEO] Limite de duracion alcanzado",
                flush=True
            )
            return

        if (frame.shape[1], frame.shape[0]) != self.tamano:
            frame = cv2.resize(frame, self.tamano)

        # Muestreo temporal para evitar grabacion acelerada.
        # Se limita la repeticion por retrasos de red.
        if ahora < self.siguiente:
            return

        pendientes = min(
            5,
            int((ahora - self.siguiente) * self.fps) + 1
        )

        for _ in range(pendientes):
            self.escritor.write(frame)
            self.cantidad += 1
            self.siguiente += 1 / self.fps

    def detener(self):
        if self.escritor:
            self.escritor.release()
            self.escritor = None

            print(
                f"[VIDEO] Guardado: {self.ruta} "
                f"({self.cantidad} fotogramas)",
                flush=True
            )


def ejecutar(args):
    origen, tipo = resolver_fuente(args)

    print(
        f"[FUENTE] {tipo} | Nombre: {args.nombre}"
    )
    print(
        "[INFO] Las credenciales y URL no se muestran."
    )

    cap = abrir(
        origen, tipo, args.ancho, args.alto
    )

    if cap is None:
        raise RuntimeError(
            "No se pudo abrir la fuente. Comprueba "
            "la conexion, permisos y protocolo."
        )

    grabacion = Grabacion(
        args.fps_grabacion, args.limite
    )

    mouse = {"comando": ""}

    def manejar_mouse(evento, x, y, flags, userdata):
        if evento == cv2.EVENT_LBUTTONDOWN and 5 <= y <= 53:
            if 5 <= x < 138:
                mouse["comando"] = "s"
            elif 145 <= x < 305:
                mouse["comando"] = "r"
            elif 312 <= x < 435:
                mouse["comando"] = "q"

    cv2.namedWindow(
        VENTANA, cv2.WINDOW_NORMAL
    )
    cv2.resizeWindow(VENTANA, 800, 600)
    cv2.setMouseCallback(
        VENTANA, manejar_mouse
    )

    ultimo_bueno = time.monotonic()
    contador = 0
    inicio_metrica = time.monotonic()
    fps_medido = 0.0
    errores = 0
    ultimo_frame = None

    fps_archivo = cap.get(cv2.CAP_PROP_FPS)

    periodo_archivo = (
        1 / fps_archivo
        if tipo == "archivo" and 1 <= fps_archivo <= 120
        else 0.04
    )

    tick_archivo = time.monotonic()

    try:
        while True:
            ok, frame = cap.read()

            if ok and frame is not None:
                ultimo_frame = frame
                ultimo_bueno = time.monotonic()
                errores = 0
                contador += 1

                grabacion.escribir(frame)

                tiempo = time.monotonic() - inicio_metrica

                if tiempo >= 1:
                    fps_medido = contador / tiempo
                    inicio_metrica = time.monotonic()
                    contador = 0

            else:
                if tipo == "archivo":
                    print(
                        "[ARCHIVO] Fin del video",
                        flush=True
                    )
                    break

                errores += 1

                if errores >= 10:
                    print(
                        "[AVISO] Senal perdida. Reconectando...",
                        flush=True
                    )

                    cap.release()
                    cap = None

                    for intento in range(1, 4):
                        time.sleep(1)

                        cap = abrir(
                            origen,
                            tipo,
                            args.ancho,
                            args.alto
                        )

                        if cap is not None:
                            print(
                                "[OK] Fuente reconectada",
                                flush=True
                            )
                            break

                        print(
                            f"[AVISO] Reintento {intento}/3",
                            flush=True
                        )

                    if cap is None:
                        print(
                            "[ERROR] No se recupero la senal",
                            flush=True
                        )
                        break

                    errores = 0

                time.sleep(0.05)

            imagen_reciente = (
                ultimo_frame is not None
                and time.monotonic() - ultimo_bueno < 3
            )

            if imagen_reciente:
                vista = ultimo_frame.copy()
            else:
                vista = np.zeros(
                    (480, 640, 3),
                    dtype=np.uint8
                )

                cv2.putText(
                    vista,
                    "Sin senal de video",
                    (25, 140),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (255, 255, 255),
                    2
                )

            alto, ancho = vista.shape[:2]

            if ancho < 450 or alto < 150:
                vista = cv2.resize(
                    vista,
                    (max(ancho, 640), max(alto, 480))
                )
                alto, ancho = vista.shape[:2]

            botones = [
                (
                    5, 138, "FOTO [S]",
                    (0, 130, 0)
                ),
                (
                    145, 305,
                    "PARAR [R]" if grabacion.activa
                    else "GRABAR [R]",
                    (160, 90, 0)
                ),
                (
                    312, 435, "SALIR [Q]",
                    (0, 0, 160)
                ),
            ]

            for x1, x2, texto, color in botones:
                cv2.rectangle(
                    vista,
                    (x1, 5),
                    (x2, 53),
                    color,
                    -1
                )

                cv2.putText(
                    vista,
                    texto,
                    (x1 + 9, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.52,
                    (255, 255, 255),
                    2
                )

            cv2.putText(
                vista,
                f"FPS recibidos: {fps_medido:.1f}",
                (10, alto - 18),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            if grabacion.activa:
                cv2.putText(
                    vista,
                    "REC",
                    (ancho - 95, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2
                )

            cv2.imshow(VENTANA, vista)

            tecla = cv2.waitKeyEx(
                1 if tipo == "archivo" else 30
            )

            accion = (
                "q" if tecla == 27
                else chr(tecla).lower()
                if 0 <= tecla < 256
                else ""
            )

            if mouse["comando"]:
                accion = mouse["comando"]
                mouse["comando"] = ""

            if accion == "s":
                if ultimo_frame is not None:
                    guardar_foto(ultimo_frame)
                else:
                    print("[AVISO] No hay imagen")

            elif accion == "r":
                if grabacion.activa:
                    grabacion.detener()
                elif ultimo_frame is not None:
                    grabacion.iniciar(ultimo_frame)
                else:
                    print("[AVISO] No hay imagen")

            elif (
                accion == "q"
                or cv2.getWindowProperty(
                    VENTANA,
                    cv2.WND_PROP_VISIBLE
                ) < 1
            ):
                break

            if tipo == "archivo":
                tick_archivo += periodo_archivo

                retraso = (
                    tick_archivo - time.monotonic()
                )

                if retraso > 0:
                    time.sleep(min(retraso, 0.2))

    finally:
        grabacion.detener()

        if cap is not None:
            cap.release()

        cv2.destroyAllWindows()
        print(
            "[OK] Fuente liberada",
            flush=True
        )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Probar webcams, RTSP, HTTP, DVR, "
            "capturadoras USB y MP4"
        )
    )

    fuentes = parser.add_mutually_exclusive_group(
        required=True
    )

    fuentes.add_argument(
        "--source",
        help="0, 1, URL de video o ruta MP4"
    )

    fuentes.add_argument(
        "--source-env",
        help="Variable de entorno con URL privada"
    )

    parser.add_argument(
        "--nombre",
        default="camara_prueba"
    )

    parser.add_argument(
        "--ancho",
        type=int,
        default=640
    )

    parser.add_argument(
        "--alto",
        type=int,
        default=480
    )

    parser.add_argument(
        "--fps-grabacion",
        type=int,
        default=10
    )

    parser.add_argument(
        "--limite",
        type=int,
        default=120
    )

    args = parser.parse_args()

    if not (
        1 <= args.fps_grabacion <= 60
        and 1 <= args.limite <= 3600
    ):
        parser.error(
            "fps-grabacion: 1..60; limite: 1..3600"
        )

    ejecutar(args)


if __name__ == "__main__":
    main()
