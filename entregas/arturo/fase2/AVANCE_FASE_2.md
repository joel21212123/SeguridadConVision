# Avance de Fase 2 — 23 de octubre de 2026

> Estado actualizado al 25 de octubre: ver [INFORME_FASE_2.md](INFORME_FASE_2.md).
> Este archivo conserva las mediciones y pendientes historicos de la sesion inicial.

## Actualizacion de conexion remota

ZeroTier One 1.16.2 instalado y servicio activo. Nodo f5ef2ac278 en linea;
solicitud a red b103a835d2dd2f76 realizada. Ultimo estado ACCESS_DENIED, sin IP
asignada: pendiente de autorizacion del administrador. No se comprobaron camaras
remotas porque sus responsables no estan disponibles. La subfase 2.4 avanzo,
pero sigue pendiente de acceso OK e IP. Detalles en CONEXION_REMOTA_FASE_2.md.

## Resultado de esta sesion

Se completo una prueba real de 90.39 segundos con webcam 0 y YOLOE-11s prompt-free,
4585 categorias, captura 640 x 480, confianza 0.40 y limite de 15 FPS.
La sesion termino por tiempo, sin excepciones, y libero la webcam.

| Medida | Resultado |
|---|---:|
| Fotogramas procesados | 1206 |
| FPS promedio, incluido arranque y limitador | 13.34 |
| Latencia mediana del procesamiento y presentacion | 40.05 ms |
| Latencia p95 | 52.07 ms |
| RAM maxima del proceso, muestreada | 1490.5 MB |
| RAM disponible minima del sistema, muestreada | 341.6 MB |
| VRAM maxima asignada por PyTorch | 253.5 MB |
| VRAM reservada por PyTorch al terminar | 452 MB |

El primer cuadro requirio aproximadamente 9 segundos de arranque; se incluye en
el FPS promedio. La RAM del proceso se mantuvo alrededor de 1482 a 1491 MB durante
las muestras. La baja RAM disponible del sistema recomienda cerrar otras apps
antes de pruebas prolongadas. No se cerraron programas del usuario.

Una lectura externa de nvidia-smi durante la sesion marco 53% de utilizacion,
552 MiB de memoria GPU global y 61 grados C. Es una muestra puntual, no un pico.

Informe original: `backend/datos/fase_02/evaluaciones/20261023_225135_7dac4ea3.json`.
No se guardaron ejemplos en esta sesion. No se midio precision ni latencia de red.
Una prueba de 90 segundos no confirma estabilidad de varias horas.

## Cambios disponibles

- YOLOE amplio es ahora el modelo predeterminado del probador; el acceso a las
  12 categorias sigue disponible como comparacion con su modelo explicito.
- FPS efectivo en pantalla e informe JSON al terminar, incluso tras errores.
- Tecla F para guardar una confusion y S para guardar un ejemplo, ambas con
  original, imagen anotada y predicciones pendientes de revision humana.
- `VALIDAR_DETECCION.cmd` ejecuta una sesion de tres minutos.
- Protocolo de precision en `VALIDACION_FASE_2.md`.
- Ocho pruebas automaticas pasan. Incluyen geometria, enfriamiento, registro de
  fallos, conservacion de evidencias y exclusion del calentamiento en latencias.
- pip check no encontro dependencias incompatibles.

## Estado de las subfases

| Subfase | Estado y trabajo pendiente |
|---|---|
| 2.1 Instalacion IA | Completada y revalidada en la GPU |
| 2.2 Deteccion | Candidato seleccionado; falta evaluacion anotada de precision |
| 2.3 Precision personalizada | Captura de errores lista; dataset, revision y decision de entrenar pendientes |
| 2.4 ZeroTier | Pendiente de configuracion y autorizacion |
| 2.5 Camaras remotas | Pendiente de URL, puerto, protocolo y disponibilidad de transmisores |
| 2.6 Deteccion remota | Pendiente de integracion y prueba con las fuentes remotas |
| 2.7 Optimizacion | Medicion local de 90 s completada; faltan sesiones largas y red |
| 2.8 Documentacion | Informe local y protocolo listos; informe remoto pendiente |

Siguiente comprobacion local: completar los casos de objetos, iluminacion y
distancia, revisar errores y ejecutar una sesion de 15 a 30 minutos.
