# Informe de Fase 2

Actualizacion del 28/10: [MEJORA_PRECISION_2026-10-28.md](MEJORA_PRECISION_2026-10-28.md).
Se entreno un especialista con 403 imagenes publicas y se evaluo con otras 144,
mas las 26 capturas privadas reservadas. Se integraron solo celular y audifonos;
las personas y otras clases conservan el general. La bateria actual pasa 56 pruebas.
El informe de mejora registra aciertos, falsos positivos y limitaciones por clase.

Actualizacion del 26/10: ver [REVISION_IA_2026-10-26.md](REVISION_IA_2026-10-26.md).
Se revisaron 26 imagenes, se evaluaron candidatos y se incorporo captura automatica
con muestras periodicas al monitor. Ningun candidato justifico reemplazar al
detector actual de forma general. La bateria actual pasa 37 pruebas.
Tambien se completo una prueba local de 15 minutos: 8891 cuadros, 9.87 FPS,
sin errores ni reconexiones. Detalles y limites en el informe de revision.

Actualizado: 25 de octubre de 2026, hora de Lima. Este informe actualiza el estado historico de AVANCE_FASE_2.md.

## Resultado comprobado

Validacion posterior real del Android: `20261025_233243_1c7e3f45`, 60.31 segundos,
537 cuadros procesados, 8.9 FPS, CUDA, 1920 x 1080, sin errores ni reconexiones.
Foto original y anotada guardadas. MP4 verificado reabriendolo: 150 cuadros a
10 FPS, 15 segundos, legible; 21 cuadros repetidos para mantener el reloj entre
llegadas. Procesamiento mediano 51.73 ms y p95 60.74 ms; recepcion local a resultado
mediana 78 ms. RAM pico muestreada 1540.9 MB, VRAM PyTorch asignada maxima 237.9 MB.
Esto valida foto y grabacion con una fuente real en Wi-Fi local. No evalua precision
ni estabilidad prolongada ni las fuentes de los companeros.

Verificacion automatica posterior: `backend/verificar_sesion_fase2.py` decodifico
los 150 cuadros completos del MP4 y comprobo ambos JPG de la foto. Resultado
correcto en `backend/datos/fase_02/evaluaciones/verificaciones/20261025_233243_1c7e3f45.json`.
La herramienta rechaza sesiones fallidas, fotos ausentes y videos cuyos cuadros
no coinciden con el informe; cuatro pruebas adicionales cubren estos casos.
Para otra sesion, ejecutar `python backend/verificar_sesion_fase2.py RUTA_DEL_INFORME_JSON`
con el Python del entorno virtual. Devuelve codigo 0 solo si verifica IA en CUDA,
al menos una pareja de fotos y al menos un MP4 completo sin inconsistencias.

La laptop recibe el video del Android mediante IP Webcam y ejecuta YOLOE en CUDA.
La sesion real `20261025_232827_f5c28f27` duro 29.7 segundos: 247 cuadros,
8.32 FPS efectivos, resolucion recibida 1920 x 1080 y ningun error.
Termino al cerrar la ventana. No se guardaron fotos ni MP4 en esa sesion.

Mediciones: procesamiento mediano 48.12 ms, p95 59.45 ms; recepcion local a resultado
mediana 78 ms. Esta ultima medida excluye el tiempo previo en el telefono y la red.
RAM del proceso maxima muestreada 1529.1 MB, VRAM PyTorch maxima asignada 212 MB
y reservada 540 MB. La RAM libre del sistema bajo hasta 101.7 MB: conviene reducir
otras cargas antes de pruebas largas. No se cerraron aplicaciones ajenas.

El intento posterior `20261025_232930_40347182` termino sin cuadros por ausencia
de senal; el usuario confirmo que habia cerrado IP Webcam. No cuenta como prueba exitosa.

## Comparacion reproducible

`backend/comparar_modelos_fase2.py` compara secuencialmente los cuatro modelos locales
en las mismas 21 capturas: CUDA, imgsz 640, confianza 0.40 y tres calentamientos.
Informe detallado: `backend/datos/fase_02/comparacion_modelos_fase2.json`.

| Modelo | Inferencia mediana | p95 | Pico VRAM PyTorch |
|---|---:|---:|---:|
| YOLO11s | 13.98 ms | 16.40 ms | 113.3 MB |
| YOLO11m | 20.18 ms | 21.09 ms | 168.7 MB |
| YOLOE 11s prompt-free | 18.89 ms | 22.54 ms | 196.6 MB |
| YOLOE 11m prompt-free | 32.40 ms | 34.81 ms | 288.6 MB |

Son tiempos de llamadas sobre imagenes locales tras calentamiento, no FPS completos
de una camara. Los vocabularios son distintos. Las capturas se seleccionaron por
confusiones y pertenecen a una sola sesion; sus etiquetas aun son borradores.
No permiten afirmar precision, recall, mAP ni mejora porcentual general.
Se conserva YOLOE pequeno como candidato por equilibrio de cobertura y recursos;
el mediano sigue disponible para comparacion, sin promesa de corregir los errores.

## Captura, grabacion y recuperacion de conexion

`backend/monitor_fase2.py` acepta webcam, HTTP/MJPEG, RTSP y archivos. Mantiene solo
el cuadro mas reciente, descarta imagenes antiguas y reintenta la conexion.
Permite S para foto, F para guardar un error, V para video y Q para salir.
Fotos y predicciones quedan pendientes de revision humana, no se convierten en
etiquetas verdaderas automaticamente. Los MP4 conservan el ritmo temporal y se
cierran al llegar al limite; los cortes largos no se rellenan simulando imagen nueva.

La prueba de integracion sintetica `20261025_231333_68231540` valido HTTP local,
IA, foto y un MP4 reabrible de 80 cuadros a 10 FPS, duracion exacta 8 segundos.
El informe `backend/datos/fase_02/integracion_local.json` identifica expresamente
que no es una camara remota real. Las 29 pruebas automaticas pasan ejecutando
desde backend: `..\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
El entorno restringido bloquea la prueba HTTP local; fuera de ese aislamiento pasa.

Tras incorporar la verificacion de evidencias, se ejecuto de nuevo la bateria
completa: 33 pruebas correctas, incluidas las cuatro nuevas comprobaciones.

`INICIAR_CAMARA_TELEFONO.cmd` abre la deteccion interactiva.
`INICIAR_CAMARA_REMOTA.cmd` solicita la URL completa HTTP/RTSP del transmisor y
abre el mismo monitor para las fuentes de los companeros; todavia no se probo
contra sus equipos. No contiene puertos inventados ni cambia el firewall.
`VALIDAR_TELEFONO.cmd` prepara un minuto de medicion con foto y clip de 15 segundos.
Introducir la direccion vigente del telefono terminada en `/video` y mantener
IP Webcam abierta. La verificacion de foto/MP4 real se completo en la sesion indicada arriba.

## Estado de las subfases

| Subfase | Estado comprobado y siguiente paso |
|---|---|
| 2.1 Instalacion IA | Completada: Python, PyTorch, CUDA y YOLO en RTX 3050 |
| 2.2 Mejora de deteccion | Se integran celular y audifonos de un especialista entrenado, tras comparacion con el general. Personas y demas clases conservan el general; no demuestra precision universal |
| 2.3 Precision personalizada | Entrenamiento publico 403 imagenes y validacion 144, ademas de diagnostico privado reservado de 26 capturas. Datos y resultados documentados; faltan mas casos para mouse, peine y ventilador |
| 2.4 ZeroTier | Instalado y solicitado; ultima consulta del 25/10: ACCESS_DENIED, sin IP. Falta autorizar nodo f5ef2ac278 |
| 2.5 Camaras remotas | Android probado en Wi-Fi local. Webcam USB y EZVIZ de companeros aun sin probar |
| 2.6 Deteccion remota | IA, foto y MP4 sobre Android validados en Wi-Fi local. Faltan las dos camaras previstas y ZeroTier |
| 2.7 Optimizacion | General: 15 minutos. Combinado: 90 segundos, 9.36 FPS, fotos/MP4 verificados y consumo medido. No valida varias horas ni ZeroTier |
| 2.8 Documentacion | Informe, resultados y procedimientos actualizados; completar evidencias externas cuando esten disponibles |

El Android en la misma Wi-Fi valida captura por red local; no valida conexion
entre domicilios ni sustituye la prueba de los equipos previstos en el plan.
La Fase 2 permanece abierta. No se asigna porcentaje sin criterios de aceptacion acordados.

Para las camaras de los companeros: autorizar ZeroTier, obtener IP propia y URL/puerto
de cada transmisor, permitir esa IP en sus reglas existentes y coordinar el receptor
unico de EZVIZ. No desactivar firewall ni publicar puertos de camaras en Internet.
Detalle y texto listo para compartir manualmente: CONEXION_REMOTA_FASE_2.md.

La deteccion de armas e incidentes de violencia queda fuera de esta validacion de Fase 2.
