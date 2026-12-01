# Primera prueba: webcam y objetos basicos

## Evaluacion de rendimiento y errores

Nuevo acceso: `VALIDAR_DETECCION.cmd`, sesion de tres minutos con informe al cerrar.
En YOLOE, S guarda un ejemplo y F guarda un error observado, con imagen original,
anotada y predicciones en `backend/datos/fase_02/evaluaciones/<sesion>/`.
Los nuevos ejemplos ya no van a la carpeta de capturas del script anterior.
Consulta `VALIDACION_FASE_2.md` para el protocolo y las limitaciones de las metricas.

## Prueba de vocabulario amplio

Abre `PROBAR_YOLOE_AMPLIO.cmd` para ejecutar `yoloe-11s-seg-pf.pt`, descargado
del repositorio oficial ultralytics/assets. Conserva su vocabulario incorporado de
4585 categorias; no se llama a set_classes ni se limita la busqueda a 12 etiquetas.
Las etiquetas que no tienen traduccion local se muestran en ingles.
Usa webcam 0, entrada 640, confianza 0.40 y limite de 15 ciclos por segundo.
Q o ESC cierra; S guarda una foto original y otra con detecciones.

Prueba funcional del 19 de octubre de 2026: 12 llamadas despues de tres de
calentamiento con webcam 640 x 480, dispositivo cuda:0, mediana 20.34 ms por
llamada, pico de memoria asignada por PyTorch 246.3 MB y reservada 332 MB.
No incluye toda la RAM, el contexto CUDA ni una sesion prolongada. No se guardaron
imagenes ni se midio precision. Informe: backend/datos/fase_02/benchmark_yoloe_pf.json.

## Prueba alternativa con YOLOE-11s

Abre `PROBAR_YOLOE.cmd`. Usa la webcam 0 a 640 x 480, entrada de IA de 640,
confianza 0.40 y un limite de 15 ciclos por segundo. El limite no garantiza 15 FPS.
Q o ESC cierra la ventana; S guarda una imagen original y otra con detecciones en
`backend/datos/fase_02/capturas`. No se graba video automaticamente.

Categorias: persona, audifonos de diadema, audifonos pequenos, celular,
control remoto, teclado, mouse, laptop, silla, mesa, botella y mochila.
El archivo `yoloe-11s-basicos.pt` contiene categorias configuradas a partir del modelo
preentrenado; no es un modelo entrenado con ejemplos propios. Las categorias se
prepararon una vez con MobileCLIP para evitar cargar el codificador en cada inicio.

Prueba de rendimiento del 19 de octubre de 2026: ambos modelos procesaron las mismas
12 imagenes de webcam, despues de tres llamadas de calentamiento, en `cuda:0`.
Mediana de llamada completa: YOLO11n 12.80 ms; YOLOE-11s 16.60 ms.
Memoria reservada por PyTorch: 88 MB y 144 MB respectivamente. Estos valores no
incluyen toda la memoria del proceso ni la memoria del contexto CUDA, y no son una
garantia de consumo durante sesiones prolongadas. El informe completo se encuentra
en `backend/datos/fase_02/benchmark_yoloe.json`.
No se guardaron imagenes durante esa medicion. No mide exactitud, porque no hay
etiquetas de referencia. Para comparar confusiones, muestra los mismos objetos,
posiciones, distancias y condiciones de luz a cada modelo.

## Verificacion de instalacion (19 de octubre de 2026)

- Python 3.11.9; PyTorch 2.11.0+cu128 y torchvision 0.26.0+cu128.
- Ultralytics 8.4.183; OpenCV 5.0.0; modelo YOLO11n descargado.
- CUDA disponible; calculo matricial en RTX 3050 completado.
- Webcam 0 abierta a 640 x 480; inferencia real confirmada en `cuda:0`.
- Una imagen produjo una deteccion y unos 6.1 ms de inferencia.
  Es una comprobacion funcional, no una medicion de FPS completos ni de precision.
- `pip check` sin incompatibilidades; las cinco pruebas de reglas pasan.
- Versiones completas guardadas en `requirements-local-lock.txt`.
- La prueba de webcam no guardo imagenes ni videos y libero la camara al terminar.

## Uso

Abre `PROBAR_CAMARA.cmd` con doble clic. Se usa el entorno `.venv` de esta carpeta,
el modelo `yolo11n.pt`, la webcam 0 y confianza minima de 0.40.
Pulsa Q con la ventana del video seleccionada para salir.

Prueba una persona, silla, celular, laptop, teclado, mouse, mochila y botella.
Muestra primero un objeto por vez, con buena luz, y luego cambia distancia y angulo.
Anota objetos confundidos, detecciones que parpadean y objetos que no reconoce.
Las etiquetas iniciales del modelo estan en ingles.

Esta prueba no graba video ni guarda fotografias. No detecta asaltos ni disparos.
Una confianza de 0.40 es un punto de partida, no una medida de precision validada.

Para repetir las pruebas unitarias, abre PowerShell en esta carpeta:

```powershell
Push-Location backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
Pop-Location
```

La instalacion GPU usa el indice oficial https://download.pytorch.org/whl/cu128.
Las dependencias del proyecto se instalan con:

```powershell
.\.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-ia.txt
```
