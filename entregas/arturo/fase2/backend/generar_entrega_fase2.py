"""Genera el informe de entrega a partir de evidencias locales existentes.

Ejecutar con el Python de documentos del runtime de Codex (python-docx).
No vuelve a entrenar modelos ni cambia los resultados de las evaluaciones.
"""
import json
import re
from pathlib import Path

from formato_informe_fase2 import crear_pdf

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'entrega_fase2'
DATOS = RAIZ / 'backend/datos/fase_02'


def generar():
    SALIDA.mkdir(exist_ok=True)
    informes = [json.loads(p.read_text(encoding='utf-8')) for p in (DATOS/'evaluaciones').glob('*.json')]
    sesion = next(d for d in reversed(sorted(informes, key=lambda d: d.get('fecha', '')))
                  if d.get('configuracion', {}).get('nombre_fuente') == 'cierre_local_seguimiento')
    verificacion = json.loads((DATOS/'evaluaciones/verificaciones'/f"{sesion['id']}.json").read_text(encoding='utf-8'))
    replay = json.loads((DATOS/'validacion_seguimiento_2026-11-30.json').read_text(encoding='utf-8'))
    pruebas = (DATOS/'pruebas_2026-11-30.txt').read_text(encoding='utf-8-sig')
    n = re.search(r'Ran (\d+) tests', pruebas).group(1)
    assert '\nOK' in pruebas and sesion['error'] is None
    cfg = sesion['configuracion']
    texto = f'''# Fase 2: detección y seguimiento

SeguridadConVision. Informe técnico de entrega local. Arturo y equipo de proyecto.
Fecha de preparación: 30 de noviembre de 2026, Lima.

## 1. Resultado y alcance de la entrega

Se entrega el prototipo local de detección y seguimiento de objetos con aceleración CUDA, captura de evidencias, grabación MP4 y registro de rendimiento. El monitor combina YOLOE11s de vocabulario abierto con un especialista YOLO11n entrenado para celulares y audífonos. El seguimiento ByteTrack añade identificadores temporales y trayectorias a las detecciones finales.

La entrega cubre el trabajo local disponible. La Fase 2 original conserva un bloque externo pendiente: autorizar y probar por ZeroTier las cámaras USB y EZVIZ de los compañeros. El usuario pidió continuar sin esas cámaras el 30/11. Este documento no certifica su conexión ni declara completada esa validación.

El propósito de esta fase es reconocer personas y objetos básicos, evaluar los errores y preparar el procesamiento de video por red. La detección de armas de fuego, armas blancas, disparos o violencia no está validada en esta entrega. Un objeto detectado tampoco constituye por sí solo una intrusión o un incidente.

| Subfase | Resultado disponible |
|---|---|
| 2.1 Instalación de IA | Python, PyTorch, CUDA y YOLO funcionando en la RTX 3050. |
| 2.2 Mejora de detección | Comparación de modelos e integración selectiva del especialista. Se conservan las limitaciones medidas. |
| 2.3 Precisión personalizada | Entrenamiento con datos públicos y evaluación por clase; capturas privadas reservadas para diagnóstico. |
| 2.4 ZeroTier | Instalación y procedimientos preparados. Autorización y conectividad externa pendientes. |
| 2.5 Cámaras remotas | Android validado en Wi-Fi local. USB y EZVIZ de compañeros pendientes. |
| 2.6 Detección remota | Recepción, IA, fotos y MP4 comprobados con Android local; falta repetir con las fuentes externas. |
| 2.7 Optimización y seguimiento | Límite de 10 FPS, buffer reciente, mediciones y seguimiento por ID implementados y probados localmente. |
| 2.8 Documentación | Informe, errores, resultados, procedimiento de uso y evidencias de entrega consolidados. |

No se asigna un porcentaje de precisión global ni un 100 % de la fase: no existe un criterio de aceptación acordado que permita hacerlo. La funcionalidad local se entrega con resultados concretos y límites explícitos.

## 2. Equipo, herramientas y arquitectura

Equipo utilizado: laptop con AMD Ryzen 7 8845HS, NVIDIA GeForce RTX 3050 Laptop de 6 GB de VRAM y aproximadamente 16 GB de RAM. La memoria libre depende de los programas abiertos. Se evitó cargar varios modelos grandes o entrenamientos en paralelo y no se cerraron aplicaciones del usuario.

El entorno del proyecto utiliza Python 3.11.9, PyTorch 2.11.0 con CUDA 12.8, Ultralytics 8.4.183, OpenCV 5.0.0.93 y NumPy 2.4.6. Se incorporó lap 0.5.14 para la asignación de asociaciones de ByteTrack. psutil registra memoria del proceso y memoria disponible del sistema. unittest ejecuta las comprobaciones automáticas.

Flujo de procesamiento: fuente de video → lectura en un hilo con un solo cuadro reciente → detector general → especialista de dos clases → combinación de cajas → seguimiento por clase → dibujo de cajas, IDs y trayectorias → visualización, fotos, MP4 e informes.

FuenteReciente admite webcam, HTTP/MJPEG, RTSP y archivos. Descarta cuadros antiguos en lugar de acumular una cola que retrase la imagen. El monitor procesa una secuencia nueva una sola vez, controla la antigüedad de la imagen y reintenta las fuentes de red cuando se interrumpen.

Se eligió conservar la combinación que sí había sido evaluada en la laptop. Cambiar a un modelo más grande no corrigió de manera consistente los errores. YOLO11s, YOLO11m y variantes YOLOE fueron comparados previamente; no se adoptó un reemplazo general que empeorase otras clases. RF-DETR y YOLO26s convencional no se presentan como candidatos ya probados en este equipo.

El seguimiento usa ByteTrack de la instalación existente de Ultralytics, con un rastreador separado por clase para evitar transferir un ID de persona a un teléfono. No añade otra red neuronal ni un modelo de reconocimiento facial. La documentación oficial describe ByteTrack como un método de asociación con movimiento y sin ReID: https://docs.ultralytics.com/modes/track/.

## 3. Datos, entrenamiento y selección del modelo

Se utilizaron 403 imágenes de entrenamiento de Open Images con 928 cajas, y 144 imágenes de validación pública con 239 cajas. Las siete clases del conjunto son persona, celular, mouse, audífonos, ventilador, teclado y control remoto. Las 26 capturas privadas reservadas se mantuvieron fuera del entrenamiento.

El proceso conserva autoría, licencia, URL y cajas oficiales; excluye grupos y representaciones; unifica cajas de personas casi duplicadas y comprueba duplicados entre entrenamiento y validación. Se revisó visualmente una muestra, sin afirmar una revisión humana completa de las 547 imágenes. La selección de entrenamiento está limitada por el presupuesto de descarga y no es una muestra representativa de todo Open Images.

Se entrenó YOLO11n en dos etapas de 20 épocas: entrada de 512 píxeles, batch 2, cuatro hilos, workers 0 y caché de imágenes desactivada. El script exige CUDA y al menos 3 GB de RAM libre para iniciar, y vigila la disponibilidad durante el entrenamiento. En la segunda etapa el RSS pico muestreado fue aproximadamente 2505 MB y la RAM libre mínima muestreada fue 1493 MB.

El candidato completo empeoró personas, mouse y teclado. Por ello, el perfil delega únicamente celulares y audífonos al especialista y conserva las demás categorías del detector general. El código impide delegar personas. Un hash SHA-256 comprueba que los pesos cargados coincidan con el checkpoint evaluado.

Checkpoint: modelos/precision_fase2/20261028_174527/weights/best.pt. Perfil: modelos/precision_fase2/perfil_evaluado.json. SHA-256: a6199faa43cc3cbdb39ef9b8dccdafca97439c1ccd5336849b422205ab7d1bb1.

## 4. Resultados de detección y sus límites

Evaluación histórica del 28/10/2026 sobre las mismas 144 imágenes públicas: confianza 0,40 y coincidencia de clase con IoU de al menos 0,50. TP significa aciertos localizados; FP significa predicciones incorrectas. Los resultados no se recalcularon con una nueva muestra el 30/11.

| Clase | TP / referencias antes | TP / referencias después | FP antes / después |
|---|---:|---:|---:|
| Persona | 65 / 98 | 65 / 98 | 10 / 10 |
| Celular | 12 / 30 | 26 / 30 | 5 / 7 |
| Audífonos | 0 / 26 | 7 / 26 | 0 / 4 |
| Mouse | 18 / 23 | 18 / 23 | 7 / 7 |
| Ventilador | 2 / 25 | 2 / 25 | 0 / 0 |

En este conjunto, la precisión de celular pasó de 70,6 % a 78,8 % y la recuperación de 40,0 % a 86,7 %. Para audífonos, la precisión fue 63,6 % y la recuperación 26,9 %: todavía se pierden muchos ejemplos. El incremento de recuperación introdujo falsos positivos y no constituye ausencia de errores.

La AP50 media de siete clases pasó de 0,3931 a 0,4988 en la evaluación propia. Esta cifra no equivale al porcentaje de aciertos de la aplicación ni al benchmark oficial de Open Images. El conjunto se usó para elegir clases y checkpoints, por lo que no es un test independiente de esa selección.

Open Images tiene anotaciones parciales. El evaluador ignora clases sin cajas ni ausencia verificada, en lugar de contar automáticamente todas sus predicciones como falsas. La conversión utilizada no reproduce íntegramente la evaluación oficial. Se requieren más escenas y anotaciones completas para estimar el rendimiento general.

En el diagnóstico privado de 26 capturas, los audífonos presentes y detectados pasaron de 0/25 a 16/25; las imágenes con falso celular pasaron de cuatro a cero. La presencia de persona permaneció en 26/26. Mouse y ventilador difíciles no mejoraron. Son comprobaciones de presencia hechas por el asistente sobre capturas correlacionadas, sin referencia humana certificada de todas las cajas.

## 5. Seguimiento incorporado en esta entrega

El monitor ahora dibuja un ID temporal y una trayectoria de hasta 30 puntos para cada objeto confirmado. Registra por cuadro tiempo relativo, clase, confianza, coordenadas e ID en seguimiento.jsonl. El registro se escribe progresivamente y la memoria de trayectorias se limita a los objetos activos o retenidos.

Se conserva la detección original aunque el seguimiento todavía no confirme un objeto nuevo. El rastreador no borra una clasificación incorrecta ni la transforma en una correcta. Tampoco dibuja objetos perdidos como si siguieran presentes: las trayectorias visibles corresponden a detecciones actuales.

La retención nominal es de 1,5 segundos a la frecuencia objetivo; las pérdidas se gestionan por cuadros y el monitor reinicia ante saltos temporales mayores de 1,5 segundos o interrupciones de la fuente. Los IDs no se reutilizan dentro de una sesión después de esos reinicios. Cambiar de sesión genera un espacio de IDs nuevo.

Los IDs son asociaciones temporales, no identidades personales. No hay reconocimiento facial, ReID, seguimiento entre cámaras ni garantía de continuidad en cruces, ocultamientos largos, cambios de clase o movimientos bruscos. La continuidad bajo esas condiciones requiere pruebas nuevas con personas y videos diversos.

La comprobación controlada usó una fotografía privada antigua desplazada artificialmente y tres cuadros negros. Resultado: {replay['descripcion_resultado']}. Este ensayo comprueba integración y continuidad bajo movimiento artificial; no sustituye un video nuevo con varias personas.

## 6. Errores encontrados y tratamiento aplicado

Celular confundido con mouse, control remoto o audífonos. Se guardaron casos, se compararon modelos y se entrenó el especialista. La mejora de celular quedó medida en datos públicos; algunas confusiones pueden persistir en otras escenas. Estado: mitigado, sin garantía universal.

Audífonos omitidos o etiquetados como otro objeto. El especialista recuperó parte de los ejemplos que el detector general omitía. La recuperación pública de 26,9 % sigue siendo baja. Estado: mejora parcial; requiere ampliar datos, poses y condiciones.

Ventilador detectado como silla y mouse sostenido por debajo o de perfil mal clasificado. Se probaron tamaños, vocabularios y candidatos; no se comprobó una corrección consistente. Se conservaron las predicciones del general y se registró el fallo en vez de ocultarlo. Estado: limitación abierta de precisión.

Modelos más grandes o configuraciones nuevas empeoraban otras clases. Se evaluaron sobre imágenes comunes y se rechazó el reemplazo completo. Solo se integraron las clases que superaron los criterios del perfil. Estado: regresiones del especialista contenidas mediante selección por clase.

Consumo de memoria durante entrenamiento. Se emplearon un modelo pequeño, batch 2, entrada 512, workers 0, caché desactivada y vigilancia de RAM. El usuario cerró voluntariamente programas que no utilizaba. Estado: entrenamiento completado con recursos acotados.

Pantalla negra o ausencia de video del teléfono. Tras revisar el funcionamiento de la cámara y mantener IP Webcam abierta se recibió video. Un intento sin cuadros se explicó porque la aplicación había sido cerrada. No se atribuye a una causa interna de Android que no se haya demostrado. Estado: recepción local comprobada; la aplicación emisora debe permanecer activa.

API de OpenCV diferente entre versiones. La llamada opcional a setLogLevel se protegió con comprobación de disponibilidad y se configuró el nivel de registro antes de importar OpenCV. Estado: compatibilidad cubierta en el entorno utilizado.

Acumulación de cuadros y visualización de video antiguo. Se usa un buffer de un cuadro, secuencia nueva y control de antigüedad; al perder la fuente se limpia la imagen y se detiene el segmento activo. Estado: recuperación y ausencia de cuadros antiguos cubiertas por pruebas.

MP4 con duración incorrecta o interrupciones simuladas como video continuo. Se usa un reloj real para escribir a frecuencia fija, con repetición breve cuando corresponde y corte ante pausas largas. Se comprueba la duración y se decodifica el archivo completo. Estado: flujo de grabación validado; los cuadros repetidos se declaran en metadatos.

Capturas de supuestos errores tratadas como etiquetas verdaderas. Cada ejemplo conserva la predicción original y queda pendiente de revisión humana. Se añadieron muestras periódicas para captar omisiones y errores estables que las heurísticas no detectan. Estado: separación entre candidato y referencia implementada.

Falsos positivos inflados por clases sin anotar. Se corrigió el evaluador para distinguir ausencia verificada de categoría desconocida y se recalcularon los resultados. Estado: corrección aplicada; permanece el límite de anotaciones parciales.

Detección sin continuidad entre cuadros. Se integró ByteTrack después de combinar los modelos, con separación por clase, trayectorias acotadas y reinicio ante cortes. Estado: funcionalidad local probada; no garantiza identidad persistente.

ZeroTier sin autorización y fuentes externas inaccesibles. Se prepararon consulta de estado, procedimientos y un transmisor alternativo con firewall limitado por IP. La última consulta histórica disponible fue ACCESS_DENIED; no se afirma una consulta nueva el 30/11. Estado: pendiente externo, no solucionado ni validado en esta entrega.

## 7. Verificación y rendimiento

El 30/11 se ejecutó la batería completa: {n} pruebas correctas. Incluye asociación y expiración de IDs, continuidad con movimiento, preservación de cajas, combinación de modelos, evaluación por IoU, captura, reconexión HTTP, grabación y verificación de evidencias. El mensaje de fin prematuro del emisor HTTP pertenece al ensayo deliberado de interrupción; la batería terminó con código cero.

Sesión nueva de webcam: {sesion['id']}. Duración: {sesion['duracion_segundos']} s; cuadros procesados: {sesion['fotogramas']}; promedio: {sesion['fps_promedio']} FPS con límite configurado de 10. Dispositivo: {sesion['dispositivo']}; resolución: {sesion['resolucion'][0]} × {sesion['resolucion'][1]}; errores: ninguno; reconexiones: {cfg['reconexiones']}.

Procesamiento mediano: {sesion.get('latencia_ms_mediana')} ms; percentil 95: {sesion.get('latencia_ms_p95')} ms. RAM del proceso máxima muestreada: {sesion['ram_proceso_pico_muestreada_MB']} MB; RAM libre mínima muestreada del sistema: {sesion['ram_disponible_sistema_min_muestreada_MB']:.1f} MB. VRAM PyTorch máxima asignada: {sesion.get('VRAM_PyTorch_pico_asignada_MB')} MB. La cifra de PyTorch no incluye todo el contexto CUDA y no representa la VRAM total de la aplicación.

El seguimiento emitió {cfg['seguimiento']['ids_emitidos']} IDs temporales y produjo IDs en {cfg['seguimiento']['cuadros_con_ids']} cuadros. Un ID emitido no equivale a un objeto real único: cambios de clase, cortes y falsas detecciones pueden originar nuevos IDs. El ensayo de webcam valida operación y archivos, no precisión de una escena etiquetada. En esta escena sin una persona delante de la cámara se observaron categorías incorrectas, como un televisor etiquetado como espejo. No se consideran errores corregidos por el seguimiento.

La verificación posterior confirmó fotos originales y anotadas y decodificó el MP4 completo. El video principal tiene 150 cuadros a 10 FPS y 15 segundos. Los informes y metadatos se incluyen como evidencias; las imágenes y videos privados se conservan localmente y se excluyen del ZIP de entrega.

Como antecedentes, el 26/10 el general completó 900,65 segundos y 8891 cuadros a 9,87 FPS, sin errores ni reconexiones. El 28/10 el combinado completó 90,38 segundos y 846 cuadros a 9,36 FPS. El Android local completó 60,31 segundos y 537 cuadros a 8,9 FPS el 25/10, con foto y video verificados.

Estas pruebas no certifican varias horas de uso, capacidad simultánea de múltiples cámaras, latencia entre domicilios ni continuidad de identidad en multitudes. La latencia local medida excluye el tiempo previo en la cámara y la red. Los FPS limitados no representan el rendimiento máximo de la GPU.

## 8. Uso y reproducción

En la laptop ya configurada, ejecutar PROBAR_SEGUIMIENTO.cmd o PROBAR_PRECISION_MEJORADA.cmd desde la carpeta extraída del proyecto que tenga el entorno instalado. Ambos usan la webcam, el perfil combinado, seguimiento y límite de 10 FPS. Q o Esc cierra; S guarda foto; V inicia o detiene MP4; F guarda un posible error; A activa o pausa la captura automática.

Para teléfono, usar INICIAR_CAMARA_TELEFONO.cmd con la URL vigente de IP Webcam terminada en /video y mantener la app abierta. Para una fuente de red autorizada, usar INICIAR_CAMARA_REMOTA.cmd con la URL completa del transmisor. Las IP históricas no garantizan que una fuente siga activa.

Para desactivar los IDs en una prueba comparativa, agregar --sin-seguimiento al comando de monitor_fase2.py. El seguimiento no cambia los pesos ni requiere volver a entrenar. Las fotos, clips y seguimiento.jsonl se guardan en backend/datos/fase_02/evaluaciones, dentro de la carpeta de cada sesión.

Pruebas: desde backend, ejecutar ..\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v, con YOLO_CONFIG_DIR apuntando a .config-yolo dentro del proyecto. Verificación de una sesión: ejecutar .venv\\Scripts\\python.exe backend/verificar_sesion_fase2.py RUTA_DEL_INFORME_JSON desde la raíz. Esta herramienta comprueba CUDA, foto y MP4; no calcula precisión ni calidad del seguimiento por sí sola.

El ZIP no incluye .venv, datasets completos ni imágenes y videos personales. Para otra PC Windows se incluye INSTALAR_DEMO.cmd, que crea un entorno Python 3.11 y permite elegir CPU o CUDA 12.8. Requiere Internet; la variante CUDA requiere GPU y controlador compatibles. El instalador no se ha ejecutado en una segunda PC.

## 9. Trabajo externo pendiente y continuidad del proyecto

Para cerrar el bloque de cámaras previsto en el plan, el administrador debe autorizar el nodo de Arturo en ZeroTier y confirmar su IP. Cada compañero debe facilitar el protocolo, puerto y URL de su transmisor y permitir esa IP en su regla de firewall. Después corresponde repetir recepción, detección, seguimiento, fotografía, MP4 y mediciones sobre cada fuente real.

Las direcciones históricas 10.250.35.49 y 10.250.35.170 pertenecen a computadoras de compañeros; no bastan para deducir la URL de video. El transmisor EZVIZ existente admite un receptor a la vez según la información del equipo. El puerto 8766 corresponde únicamente al puente alternativo preparado por este proyecto, no a un puerto confirmado del transmisor existente.

La continuación de precisión requiere imágenes nuevas y variadas, especialmente de mouse en ángulos difíciles, ventiladores parcialmente tapados y audífonos. Debe reservarse un test independiente, con anotaciones completas, y acordar objetivos por clase antes de declarar una aceptación global. El seguimiento deberá evaluarse con videos nuevos de movimiento, cruces y ocultamientos.

## 10. Evidencias y fuentes

El paquete incorpora el código, los dos pesos usados, el perfil con hash, el registro de las {n} pruebas y un resumen de la nueva sesión con su verificación. También incluye las evaluaciones públicas de antes y después y el diagnóstico privado en JSON, sin fotografías personales.

Informes históricos ampliados: MEJORA_PRECISION_2026-10-28.md, REVISION_IA_2026-10-26.md y CONEXION_REMOTA_FASE_2.md. Los resultados de otras fechas se identifican como antecedentes y no como pruebas nuevas del 30/11.

Fuentes técnicas: documentación oficial de seguimiento de Ultralytics, https://docs.ultralytics.com/modes/track/; documentación de YOLOE, https://docs.ultralytics.com/models/yoloe/; formato y descarga de Open Images, https://storage.googleapis.com/openimages/web/download_v7.html. Los resultados propios proceden de los archivos del proyecto, no de los benchmarks de esas fuentes.
'''
    (SALIDA/'INFORME_FASE_2_ENTREGA.md').write_text(texto, encoding='utf-8')
    crear_pdf(texto, SALIDA/'INFORME_FASE_2_ENTREGA.pdf')
    print('Informe Markdown y PDF generados:', SALIDA)


if __name__ == '__main__':
    generar()
