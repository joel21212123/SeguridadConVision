# Fase 7 — Videos comprimidos y entrenamiento reproducible

**Flujo vigente:** almacenamiento privado en Supabase, descrito en
`SUPABASE_FASE7.md`, con el cuaderno `ENTRENAR_VIDEOS_SUPABASE.ipynb`.
La preparación y los ensayos siguientes documentan el lote inicial; Drive
se conserva como respaldo histórico.

Objetivo: preparar datos para entrenar y evaluar la IA de Seguridad con Visión,
conservando espacio y dejando candidatos aislados para su integración en Fase 8.
Las fases de cámaras, aplicación, base de datos y alertas mantienen su trabajo
actual. No se cambia el monitor ni se activa un modelo nuevo.

## Primer lote: peleas

Fuente de los autores: https://github.com/seymanurakti/fight-detection-surv-dataset
Revisión: `ff83b7c521e5ca4eb67a212cc42dbc54f39d6290`.
Contiene 300 clips: 150 peleas y 150 escenas sin pelea. Se conserva LICENSE,
README y videos.txt junto con el manifiesto de procedencia y hashes.
El repositorio publica licencia MIT; se mantiene su atribución y procedencia.
Este lote no incluye las categorías de armas, caídas ni audio de disparos.

## Compresión

`backend/preparar_videos_nube.py` utiliza FFmpeg y FFprobe instalados en el PATH.
No necesita GPU ni paquetes Python adicionales.

- H.264 con CRF 20, resolución y FPS originales. No se recortan los clips.
- Copia las pistas de audio sin recodificarlas. Si el contenedor no admite
  alguna pista, el proceso falla y no crea un lote completo para subir.
- Verifica decodificación completa, número de cuadros, FPS, tamaño, duración y
  características de audio. La prueba automatizada verifica también los bytes
  de audio de una conversión sintética.
- Calcula SSIM contra el original al mismo tamaño, con mínimo 0,97.
- Si el candidato pesa más o no cumple SSIM, conserva una copia idéntica del
  original. Nunca borra ni reemplaza los archivos de entrada.
- SSIM es una comprobación de similitud visual, no una garantía de precisión.
  La compresión debe evaluarse con el detector correspondiente antes de usar
  datos nuevos de armas pequeñas o señales acústicas.
- Los MP4 se empaquetan sin volver a comprimirlos dentro del ZIP.

Ejemplo desde la carpeta `fase7` en Windows:

```powershell
.\.venv\Scripts\python.exe backend/preparar_videos_nube.py D:\Datos\peleas D:\Datos\peleas_h264 --zip D:\Datos\peleas_entrenamiento_h264_v1.zip
```

Los directorios de entrada y salida deben ser distintos; la salida debe ser nueva.
No se puede reanudar una carpeta parcial: use otra salida y conserve los originales.

## Separación de datos

`manifest.json` asigna las particiones por fuente original, antes de cualquier
entrenamiento. Los clips de una misma fuente conservan la misma partición.
Se preserva el test histórico del clasificador; la validación sale del antiguo
train. El conjunto de prueba histórico ya se ha consultado en el proyecto y
no equivale a una evaluación externa nueva.

Resultado de revisar videos.txt: 212 train, 15 validación, 42 test y 31 excluidos.
De los excluidos, 30 no tienen fuente identificada y `nofi022` tiene dos fuentes
contradictorias. No se adivina cuál corresponde. Los 300 clips se conservan para
revisión, pero sólo 269 se asignan al entrenamiento o evaluación.
Esta separación no descarta por sí sola duplicados visuales publicados bajo
URLs distintas. Falta ampliar datos y revisar duplicados y etiquetas.

## Nube y uso para entrenamiento

Carpeta creada: https://drive.google.com/drive/folders/12KsVFfhlJzXrW49xcmcV49M7YingRcHq

Se utiliza Drive como almacenamiento; el ZIP se extrae en el disco temporal de
la máquina de entrenamiento. No se descargan los videos en cada época ni se
guardan miles de imágenes extraídas. Los resultados se guardan aparte en Drive.
La cuenta debe disponer de espacio para los archivos; el proceso no compra planes.

Abra `ENTRENAR_VIDEOS_DRIVE.ipynb` con Google Colab y ejecute las celdas en orden.
El usuario debe autorizar el montaje de su Drive en Colab. El notebook comprueba
hashes, extrae los paquetes y utiliza una referencia ligera que puede entrenar
con CPU. La ejecución en la sesión web de Colab requiere ese paso del usuario;
las pruebas locales no demuestran que se haya ejecutado allí.

`backend/entrenar_peleas_manifiesto.py` reutiliza los rasgos de flujo óptico del
proyecto. Ajusta una referencia lineal con train, elige umbral sólo con validación
y evalúa test sin ajustar con sus resultados. Guarda matriz de confusión,
precisión, recuperación y F1. Los puntajes lineales no son probabilidades.
Es una referencia reproducible, no un detector avanzado de acciones.

Ejecutar localmente, en un entorno separado del monitor si se instalan dependencias:

```powershell
python -m pip install -r backend/requirements-videos.txt
python backend/entrenar_peleas_manifiesto.py D:\Datos\peleas_h264 D:\Modelos\candidato_nuevo
```

## Entrega a Fase 8

Entregar el modelo candidato, parámetros, versión del dataset, métricas,
dependencias e instrucciones. Comparar con el modelo actual sobre las mismas
cámaras, medir falsas alarmas y omisiones por evento, latencia y memoria.
La integración debe conservar una versión anterior para poder revertir.
Preparar o comprimir datos no cierra la Fase 7 ni valida las otras categorías.

## Ejecución comprobada en este entorno

- 300 videos decodificados y verificados: 91.539.597 bytes originales pasan a
  85.973.151 bytes; ahorro del 6,08 %. El ZIP pesa 86.338.495 bytes e incluye
  metadatos, licencia y manifiesto. Los clips ya venían comprimidos en H.264.
- 215 conversiones redujeron tamaño; en 85 se conservó el original más pequeño.
  El menor SSIM de los candidatos fue 0,982593. No se cambió la resolución.
- En 24 clips (12 positivos y 12 negativos, muestra ordenada no aleatoria), el
  modelo histórico mantuvo su decisión antes y después de la compresión.
  Esto no demuestra equivalencia para todos los clips ni para otros detectores.
- Pasaron seis pruebas automatizadas de compresión, preservación de originales
  y audio, rechazo de archivos rotos, hashes y separación de fuentes.
- Se comprobó un entrenamiento local de referencia con 212 train, 15 val y
  42 test. El umbral elegido por F1 en validación fue 0,25. En test: 25 VP,
  2 VN, 15 FP y 0 FN; precisión 0,625 y recuperación 1,0.
  **Genera falsas alarmas en 15 de 17 negativos: no integrar este candidato.**
  El conjunto de validación es pequeño (11 positivos y 4 negativos) y F1 solo
  no penaliza suficientemente las falsas alarmas en escenas normales.
- La prueba verifica que los datos comprimidos sirven de entrada y que se
  pueden generar métricas. No demuestra que el modelo sea adecuado para
  vigilancia. Fase 8 debe recibir un candidato mejor y probado en cámaras.
- La ejecución se realizó en este entorno, no en una laptop del equipo ni en
  una sesión web de Colab. El notebook queda preparado para reproducirla.

Los resultados detallados están en `evidencias_fase7/`. El modelo de referencia
actual del monitor permanece intacto; el ensayo se guarda por separado.
