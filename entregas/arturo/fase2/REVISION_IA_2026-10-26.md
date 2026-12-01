# Revision de errores y mejoras evaluadas

El asistente inspecciono visualmente 21 capturas del 23/10 y cinco fotos de otra
sesion, por encargo de Arturo. Las referencias se registran como revision de IA,
sin atribuirlas al usuario ni convertirlas en etiquetas humanas verificadas.

## Hallazgos

La persona, los audifonos y un ventilador son visibles en las 21 capturas iniciales.
Hay un mouse claramente visible en dos y un peine en una. La imagen 9a5b9b0fb264
contiene un objeto borroso: se excluyo de la evaluacion de mouse. No hay celulares
visibles en esas capturas. El pelo no es una peluca y el cuello de la camiseta no
es una banda electronica. Las cajas sobre estas partes requieren revision.

Evaluacion por **presencia de clase en cada imagen**, confianza >= 0.40:

| Configuracion | Persona | Ventilador | Audifonos | Mouse | Peine | Imagenes con falso celular |
|---|---:|---:|---:|---:|---:|---:|
| YOLOE11s PF, actual, 640 | 21/21 | 1/21 | 0/21 | 0/2 | 0/1 | 2/21 |
| YOLOE11m PF, 640 | 21/21 | 11/21 | 0/21 | 0/2 | 0/1 | 2/21 |
| YOLOE11s PF, 960 | 16/21 | 0/21 | 0/21 | 0/2 | 0/1 | 0/21 |
| YOLOE11m PF, 960 | 4/21 | 0/21 | 0/21 | 0/2 | 0/1 | 0/21 |
| YOLOE26s PF, 640 | 21/21 | 0/21 | 0/21 | 0/2 | 0/1 | 0/21 |
| YOLOE11s con referencias visuales locales | 21/21 | 0/21 | 0/21 | 1/2 | 0/1 | 0/21 |

Estos numeros no son precision general, mAP ni validacion de localizacion. Una
clase presente se cuenta una vez por imagen; no se evaluan todas las clases de
fondo ni el numero de objetos. No hay ejemplos positivos de celular, por lo que
reducir falsos celulares no demuestra conservar su capacidad de reconocerlos.
Las 21 fotos estan correlacionadas y fueron seleccionadas por sospechas de error.

Las cinco fotos de otra sesion tampoco respaldaron el cambio: el perfil visual
no encontro ninguno de los dos mouse ni los cuatro audifonos visibles. El modelo
actual encontro la persona en 5/5, ventilador en 1/4 evaluables y produjo dos
falsos celulares. Se excluyo un ventilador casi totalmente tapado. Se reservo esa
sesion para evaluacion en su manifiesto; no debe usarse posteriormente para entrenar.

## Decisiones

- Se conserva YOLOE11s PF a 640 y confianza 0.40. No hay evidencia suficiente para
  afirmar que los candidatos ensayados mejoran de forma general estos objetos.
- Se descartan como sustitutos el vocabulario textual limitado, la entrada 960,
  las referencias visuales locales y el nuevo YOLOE26s PF. El modelo nuevo se
  descargo de Ultralytics; es un experimento local, no el modelo predeterminado.
- Desactivar la supresion entre clases recupero algunos ventiladores pero tambien
  anadio etiquetas falsas; tampoco se adopta. El mediano recupera mas ventiladores
  en la escena inicial, pero sigue omitiendo otros objetos y genera mas clases
  dudosas; continua disponible para comparacion.
- No se entreno con este conjunto pequeno y reservado para evaluacion. Hacen falta
  ejemplos nuevos y variados, incluidos celulares y controles reales, diferentes
  fondos, distancias e iluminacion. Las etiquetas se deben revisar antes de entrenar.

El proximo entrenamiento tendra que compararse contra estas evidencias reservadas
y contra otra sesion de prueba independiente. Memorizar estas fotos no seria una
mejora demostrada de reconocimiento.

## Mejora implementada en el monitor

Los accesos del telefono y de camaras remotas activan `--captura-automatica`.
El monitor selecciona cambios de etiqueta o confianza baja persistente y ademas
guarda una muestra cada 60 segundos. Las muestras periodicas permiten revisar
omisiones y errores estables que no producen cambios de etiqueta.

El limite total es 20 capturas automaticas por sesion, con separacion minima de
15 segundos. Cada ejemplo conserva original, anotada, predicciones y motivo.
No se etiqueta automaticamente como error verdadero. A activa/pausa y F permite
guardar un caso manual. Un corte de fuente reinicia la comparacion temporal; un
fallo al guardar pausa las capturas sin interrumpir intencionadamente la deteccion.
Esta mejora facilita revisar datos; **no cambia los pesos ni corrige por si sola
las clasificaciones equivocadas**.

`MONITOREAR_ERRORES.cmd` abre una observacion de webcam de 15 minutos con esa
seleccion automatica. No inicia grabacion MP4 por defecto; V permite iniciarla.

Integracion validada con emisor sintetico HTTP durante 70 segundos: 666 cuadros,
9.5 FPS, foto, muestra automatica y MP4 de ocho segundos. No se utilizaron camaras
personales en esa prueba. La bateria completa paso 37 pruebas.

## Prueba de estabilidad finalizada

Webcam local, YOLOE11s PF, CUDA, 640 x 480, objetivo 10 FPS, sin guardar fotos ni
video: sesion `20261026_214230_77daaf63`. Completo 900.65 segundos (15 minutos),
8891 cuadros procesados, 9.87 FPS, sin errores ni reconexiones. Termino por tiempo
y libero la camara. Procesamiento mediano 47.42 ms, p95 50.46 ms; recepcion local
a resultado mediana 78 ms, sin incluir tiempo previo a la recepcion.

RSS maximo muestreado 1149.2 MB, VRAM PyTorch asignada maxima 198.3 MB y reservada
374 MB. El RSS de los ultimos cinco minutos estuvo entre 247.3 y 248.2 MB; las
variaciones del conjunto residente de Windows no equivalen al total de memoria
comprometida y no prueban por si solas ausencia de fugas. La RAM libre minima del
sistema fue 43.6 MB y al final rondaba 2991.5 MB. No se cerraron programas del usuario.
Lectura puntual de GPU durante la prueba: 57 grados C, 38% de uso y 474 MiB
globales; no es un pico ni una serie de temperatura.

Durante parte de la sesion se ejecutaron comparaciones y una integracion sintetica
en la misma GPU. Esta prueba demuestra continuidad con esa carga mixta; no es un
benchmark aislado del modelo. No valida varias horas, cortes de Internet, ZeroTier,
las camaras de los companeros ni precision de objetos. El telefono no respondia
al iniciar la prueba y no se uso como fuente de esta medicion.

Informe completo: `backend/datos/fase_02/evaluaciones/20261026_214230_77daaf63.json`.

## Archivos de la auditoria

Referencias: `backend/datos/fase_02/referencias_presencia_asistente.json`.
Resultados: `backend/datos/fase_02/revision_asistente_resultados.json`.
`backend/revision_asistente_fase2.py` recalcula las cuentas desde las predicciones
guardadas. Los ensayos conservaron originales y predicciones, sin modificar las
etiquetas como revisadas por el usuario. Los tiempos nuevos no comparan modelos
aislados: parte de los experimentos coincidio con la prueba de webcam.

Documentacion del fabricante consultada para los modos de texto y referencia visual:
https://docs.ultralytics.com/models/yoloe/ . Los resultados de este informe son
mediciones locales, no resultados inferidos de esa documentacion.
