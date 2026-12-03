"""Etapa 02. Detección real de personas y objetos con YOLO preentrenado."""
import argparse
import cv2
from camara import abrir_camara, cerrar_ventanas


def ejecutar(origen: str, confianza: float, modelo: str) -> None:
    # Importación local: permite ejecutar la etapa 01 sin instalar IA.
    from ultralytics import YOLO
    red = YOLO(modelo)  # La primera vez, Ultralytics descarga los pesos.
    cap = abrir_camara(origen)
    print("Modelo cargado. Q = salir.")
    try:
        while True:
            correcto, frame = cap.read()
            if not correcto:
                print("Fin del vídeo o conexión interrumpida.")
                break
            resultado = red.predict(frame, conf=confianza, imgsz=640, verbose=False)[0]
            salida = resultado.plot()
            total = len(resultado.boxes) if resultado.boxes is not None else 0
            cv2.putText(salida, f"Objetos detectados: {total}", (12, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, .8, (0, 255, 0), 2)
            cv2.imshow("Etapa 02 - Deteccion IA", salida)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cerrar_ventanas(cap)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Etapa 02: detección YOLO")
    parser.add_argument("--source", default="0")
    parser.add_argument("--conf", type=float, default=.40)
    parser.add_argument("--model", default="yolo11n.pt")
    args = parser.parse_args()
    if not 0 < args.conf <= 1:
        parser.error("--conf debe estar entre 0 (exclusivo) y 1")
    ejecutar(args.source, args.conf, args.model)
