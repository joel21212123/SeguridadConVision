
"""Conexión con cámaras USB, IP y archivos de video."""

from pathlib import Path
import cv2


def abrir_camara(origen: str) -> cv2.VideoCapture:
    fuente = int(origen) if origen.isdecimal() else origen

    if isinstance(fuente, int):
        # En Windows, probar DirectShow en vez del backend automático.
        cap = cv2.VideoCapture(fuente, cv2.CAP_DSHOW)

        if cap.isOpened():
            # Solicitar MJPEG para mejorar compatibilidad.
            cap.set(
                cv2.CAP_PROP_FOURCC,
                cv2.VideoWriter_fourcc(*"MJPG")
            )
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)

        else:
            # Alternativa: Windows Media Foundation.
            cap.release()
            cap = cv2.VideoCapture(fuente, cv2.CAP_MSMF)

    else:
        # Archivos MP4 o cámaras IP RTSP.
        cap = cv2.VideoCapture(fuente)

    if not cap.isOpened():
        cap.release()
        raise RuntimeError(
            f"No se pudo abrir: {etiqueta_fuente(origen)}"
        )

    print(f"Backend utilizado: {cap.getBackendName()}")
    return cap


def etiqueta_fuente(origen: str) -> str:
    if "://" in origen:
        return "camara_red"
    if origen.isdecimal():
        return f"webcam_{origen}"
    return Path(origen).name


def cerrar_ventanas(cap: cv2.VideoCapture) -> None:
    cap.release()
    cv2.destroyAllWindows()
