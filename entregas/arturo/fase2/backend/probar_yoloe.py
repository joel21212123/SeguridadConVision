"""Prueba local de un YOLOE con categorias preparadas, sin grabacion automatica."""
import argparse
import math
import time
from pathlib import Path

import cv2
import torch
from ultralytics import YOLOE

from fase_02_deteccion import abrir_fuente, dibujar_detecciones
from evaluacion_local import EvaluacionLocal
from captura_sospechosas import CapturaSospechosas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='0')
    parser.add_argument('--modelo', default='yoloe-11s-seg-pf.pt')
    parser.add_argument('--conf', type=float, default=0.40)
    parser.add_argument('--fps', type=int, default=15)
    parser.add_argument('--captura-automatica', action='store_true',
                        help='Guarda candidatos sospechosos para revision (no errores confirmados)')
    parser.add_argument('--segundos', type=float, default=0,
                        help='0: hasta pulsar Q; otro valor: duracion limitada')
    args = parser.parse_args()
    if not 1 <= args.fps <= 30 or not math.isfinite(args.segundos) or args.segundos < 0:
        parser.error('FPS debe estar entre 1 y 30 y segundos debe ser finito y no negativo')
    if not 0 < args.conf <= 1:
        parser.error('Confianza debe estar entre 0 y 1')
    ruta = Path(args.modelo)
    if not ruta.is_absolute():
        ruta = Path(__file__).resolve().parent.parent / ruta
    if not ruta.exists():
        parser.error(f'Falta el modelo: {ruta.name}')
    modelo = YOLOE(str(ruta))
    clases = [modelo.names[i] for i in range(len(modelo.names))]
    dispositivo = 0 if torch.cuda.is_available() else 'cpu'
    print('[MODELO]', ruta.name, '| [DISPOSITIVO]', dispositivo, flush=True)
    print('[CLASES]', len(clases), '|', ', '.join(clases[:12]), flush=True)
    print('[CONTROLES] Q/ESC: salir | S: ejemplo | F: error observado | A: captura automatica ON/OFF', flush=True)
    cap = abrir_fuente(args.source, 640, 480)
    titulo = f'YOLOE | {ruta.stem} | Q: salir | S: foto'
    evaluacion = EvaluacionLocal(ruta.name, args.fps, args.segundos, args.conf)
    automaticas = CapturaSospechosas()
    auto_activa = args.captura_automatica
    evaluacion.config['captura_automatica_inicial'] = auto_activa
    evaluacion.config['criterios_captura_automatica'] = dict(intervalo_analisis_s=.5,
        enfriamiento_s=15, maximo_por_sesion=20, confianza_baja=.55,
        repeticion_motivo_etiqueta_s=120, iou_minimo=.65)
    print('[CAPTURA AUTOMATICA]', 'ON' if auto_activa else 'OFF', '| maximo 20 por sesion', flush=True)
    motivo = 'limite_de_tiempo'
    error = None
    try:
        if not cap.isOpened():
            raise RuntimeError('No se pudo abrir la webcam. Cierra otras pruebas de camara.')
        cv2.namedWindow(titulo, cv2.WINDOW_NORMAL)
        inicio = time.perf_counter()
        primera = True
        while not args.segundos or time.perf_counter() - inicio < args.segundos:
            ciclo = time.perf_counter()
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError('La camara dejo de entregar imagen')
            resultado = modelo.predict(frame, device=dispositivo, imgsz=640,
                                       conf=args.conf, verbose=False)[0]
            vista = frame.copy()
            cantidad, _, _ = dibujar_detecciones(vista, resultado, clases)
            cv2.rectangle(vista, (0, 0), (vista.shape[1], 59), (25, 25, 25), -1)
            texto = f'Objetos: {cantidad} | FPS: {evaluacion.fps:.1f}/{args.fps} | F: error'
            cv2.putText(vista, texto, (8, 24), cv2.FONT_HERSHEY_SIMPLEX,
                        .55, (255, 255, 255), 1)
            estado_auto = 'LIMITE' if automaticas.guardadas >= automaticas.maximo else ('ON' if auto_activa else 'OFF')
            cv2.putText(vista, f'Auto: {estado_auto} | capturas: {automaticas.guardadas}/20 | A: activar/pausar',
                        (8, 47), cv2.FONT_HERSHEY_SIMPLEX, .48, (255, 255, 255), 1)
            cv2.imshow(titulo, vista)
            tecla = cv2.waitKey(1) & 0xFF
            evaluacion.registrar((time.perf_counter() - ciclo) * 1000, resultado, frame)
            if primera:
                print('[OK] Vista en vivo iniciada en', modelo.predictor.model.device,
                      '| Q/ESC para salir', flush=True)
                primera = False
            if tecla in (ord('q'), 27):
                motivo = 'cerrado_por_usuario'
                break
            if tecla == ord('a'):
                auto_activa = not auto_activa
                automaticas.reiniciar_comparacion()
                print('[CAPTURA AUTOMATICA]', 'ON' if auto_activa else 'OFF', flush=True)
            if tecla in (ord('s'), ord('f')):
                evaluacion.guardar_ejemplo(frame, vista, resultado,
                                          'error_observado' if tecla == ord('f') else 'ejemplo')
            ahora = time.monotonic()
            if (auto_activa and automaticas.guardadas < automaticas.maximo
                    and (automaticas.ultimo_analisis is None or ahora - automaticas.ultimo_analisis >= automaticas.intervalo)):
                cajas = resultado.boxes.data.cpu().tolist()
                detecciones = [dict(xyxy=fila[:4], confianza=fila[-2],
                                    clase=resultado.names[int(fila[-1])]) for fila in cajas]
                razones = automaticas.analizar(detecciones, ahora)
                if razones:
                    try:
                        evaluacion.guardar_ejemplo(frame, vista, resultado, 'candidato_automatico', razones)
                    except OSError as exc:
                        auto_activa = False
                        evaluacion.config['error_captura_automatica'] = str(exc)
                        print('[AVISO] Captura automatica pausada:', exc, flush=True)
                    else:
                        automaticas.confirmar_guardado(razones, ahora)
                        print('[AUTO]', automaticas.guardadas, '/20 |', razones[0]['motivo'], flush=True)
            if cv2.getWindowProperty(titulo, cv2.WND_PROP_VISIBLE) < 1:
                motivo = 'ventana_cerrada'
                break
            time.sleep(max(0, 1 / args.fps - (time.perf_counter() - ciclo)))
    except KeyboardInterrupt:
        motivo = 'interrumpido_por_usuario'
    except Exception as exc:
        motivo = 'error'
        error = str(exc)
        raise
    finally:
        cap.release()
        cv2.destroyAllWindows()
        evaluacion.config['capturas_automaticas_guardadas'] = automaticas.guardadas
        evaluacion.finalizar(motivo, error)
        print('[OK] Webcam liberada', flush=True)


if __name__ == '__main__':
    main()
