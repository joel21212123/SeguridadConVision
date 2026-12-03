
"""Fase 1: Captura de camara con controles de teclado y mouse."""

import argparse
import msvcrt
from datetime import datetime
from pathlib import Path

import cv2

from camara import abrir_camara, cerrar_ventanas


CARPETA = Path(__file__).resolve().parent / "datos" / "capturas"
VENTANA = "Seguridad con Vision - Fase 1"


def guardar_foto(frame):
    CARPETA.mkdir(parents=True, exist_ok=True)

    nombre = datetime.now().strftime("foto_%Y%m%d_%H%M%S_%f.jpg")
    ruta = CARPETA / nombre

    if cv2.imwrite(str(ruta), frame):
        print(f"[OK] Fotografia guardada: {ruta}", flush=True)
    else:
        print("[ERROR] No se pudo guardar la foto.", flush=True)


def ejecutar(origen):
    camara = abrir_camara(origen)
    accion = {"comando": ""}

    def manejar_mouse(evento, x, y, flags, datos):
        if evento == cv2.EVENT_LBUTTONDOWN:
            if 50 <= y <= 95:
                if 10 <= x <= 190:
                    accion["comando"] = "s"
                elif 205 <= x <= 355:
                    accion["comando"] = "q"

    cv2.namedWindow(VENTANA, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(VENTANA, manejar_mouse)

    print("\n=== SEGURIDAD CON VISION ===")
    print("S = Guardar fotografia")
    print("Q = Cerrar camara")
    print("Tambien puedes usar los botones de la ventana.\n")

    try:
        while True:
            correcto, frame = camara.read()

            if not correcto:
                print("[ERROR] No se pudo recibir video.")
                break

            vista = frame.copy()
            alto, ancho = vista.shape[:2]

            cv2.putText(
                vista,
                f"Seguridad con Vision | {ancho}x{alto}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 0),
                2
            )

            # Boton guardar
            cv2.rectangle(
                vista, (10, 50), (190, 95),
                (0, 130, 0), -1
            )
            cv2.putText(
                vista, "GUARDAR [S]", (20, 79),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55, (255, 255, 255), 2
            )

            # Boton salir
            cv2.rectangle(
                vista, (205, 50), (355, 95),
                (0, 0, 180), -1
            )
            cv2.putText(
                vista, "SALIR [Q]", (218, 79),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55, (255, 255, 255), 2
            )

            cv2.imshow(VENTANA, vista)

            comando = ""

            # Teclado de la ventana OpenCV
            tecla = cv2.waitKeyEx(30)

            if tecla == 27:
                comando = "q"
            elif 0 <= tecla <= 255:
                comando = chr(tecla).lower()

            # Teclado de PowerShell
            if msvcrt.kbhit():
                comando = msvcrt.getwch().lower()

            # Botones del mouse
            if accion["comando"]:
                comando = accion["comando"]
                accion["comando"] = ""

            if comando == "s":
                guardar_foto(frame)

            elif comando == "q":
                print("[OK] Cerrando camara...")
                break

            # Detectar cierre de ventana
            if cv2.getWindowProperty(
                VENTANA, cv2.WND_PROP_VISIBLE
            ) < 1:
                break

    finally:
        cerrar_ventanas(camara)
        print("[OK] Camara liberada correctamente.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="0")
    argumentos = parser.parse_args()

    ejecutar(argumentos.source)
