# Mejora medida de precision: celulares y audifonos

Se entreno un candidato YOLO11n en dos etapas de 20 epocas. No se sustituyo todo
YOLOE: el monitor combina ambos y delega solo celulares y audifonos al especialista.
Las personas, mouse, ventilador, teclado, muebles y demas categorias conservan
el detector general. El codigo impide delegar personas mediante este perfil.

## Datos y entrenamiento

- 403 imagenes de entrenamiento de Open Images, con 928 cajas de siete clases.
- 144 imagenes de validacion publica, con 239 cajas: personas, celulares, mouse,
  audifonos, ventiladores, teclados y controles. Las cantidades por clase varian;
  solo hay nueve cajas de controles y esa clase no se adopto del especialista.
- 26 capturas privadas reservadas para diagnostico, ninguna usada para entrenar.
- Autoria, licencia, URL y cajas oficiales se conservan en
  `backend/datos/fase_02/openimages/manifest.json`. Las imagenes ocupan 130.6 MB.
- Se excluyeron grupos y representaciones, se unificaron cajas casi duplicadas
  de Person/Man/Woman y se comprobo que no hubiera imagenes identicas entre train
  y val. Tampoco se comparten autores identificados entre las dos particiones.
- Se inspecciono visualmente una muestra con las cajas superpuestas. No se afirma
  que todas las imagenes hayan sido revisadas individualmente por una persona.

Se uso batch 2, entrada 512, cuatro hilos, workers 0 y cache de imagenes desactivada.
El script requiere 3 GB de RAM libre y CUDA para iniciar; vigila RAM durante la
ejecucion y detiene ante disponibilidad menor de 300 MB. En la segunda etapa el
minimo muestreado de RAM libre fue 1493 MB y el RSS pico muestreado 2505 MB.
No se cerraron aplicaciones del usuario desde el agente.

Checkpoint elegido: `modelos/precision_fase2/20261028_174527/weights/best.pt`.
Perfil con hash del checkpoint y decisiones: `modelos/precision_fase2/perfil_evaluado.json`.

## Resultados sobre las mismas 144 imagenes publicas

Confianza 0.40, coincidencia de clase e IoU >= 0.50; conteos por objeto:

| Clase | Antes: aciertos / referencias | Despues | Falsos antes | Falsos despues |
|---|---:|---:|---:|---:|
| Celular | 12/30 | 26/30 | 5 | 7 |
| Audifonos | 0/26 | 7/26 | 0 | 4 |
| Persona | 65/98 | 65/98 | 10 | 10 |
| Mouse | 18/23 | 18/23 | 7 | 7 |
| Ventilador | 2/25 | 2/25 | 0 | 0 |

La mejora de recuperacion tambien introduce falsos positivos: no se debe presentar
como ausencia de errores. En este conjunto la precision de celular pasa de 70.6%
a 78.8%, y su recuperacion de 40.0% a 86.7%. La precision de audifonos es 63.6%
y su recuperacion 26.9%; sigue siendo una clase que necesita mas datos y revision.

AP50 media de las siete clases: 0.3931 antes y 0.4988 combinando ambos. Es una
metrica propia sobre este subconjunto, no porcentaje de aciertos de la aplicacion
ni resultado del benchmark oficial Open Images. Los checkpoints y las clases se
seleccionaron con esta validacion: no es un test independiente de esa seleccion.

Las anotaciones de Open Images son parciales. Se ignoran predicciones de clases
sin cajas ni ausencia humana verificada, en vez de marcarlas como falsas. Las
predicciones en clases con cajas oficiales si se evaluan por localizacion. AP50
usa interpolacion de 101 puntos y candidatos con confianza >= 0.05. Esta conversion
no implementa todos los detalles de jerarquia/evaluacion oficial de Open Images.

Mediana de la llamada de inferencia, tras tres cuadros iniciales, sin otra tarea
de entrenamiento simultanea: general 22.20 ms, combinado 36.80 ms. No son FPS
completos de camara; el monitor mantiene su limite de 10 FPS.

## Comprobacion con las 26 capturas privadas

Revision de presencia por imagen hecha por el asistente, no referencia humana
certificada ni medida de localizacion de todas las cajas:

| Caso | Antes | Combinado |
|---|---:|---:|
| Persona presente y detectada | 26/26 | 26/26 |
| Audifonos presentes y detectados | 0/25 | 16/25 |
| Imagenes con falso celular | 4 | 0 |
| Ventilador presente y detectado | 2/25 | 2/25 |
| Mouse claramente presente y detectado | 0/4 | 0/4 |

Un mouse borroso y un ventilador casi totalmente tapado se excluyeron de sus
respectivos conteos. No hay celulares verdaderos en estas 26 fotos: la recuperacion
de celulares se comprueba en el conjunto publico, no en estas capturas privadas.
Las fotos de cada sesion estan correlacionadas y no representan otras habitaciones.
Las etiquetas generales equivocadas que no sean de las dos clases delegadas pueden
seguir apareciendo; no se ocultaron para aparentar una mejora.

## Uso

`PROBAR_PRECISION_MEJORADA.cmd` abre la webcam con el perfil combinado, limite de
10 FPS y captura automatica de candidatos. S foto, F caso para revisar, V video,
A activa/pausa captura automatica y Q salir.

Los accesos de telefono, camaras remotas y validacion ahora pasan el perfil
explicitamente. `PROBAR_YOLOE_AMPLIO.cmd` conserva el detector anterior para comparar.
La consola directa de `monitor_fase2.py` usa el general si no recibe
`--perfil-especialista`; no se reescribieron sus pesos.

La bateria completa del proyecto pasa 56 pruebas, incluidas coincidencia por IoU,
duplicados, clases sin verificar y conservacion de personas en la combinacion.

Prueba real del combinado en webcam: sesion `20261028_175538_d5a32737`, 90.38 s,
846 cuadros, 9.36 FPS, sin errores ni reconexiones. Procesamiento mediano 53.83 ms,
p95 60.49 ms, RSS pico muestreado 1531.9 MB y RAM libre minima muestreada 1841.5 MB.
VRAM PyTorch asignada maxima 212.3 MB y reservada 318 MB; no incluye todo el contexto
CUDA. Se comprobaron siete parejas de fotos y todos los 150 cuadros del MP4 a
10 FPS, 15 segundos. Esta sesion no demuestra estabilidad de varias horas. La
prueba de 15 minutos previa corresponde al detector general sin especialista.

## Lo que todavia requiere trabajo

El mouse sostenido de perfil o por debajo, el ventilador parcialmente visible y el
peine siguen pendientes. El peine no estaba entre las clases boxables seleccionadas.
Hacen falta ejemplos nuevos y variados de esas situaciones para otro entrenamiento;
las 26 capturas de diagnostico deben permanecer fuera del entrenamiento.
Esta mejora no valida armas, violencia, horas de uso ni las camaras de los companeros.

Fuentes y reproducibilidad:

- [Open Images: descarga oficial y formato de anotaciones](https://storage.googleapis.com/openimages/web/download_v7.html).
- `backend/datos_basicos_publicos.py`: seleccion acotada de train, atribuciones e imagenes.
- `backend/entrenar_basicos_fase2.py`: entrenamiento con limites de recursos.
- `backend/evaluar_basicos_fase2.py`: comparacion comun por cajas y verificaciones.
- Informes JSON: `backend/datos/fase_02/openimages/evaluacion_actual.json`,
  `evaluacion_candidato_40.json`, `evaluacion_combinado.json` y `evaluacion_privada_combinado.json`.

La seleccion de train se limita al inicio de un CSV ordenado, por presupuesto de
descarga; no es una muestra aleatoria representativa de todo Open Images. Los
metadatos se leyeron en streaming y se conservaron solo las atribuciones elegidas.
