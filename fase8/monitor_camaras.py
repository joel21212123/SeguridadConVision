"""Monitor real de una cámara autorizada. Registra indicios locales; no llama a Supabase."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
DATOS = ROOT / "fase8" / "datos"
sys.path.insert(0, str(ROOT))
from fase8.zona_por_id import CrucePorID, zona_desde_texto
from fase8.sesion_camara import Sesion, instante_recepcion, MAX_FOTO
from fase8.visor import Visor


def resolver_fuente(indice, variable):
    if indice is not None:
        if not indice.isdecimal() or not 0 <= int(indice) <= 99:
            raise ValueError("La fuente directa debe ser un índice de webcam/USB")
        return str(int(indice))
    value = os.environ.get(variable, "").strip()
    u = urlsplit(value)
    if u.scheme.lower() not in {"http", "https", "rtsp", "rtsps"} or not u.hostname or len(value) > 2000:
        raise ValueError("Variable de cámara inválida; se requiere URL autorizada HTTP/RTSP")
    return value


def preparar_modelo():
    cache = DATOS / "modelos"
    cache.mkdir(parents=True, exist_ok=True)
    (DATOS / "ultralytics").mkdir(parents=True, exist_ok=True)
    os.environ["YOLO_CONFIG_DIR"] = str(DATOS / "ultralytics")
    os.environ.setdefault("OPENCV_LOG_LEVEL", "SILENT")
    os.environ.setdefault("TORCH_HOME", str(DATOS / "torch"))
    from ultralytics import YOLO
    anterior = Path.cwd()
    try:
        os.chdir(cache)
        model = YOLO("yolo26n.pt")
    finally:
        os.chdir(anterior)
    if model.names[0] != "person":
        raise ValueError("Modelo incompatible: falta clase person")
    return model


def monitor(args):
    origen = resolver_fuente(args.source, args.source_env)
    zona = zona_desde_texto(args.zona or "0.55,0.15,1.0,1.0")
    # Reutilización del código de captura y seguimiento de la entrega de Arturo.
    sys.path.insert(0, str(ROOT / "entregas" / "arturo" / "fase2" / "backend"))
    red = preparar_modelo()
    import cv2
    import numpy as np
    from video_fase2 import FuenteReciente, GrabadorTiempoReal
    if not args.sin_seguimiento:
        from seguimiento_fase2 import SeguimientoObjetos, dibujar_seguimiento

    class FuenteSCV(FuenteReciente):
        def _abrir(self):
            if not self.origen.isdecimal():
                return super()._abrir()
            index=int(self.origen)
            cap=cv2.VideoCapture(index,cv2.CAP_DSHOW if sys.platform=="win32" else cv2.CAP_ANY)
            if not cap.isOpened() and sys.platform=="win32":
                cap.release()
                cap=cv2.VideoCapture(index,cv2.CAP_MSMF)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
            return cap

    sesion = None if args.solo_ver else Sesion(args.salida, args.camara)
    carpeta = (DATOS / "pruebas_video" / datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")) if sesion is None else sesion.carpeta
    grabador = GrabadorTiempoReal(carpeta, fps=args.fps, limite=min(args.duracion,120)) if args.grabar else None
    grabado = False
    tracking = None if args.sin_seguimiento else SeguimientoObjetos(fps=args.fps, retencion_s=3.0)
    regla = CrucePorID(zona, gap_max=3.0)
    fuente = FuenteSCV(origen)
    print("PRUEBA REAL LOCAL | Una cámara autorizada | Q o Ctrl+C para salir.", flush=True)
    print("SOLO VISOR, sin eventos." if sesion is None else f"Eventos locales en: {sesion.archivo}", flush=True)
    if grabador: print("Grabación local autorizada en:",carpeta,flush=True)
    ventana = "SCV Fase 8 - revision local"
    visor = None if args.sin_ventana else Visor(cv2,ventana)
    if visor: print("F: pantalla completa; Q/Esc: salir.",flush=True)
    inicio = time.monotonic()
    ultimo = -1
    ultimo_proceso = 0.0
    reconexiones = 0
    estado_previo = None
    frames = 0
    fallo = False
    fuente.iniciar()
    try:
        while time.monotonic() - inicio < args.duracion:
            frame, secuencia, recibido, estado = fuente.vista()
            ahora = time.monotonic()
            if estado != "video" or fuente.reconexiones != reconexiones:
                regla.reiniciar()
                if tracking: tracking.reiniciar()
                reconexiones = fuente.reconexiones
            if estado != estado_previo:
                print("Fuente:", estado if estado == "video" else "sin video disponible / " + estado, flush=True)
                estado_previo = estado
            if estado == "error":
                fallo = True
                break
            if estado != "video" or frame is None:
                if not args.sin_ventana:
                    canvas = np.zeros((240, 640, 3), dtype=np.uint8)
                    cv2.putText(canvas, "SIN VIDEO - NO ES ESTADO SEGURO", (12, 125),
                                cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 180, 255), 2)
                    visor.mostrar(canvas)
                time.sleep(.05)
            elif secuencia != ultimo and ahora - ultimo_proceso >= 1 / args.fps:
                # El reloj se guarda antes de la inferencia, estimado desde la recepción.
                try:
                    fecha = instante_recepcion(recibido, time.monotonic(), datetime.now(timezone.utc))
                except ValueError:
                    regla.reiniciar()
                    if tracking: tracking.reiniciar()
                    continue
                ultimo, ultimo_proceso = secuencia, ahora
                resultado = red.predict(frame, conf=args.conf,
                                         imgsz=args.imgsz, device="cpu", verbose=False)[0]
                objetos = []
                if tracking:
                    try:
                        objetos=tracking.actualizar(resultado,recibido)
                    except Exception as exc:
                        print("SEGUIMIENTO NO DISPONIBLE:",type(exc).__name__,
                              "| Detección visible; no se generarán indicios por ID.",flush=True)
                        tracking=None
                        regla.reiniciar()
                        fallo=not args.solo_ver
                alto, ancho = frame.shape[:2]
                eventos = [] if sesion is None or tracking is None else regla.actualizar(objetos, recibido, ancho, alto)
                if grabador and not grabado:
                    if not grabador.activa: grabador.iniciar(frame,recibido)
                    elif grabador.escribir(frame,recibido) is not None: grabado=True
                if visor:
                    vis = resultado.plot()
                    if tracking: dibujar_seguimiento(vis, objetos)
                    if sesion is not None:
                        x1,y1,x2,y2=zona
                        cv2.rectangle(vis,(round(x1*ancho),round(y1*alto)),(round(x2*ancho),round(y2*alto)),(0,165,255),2)
                foto = None
                if eventos and args.guardar_foto:
                    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    if ok and 0 < len(buf) <= MAX_FOTO:
                        foto = buf.tobytes()
                    else:
                        print("Evidencia no guardada: tamaño o codificación no admitidos.", flush=True)
                for ident in eventos:
                    sesion.registrar(ident, secuencia, fecha, foto)
                    print("INDICIO LOCAL PENDIENTE DE REVISION | cruce observado de zona | ID temporal", ident, flush=True)
                frames += 1
                if not args.sin_ventana:
                    cv2.putText(vis, f"Objetos: {len(resultado.boxes)} | IDs: {len(objetos)} | indicios: {sesion.total if sesion else 0}", (12, 28),
                                cv2.FONT_HERSHEY_SIMPLEX, .65, (0, 165, 255), 2)
                    visor.mostrar(vis)
            else:
                time.sleep(.015)
            if visor and not visor.tecla():
                break
    except KeyboardInterrupt:
        pass
    finally:
        fuente.cerrar()
        if grabador and grabador.activa: grabador.detener("fin_sesion")
        if not args.sin_ventana:
            cv2.destroyAllWindows()
    duracion = max(time.monotonic()-inicio, .001)
    print(f"FIN: {frames} cuadros IA, {frames/duracion:.2f} FPS promedio de sesión, "
          f"{sesion.total if sesion else 0} indicios locales; {reconexiones} reconexiones. Sin envíos.", flush=True)
    if fallo or not frames:
        print("Sesión incompleta: sin video o seguimiento requerido no disponible.", flush=True)
        return 1
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--source", help="0, 1, ... webcam/USB")
    g.add_argument("--source-env", help="Nombre de variable que contiene URL privada")
    p.add_argument("--camara", type=UUID, help="UUID de cámara registrada en Fase 6")
    p.add_argument("--solo-ver", action="store_true",help="Visor de detección/IDs sin registro de eventos")
    p.add_argument("--sin-seguimiento",action="store_true",help="Solo detección, útil para comprobar la cámara")
    p.add_argument("--grabar", action="store_true",help="Grabación local autorizada, máximo 120 s")
    p.add_argument("--zona", help="x1,y1,x2,y2 normalizados")
    p.add_argument("--duracion", type=int, default=180, help="Segundos, máximo 1800")
    p.add_argument("--fps", type=int, default=5, help="Límite de inferencias por segundo")
    p.add_argument("--imgsz", type=int, choices=[320, 416, 640], default=416)
    p.add_argument("--conf", type=float, default=.30)
    p.add_argument("--guardar-foto", action="store_true", help="Opt-in de evidencia local autorizada")
    p.add_argument("--sin-ventana", action="store_true")
    p.add_argument("--salida", type=Path, default=DATOS / "sesiones")
    args = p.parse_args()
    if not args.solo_ver and (args.camara is None or not args.zona): p.error("Para registrar eventos se requiere --camara y --zona; o use --solo-ver")
    if args.sin_seguimiento and not args.solo_ver: p.error("--sin-seguimiento requiere --solo-ver")
    if args.solo_ver and args.guardar_foto: p.error("--guardar-foto requiere sesión de eventos")
    if not (1 <= args.duracion <= 1800 and 1 <= args.fps <= 15 and 0 < args.conf <= 1):
        p.error("Duración, FPS o confianza fuera de rango")
    try:
        return monitor(args)
    except (ValueError, OSError, ImportError, RuntimeError) as exc:
        print("ERROR:", type(exc).__name__, "| Revise dependencias, cámara o parámetros. No se muestran URLs ni datos.", file=sys.stderr)
        return 1
    except Exception as exc:
        print("ERROR:", type(exc).__name__, "| Sesión interrumpida. No se muestran detalles privados.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
