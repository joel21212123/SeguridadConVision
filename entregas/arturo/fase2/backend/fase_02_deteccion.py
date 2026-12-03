
"""
SEGURIDAD CON VISION - FASE 2
Deteccion con YOLOE de vocabulario abierto.

Fuentes: webcam, Android (puente MJPEG),
camara IP/HTTP o archivo de video.

S: guardar evidencias
Q o ESC: salir
"""

import argparse
import os
import time
from datetime import datetime
from pathlib import Path

import cv2
import torch
from ultralytics import YOLOE


BASE = Path(__file__).resolve().parent
CAPTURAS = BASE / "datos" / "fase_02" / "capturas"

CLASES_PREDETERMINADAS = [
    "person",
    "cell phone",
    "headphones",
    "wardrobe",
    "cabinet",
    "door",
    "chair",
    "table",
    "laptop",
    "monitor",
    "television",
    "backpack",
    "cat",
    "dog",
]

ESPANOL = {
    "fan": "Ventilador",
    "mechanical fan": "Ventilador",
    "floor fan": "Ventilador",
    "glasses": "Lentes",
    "computer mouse": "Mouse",
    "remote control": "Control remoto",
    "earbuds": "Audifonos pequenos",
    "keyboard": "Teclado",
    "mouse": "Mouse",
    "bottle": "Botella",
    "person": "Persona",
    "cell phone": "Celular",
    "headphones": "Audifonos",
    "wardrobe": "Ropero",
    "cabinet": "Armario",
    "door": "Puerta",
    "chair": "Silla",
    "table": "Mesa",
    "laptop": "Laptop",
    "monitor": "Monitor",
    "television": "Televisor",
    "backpack": "Mochila",
    "cat": "Gato",
    "dog": "Perro",
}


def abrir_fuente(origen, ancho, alto):
    if origen.isdecimal():
        indice = int(origen)
        cap = cv2.VideoCapture(
            indice, cv2.CAP_DSHOW
        )

        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(indice)

        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)

        return cap

    return cv2.VideoCapture(origen)


def guardar(original, detectada):
    CAPTURAS.mkdir(parents=True, exist_ok=True)

    fecha = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    ruta1 = CAPTURAS / f"{fecha}_original.jpg"
    ruta2 = CAPTURAS / f"{fecha}_yoloe.jpg"

    ok1 = cv2.imwrite(str(ruta1), original)
    ok2 = cv2.imwrite(str(ruta2), detectada)

    if ok1 and ok2:
        print("[OK] Evidencias guardadas:")
        print("Original:", ruta1)
        print("Deteccion:", ruta2)
    else:
        print("[ERROR] No se guardaron las imagenes")


def dibujar_detecciones(imagen, resultado, clases):
    cantidad = 0
    personas = 0
    nombres = []

    for caja in resultado.boxes:
        identificador = int(caja.cls[0].item())
        confianza = float(caja.conf[0].item())

        if not 0 <= identificador < len(clases):
            continue

        nombre = clases[identificador]
        etiqueta = ESPANOL.get(nombre, nombre)

        x1, y1, x2, y2 = (
            caja.xyxy[0].int().tolist()
        )

        color = (
            (65, 220, 65)
            if nombre == "person"
            else (0, 190, 255)
        )

        cv2.rectangle(
            imagen,
            (x1, y1),
            (x2, y2),
            color,
            2,
        )

        texto = f"{etiqueta} {confianza:.2f}"

        fuente = cv2.FONT_HERSHEY_SIMPLEX
        escala = 0.55

        (tw, th), _ = cv2.getTextSize(
            texto, fuente, escala, 2
        )

        y_texto = max(th + 7, y1 - 5)

        cv2.rectangle(
            imagen,
            (x1, y_texto - th - 5),
            (x1 + tw + 8, y_texto + 4),
            color,
            -1,
        )

        cv2.putText(
            imagen,
            texto,
            (x1 + 4, y_texto),
            fuente,
            escala,
            (0, 0, 0),
            2,
        )

        cantidad += 1
        nombres.append(etiqueta)

        if nombre == "person":
            personas += 1

    return cantidad, personas, nombres


def main():
    parser = argparse.ArgumentParser(
        description="Seguridad con Vision - YOLOE"
    )

    grupo = parser.add_mutually_exclusive_group(
        required=True
    )

    grupo.add_argument("--source")
    grupo.add_argument("--source-env")

    parser.add_argument(
        "--modelo", default="yoloe-26s-seg.pt"
    )
    parser.add_argument(
        "--conf", type=float, default=0.25
    )
    parser.add_argument(
        "--imgsz", type=int, default=640
    )
    parser.add_argument(
        "--ancho", type=int, default=1280
    )
    parser.add_argument(
        "--alto", type=int, default=720
    )
    parser.add_argument(
        "--clases", default=""
    )

    args = parser.parse_args()

    if not 0 < args.conf <= 1:
        parser.error("Confianza fuera de rango")

    origen = (
        os.environ.get(args.source_env, "")
        if args.source_env
        else args.source
    )

    if not origen:
        parser.error("Fuente de video vacia")

    clases = (
        [
            nombre.strip()
            for nombre in args.clases.split(",")
            if nombre.strip()
        ]
        if args.clases
        else CLASES_PREDETERMINADAS
    )

    dispositivo = (
        0 if torch.cuda.is_available()
        else "cpu"
    )

    print("=" * 55)
    print("SEGURIDAD CON VISION - YOLOE")
    print("=" * 55)
    print("[MODELO]", args.modelo)
    print("[PROCESADOR]", dispositivo)
    print("[CLASES]", ", ".join(clases))
    print("[INFO] Cargando modelo...")

    modelo = YOLOE(args.modelo)

    # Configura clases de vocabulario abierto.
    # La primera ejecucion puede descargar CLIP.
    modelo.set_classes(clases)

    print("[OK] Modelo configurado")

    camara = abrir_fuente(
        origen, args.ancho, args.alto
    )

    if not camara.isOpened():
        print("[ERROR] No se abrio el video")
        camara.release()
        return

    titulo = "Seguridad con Vision - YOLOE"
    cv2.namedWindow(titulo, cv2.WINDOW_NORMAL)

    fps_promedio = 0.0

    print("[OK] Fuente conectada")
    print("[CONTROLES] S = GUARDAR | Q = SALIR")

    try:
        while True:
            inicio = time.perf_counter()

            ok, frame = camara.read()

            if not ok or frame is None:
                print("[AVISO] Se perdio el video")
                break

            original = frame.copy()

            resultado = modelo.predict(
                source=frame,
                conf=args.conf,
                imgsz=args.imgsz,
                device=dispositivo,
                verbose=False,
            )[0]

            vista = frame.copy()

            cantidad, personas, nombres = (
                dibujar_detecciones(
                    vista, resultado, clases
                )
            )

            duracion = max(
                time.perf_counter() - inicio,
                0.0001,
            )

            fps_actual = 1.0 / duracion

            fps_promedio = (
                fps_actual
                if fps_promedio == 0
                else 0.8 * fps_promedio
                + 0.2 * fps_actual
            )

            cv2.rectangle(
                vista,
                (0, 0),
                (vista.shape[1], 44),
                (25, 25, 25),
                -1,
            )

            resumen = (
                f"PERSONAS: {personas} | "
                f"OBJETOS: {cantidad} | "
                f"FPS IA: {fps_promedio:.1f}"
            )

            cv2.putText(
                vista,
                resumen,
                (10, 29),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.58,
                (255, 255, 255),
                2,
            )

            cv2.imshow(titulo, vista)

            tecla = cv2.waitKey(1) & 0xFF

            if tecla == ord("s"):
                guardar(original, vista)
                print(
                    "[DETECTADOS]",
                    ", ".join(nombres)
                    if nombres else "Ninguno"
                )

            if tecla in (ord("q"), 27):
                break

            if cv2.getWindowProperty(
                titulo, cv2.WND_PROP_VISIBLE
            ) < 1:
                break

    except KeyboardInterrupt:
        print("[INFO] Interrumpido")

    finally:
        camara.release()
        cv2.destroyAllWindows()
        print("[OK] Camara liberada")


if __name__ == "__main__":
    main()
