
"""
SEGURIDAD CON VISION - FASE 2.2
Android + deteccion hibrida YOLO11s / YOLOE.

Una sola ventana:
- Video recibido desde Flutter
- Deteccion de personas y objetos comunes
- Reconocimiento de categorias adicionales
- Fotografias originales y con IA
- Grabacion MP4 mediante el servidor original

S = Guardar evidencia
Q / ESC = Salir
"""

import argparse
import threading
import time
from http.server import ThreadingHTTPServer

import cv2
import numpy as np
import torch
from ultralytics import YOLO, YOLOE

import servidor_celular as base
from fase_02_deteccion import (
    dibujar_detecciones,
    guardar,
)


# YOLO11s detecta personas, teclados, mouse,
# celulares y otros objetos de COCO.
#
# YOLOE analiza categorias adicionales.
CLASES_ABIERTAS = [
    "wardrobe",
    "cabinet",
    "door",
    "headphones",
    "bookshelf",
    "window",
]


def ejecutar():
    parser = argparse.ArgumentParser(
        description=(
            "Seguridad con Vision - "
            "Android y deteccion hibrida"
        )
    )

    parser.add_argument(
        "--modelo-general",
        default="yolo11s.pt"
    )

    parser.add_argument(
        "--modelo",
        default="yoloe-26s-seg.pt"
    )

    parser.add_argument(
        "--conf-general",
        type=float,
        default=0.50
    )

    parser.add_argument(
        "--conf",
        type=float,
        default=0.40
    )

    parser.add_argument(
        "--imgsz",
        type=int,
        default=640
    )

    parser.add_argument(
        "--solo-comun",
        action="store_true",
        help="Ejecuta solo YOLO11s"
    )

    args = parser.parse_args()

    if not 0 < args.conf <= 1:
        parser.error(
            "La confianza de YOLOE debe "
            "estar entre 0 y 1"
        )

    if not 0 < args.conf_general <= 1:
        parser.error(
            "La confianza general debe "
            "estar entre 0 y 1"
        )

    if args.imgsz <= 0 or args.imgsz % 32:
        parser.error(
            "--imgsz debe ser multiplo de 32"
        )

    dispositivo = (
        0 if torch.cuda.is_available()
        else "cpu"
    )

    print("=" * 55)
    print(
        "SEGURIDAD CON VISION - "
        "ANDROID + IA HIBRIDA"
    )
    print("=" * 55)

    print("[IA] Dispositivo:", dispositivo)
    print(
        "[IA] Modelo general:",
        args.modelo_general
    )

    modelo_comun = YOLO(
        args.modelo_general
    )

    modelo_extra = None

    if not args.solo_comun:
        print(
            "[IA] Modelo adicional:",
            args.modelo
        )

        modelo_extra = YOLOE(
            args.modelo
        )

        modelo_extra.set_classes(
            CLASES_ABIERTAS
        )

    print("[OK] Modelos configurados")

    # Reutilizar el receptor original de Android.
    # No modificar servidor_celular.py.
    try:
        servidor = ThreadingHTTPServer(
            ("0.0.0.0", base.PUERTO),
            base.Receptor
        )

    except OSError as error:
        print(
            "[ERROR] Puerto no disponible:",
            error
        )
        print(
            "Cierra el servidor anterior "
            "y vuelve a intentarlo."
        )
        return

    servidor.daemon_threads = True

    hilo = threading.Thread(
        target=servidor.serve_forever,
        daemon=True
    )

    hilo.start()

    print("[OK] Servidor Android iniciado")
    print("[PUERTO]", base.PUERTO)
    print("[CLAVE DE CONEXION]", base.CLAVE)
    print("[INFO] Esperando video del celular...")
    print("[CONTROLES] S = FOTO | Q = SALIR")

    titulo = (
        "Seguridad con Vision - Android + IA"
    )

    accion = {"valor": ""}
    fps_ia = 0.0
    ultimo_original = None
    ultima_deteccion = None

    try:
        cv2.namedWindow(
            titulo,
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            titulo,
            800,
            600
        )

        def mouse(evento, x, y, flags, datos):
            if evento != cv2.EVENT_LBUTTONDOWN:
                return

            if 5 <= y <= 46:
                if 5 <= x < 130:
                    accion["valor"] = "s"

                elif 145 <= x < 260:
                    accion["valor"] = "q"

        cv2.setMouseCallback(
            titulo,
            mouse
        )

        while True:
            base.sesion.revisar_timeout()

            frame, grabando, fotogramas = (
                base.sesion.vista()
            )

            personas = 0
            objetos = 0

            if frame is None:
                vista = np.zeros(
                    (480, 640, 3),
                    dtype=np.uint8
                )

                cv2.putText(
                    vista,
                    "Esperando video del celular...",
                    (15, 150),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

                ultimo_original = None
                ultima_deteccion = None
                fps_ia = 0.0

            else:
                inicio = time.perf_counter()

                ultimo_original = frame.copy()

                # MODELO 1:
                # Personas y objetos cotidianos.
                resultado_comun = modelo_comun.predict(
                    source=frame,
                    conf=args.conf_general,
                    imgsz=args.imgsz,
                    device=dispositivo,
                    verbose=False
                )[0]

                vista = resultado_comun.plot()

                if resultado_comun.boxes is not None:
                    clases = (
                        resultado_comun.boxes.cls
                        .int()
                        .tolist()
                    )

                    personas = sum(
                        clase == 0
                        for clase in clases
                    )

                    objetos = (
                        len(clases) - personas
                    )

                # MODELO 2:
                # Roperos, puertas y otros objetos.
                if modelo_extra is not None:
                    resultado_extra = modelo_extra.predict(
                        source=frame,
                        conf=args.conf,
                        imgsz=args.imgsz,
                        device=dispositivo,
                        verbose=False
                    )[0]

                    cantidad_extra, _, _ = (
                        dibujar_detecciones(
                            vista,
                            resultado_extra,
                            CLASES_ABIERTAS
                        )
                    )

                    objetos += cantidad_extra

                duracion = max(
                    time.perf_counter() - inicio,
                    0.000001
                )

                fps_actual = 1.0 / duracion

                fps_ia = (
                    fps_actual
                    if fps_ia == 0
                    else 0.8 * fps_ia
                    + 0.2 * fps_actual
                )

            # PANEL SUPERIOR
            cv2.rectangle(
                vista,
                (0, 0),
                (vista.shape[1], 90),
                (30, 30, 30),
                -1
            )

            cv2.rectangle(
                vista,
                (5, 5),
                (130, 45),
                (0, 120, 0),
                -1
            )

            cv2.rectangle(
                vista,
                (145, 5),
                (260, 45),
                (0, 0, 180),
                -1
            )

            cv2.putText(
                vista,
                "FOTO [S]",
                (15, 31),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

            cv2.putText(
                vista,
                "SALIR [Q]",
                (155, 31),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

            resumen = (
                f"PERSONAS: {personas} | "
                f"OTROS: {objetos} | "
                f"FPS IA: {fps_ia:.1f}"
            )

            cv2.putText(
                vista,
                resumen,
                (10, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.53,
                (255, 255, 255),
                2
            )

            if grabando:
                cv2.putText(
                    vista,
                    f"REC - {fotogramas} frames",
                    (10, vista.shape[0] - 15),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 0, 255),
                    2
                )

            if ultimo_original is not None:
                ultima_deteccion = vista.copy()

            # UNA SOLA VENTANA
            cv2.imshow(titulo, vista)

            tecla = cv2.waitKey(1) & 0xFF

            comando = (
                chr(tecla).lower()
                if 0 <= tecla <= 255
                else ""
            )

            if tecla == 27:
                comando = "q"

            if accion["valor"]:
                comando = accion["valor"]
                accion["valor"] = ""

            if comando == "s":
                if (
                    ultimo_original is not None
                    and ultima_deteccion is not None
                ):
                    guardar(
                        ultimo_original,
                        ultima_deteccion
                    )

                else:
                    print(
                        "[AVISO] No hay imagen "
                        "para guardar"
                    )

            if comando == "q":
                break

            if cv2.getWindowProperty(
                titulo,
                cv2.WND_PROP_VISIBLE
            ) < 1:
                break

    except KeyboardInterrupt:
        print("[INFO] Interrumpido por usuario")

    finally:
        # Finalizar MP4 mediante el servidor original.
        base.sesion.detener()

        cv2.destroyAllWindows()

        servidor.shutdown()
        servidor.server_close()

        print(
            "[OK] Servidor Android + IA detenido"
        )


if __name__ == "__main__":
    ejecutar()
