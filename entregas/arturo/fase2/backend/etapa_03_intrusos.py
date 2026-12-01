"""Etapa 03. Alerta local al ingresar una persona en una zona rectangular."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import time
from uuid import uuid4

import cv2
from camara import abrir_camara, cerrar_ventanas, etiqueta_fuente
from reglas_intrusion import DetectorEntrada, dentro_de_zona, zona_desde_texto

RAIZ_DATOS = Path(__file__).resolve().parent / "datos"


def registrar_alerta(frame, origen: str, detecciones: int) -> None:
    carpeta = RAIZ_DATOS / "evidencias"
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().astimezone()
    identificador = f"{marca:%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
    imagen = carpeta / f"intrusion_{identificador}.jpg"
    if not cv2.imwrite(str(imagen), frame):
        raise OSError(f"No se pudo escribir la imagen {imagen}")
    registro = {
        "id": identificador,
        "fecha": marca.isoformat(),
        "tipo": "entrada_a_zona_restringida",
        "fuente": etiqueta_fuente(origen),
        "personas_detectadas": detecciones,
        "evidencia": str(imagen.relative_to(RAIZ_DATOS)).replace("\\", "/"),
        "estado": "alerta_local"
    }
    with (RAIZ_DATOS / "eventos.jsonl").open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
    print(f"ALERTA: entrada a zona restringida | evidencia: {imagen}")


def ejecutar(origen: str, zona: tuple[float,float,float,float], confianza: float, modelo: str) -> None:
    from ultralytics import YOLO
    red = YOLO(modelo)
    cap = abrir_camara(origen)
    detector = DetectorEntrada()
    print("Monitoreando zona restringida. Q = salir.")
    try:
        while True:
            correcto, frame = cap.read()
            if not correcto:
                print("Fin del vídeo o conexión interrumpida.")
                break
            alto, ancho = frame.shape[:2]
            x1,y1,x2,y2 = zona
            p1=(int(x1*ancho),int(y1*alto))
            p2=(int(x2*ancho),int(y2*alto))
            # Clase 0 es 'person' para YOLO11n preentrenado en COCO.
            resultado = red.predict(frame, conf=confianza, classes=[0], imgsz=640, verbose=False)[0]
            posiciones = resultado.boxes.xyxy.cpu().numpy() if resultado.boxes is not None else []
            hay_persona_dentro = False
            for x_min,y_min,x_max,y_max in posiciones:
                pt_pies=(int((x_min+x_max)/2), int(y_max))
                esta_dentro=dentro_de_zona(*pt_pies,zona,ancho,alto)
                hay_persona_dentro |= esta_dentro
                color=(0,0,255) if esta_dentro else (0,220,0)
                cv2.rectangle(frame,(int(x_min),int(y_min)),(int(x_max),int(y_max)),color,2)
                cv2.circle(frame,pt_pies,5,color,-1)
                cv2.putText(frame,"PERSONA EN ZONA" if esta_dentro else "PERSONA",
                            (int(x_min), max(25,int(y_min)-10)),cv2.FONT_HERSHEY_SIMPLEX,.6,color,2)
            alerta = detector.actualizar(hay_persona_dentro,time.monotonic())
            cv2.rectangle(frame,p1,p2,(0,165,255),2)
            estado="ZONA OCUPADA" if detector.ocupada else "ZONA LIBRE"
            cv2.putText(frame,estado,(12,30),cv2.FONT_HERSHEY_SIMPLEX,.85,(0,165,255),2)
            if alerta:
                cv2.putText(frame,"ALERTA DE INTRUSION",(12,62),
                            cv2.FONT_HERSHEY_SIMPLEX,.8,(0,0,255),2)
                registrar_alerta(frame,origen,len(posiciones))
            cv2.imshow("Etapa 03 - Zona restringida",frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cerrar_ventanas(cap)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description="Etapa 03: detección de entradas a zonas")
    parser.add_argument("--source",default="0")
    parser.add_argument("--zone",default="0.55,0.15,1.0,1.0",help="x1,y1,x2,y2; valores entre 0 y 1")
    parser.add_argument("--conf",type=float,default=.40)
    parser.add_argument("--model",default="yolo11n.pt")
    args=parser.parse_args()
    if not 0 < args.conf <= 1:
        parser.error("--conf debe estar entre 0 (exclusivo) y 1")
    try:
        zona=zona_desde_texto(args.zone)
    except ValueError as exc:
        parser.error(str(exc))
    ejecutar(args.source,zona,args.conf,args.model)
