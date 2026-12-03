"""Etapa 02: detección real YOLO26 y visor adaptable (Fase 8)."""
import argparse
import os
from pathlib import Path
import sys
import cv2
from camara import abrir_camara, cerrar_ventanas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from fase8.visor import Visor


def ejecutar(origen: str, confianza: float, modelo: str, imgsz: int = 640, device: str = "cpu") -> None:
    from ultralytics import YOLO
    red = YOLO(modelo)
    cap = abrir_camara(origen)
    visor = Visor(cv2,"Etapa 02 - Deteccion IA")
    print("Modelo cargado. F = pantalla completa | Q/Esc = salir.")
    try:
        while True:
            correcto, frame = cap.read()
            if not correcto:
                print("Fin del vídeo o conexión interrumpida. No equivale a ausencia de riesgo.")
                break
            resultado = red.predict(frame,conf=confianza,imgsz=imgsz,device=device,verbose=False)[0]
            salida = resultado.plot()
            total = len(resultado.boxes) if resultado.boxes is not None else 0
            cv2.putText(salida,f"Objetos detectados: {total}",(12,32),cv2.FONT_HERSHEY_SIMPLEX,.8,(0,255,0),2)
            visor.mostrar(salida)
            if not visor.tecla():
                break
    finally:
        cerrar_ventanas(cap)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument("--source",default=None)
    g.add_argument("--source-env",help="Variable con URL privada de cámara")
    p.add_argument("--conf",type=float,default=.30)
    p.add_argument("--model",default="yolo26n.pt")
    p.add_argument("--imgsz",type=int,choices=[320,416,640],default=640)
    p.add_argument("--device",default="cpu")
    a=p.parse_args()
    if not 0<a.conf<=1:
        p.error("--conf fuera de rango")
    origen=os.environ.get(a.source_env,"") if a.source_env else (a.source or "0")
    if not origen:
        p.error("Variable de cámara no definida")
    ejecutar(origen,a.conf,a.model,a.imgsz,a.device)
