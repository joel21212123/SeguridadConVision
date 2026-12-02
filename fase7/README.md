# Fase 7 — Entrenamiento y evaluación de IA

Esta carpeta contiene el trabajo autónomo de la Fase 7, en la rama
`codex/fase7-entrenamiento`. El modelo actual del monitor permanece intacto.

## Colab: ejecutar el candidato de video

Abra **ENTRENAR_COLAB.ipynb** desde su copia en Drive o importe el archivo a Colab.

1. Seleccione Entorno de ejecución → Cambiar tipo de entorno de ejecución → GPU
   T4, si Colab la ofrece. No se garantiza disponibilidad gratuita de GPU. Si no
   está disponible, el cuaderno continúa usando CPU (más lento).
2. Ejecute todas las celdas y autorice a Colab a montar su Drive.
3. El notebook lee el acceso temporal desde la carpeta privada
   `SeguridadConVision_Entrenamiento/fase7`. El archivo de acceso está separado
   del notebook y de GitHub; sólo permite leer el dataset y caduca en 24 horas.
4. Los videos se descargan de Supabase y se verifican por SHA256. El modelo,
   los rasgos reanudables y los informes se guardan en la subcarpeta `resultados`
   y `cache` de esa carpeta de Drive.

El notebook incluye el código necesario: no pide acceso al repositorio privado.
Si la instalación de paquetes pide reiniciar la sesión, reiníciela y ejecute
desde la primera celda. Si el acceso caducó, renueve el token de lectura según
`SUPABASE_FASE7.md`. No publique el archivo de acceso.

## Qué se entrena

Se prueba **R3D-18 preentrenado en Kinetics-400** como extractor congelado. Se
entrena una cabeza clasificadora para pelea/no pelea; no se ajustan todas las
capas del extractor. Es un candidato distinto de la referencia de flujo óptico.
Usa 16 cuadros por clip, transformación oficial y una caché de rasgos para
reanudar después de una interrupción de Colab.

La media y escala se ajustan sólo con train. La época y el umbral se seleccionan
con validación usando exactitud equilibrada y penalización de falsos positivos;
test no se utiliza para elegir parámetros. Ningún resultado activa el modelo
en el monitor. La GPU sólo se usa para extraer rasgos; la cabeza pequeña se
entrena en CPU sobre esos rasgos.

Dataset inicial: 300 videos, 212 train, 15 validación y 42 test. Se conservan,
pero excluyen, 31 clips con fuente ausente o ambigua. Los grupos se separan por
fuente. El test histórico ya se consultó en el proyecto: falta una prueba nueva
con cámaras y grabaciones externas.

Se comprobó en este entorno la carga de pesos oficiales, la inferencia y una
ejecución completa con seis clips y tres épocas. Esa prueba pequeña sólo valida
el código; no mide precisión representativa. Posteriormente se completó el
entrenamiento en Colab CPU: 269 clips procesados, 36 épocas y mejor época 6.
En test, R3D-18 alcanzó 75 % de precisión, 84 % de recall y 71,41 % de
exactitud equilibrada, con 7 falsos positivos y 4 falsos negativos. El modelo
sigue siendo experimental, pendiente de validación externa.

Los resultados deben compararse con el modelo actual, especialmente falsas
alarmas y omisiones. Antes de Fase 8 faltará medir también latencia y memoria
en las cámaras objetivo. Este lote no entrena armas, caídas ni audio de disparos.

Modelo oficial: https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.video.r3d_18.html
Límites de Colab: https://research.google.com/colaboratory/faq.html

## Otros archivos

- [Informe técnico acumulativo de la Fase 7](INFORME_TECNICO_FASE7.md): metodología, errores, correcciones, métricas, figuras vectoriales y siguientes pasos.
- `figuras/`: gráficas SVG generadas a partir de las evidencias.

- `SUPABASE_FASE7.md`: almacenamiento, accesos, descarga y revocación.
- `VIDEOS_NUBE_FASE7.md`: preparación y compresión del primer lote.
- `ENTRENAR_VIDEOS_SUPABASE.ipynb`: referencia histórica de flujo óptico.
- `evidencias_fase7/`: resultados y comprobaciones de preparación.
- `backend/`: descarga, compresión y entrenadores.

## Segunda iteración: R3D-18 V2

Ejecute [ENTRENAR_COLAB_V2.ipynb](ENTRENAR_COLAB_V2.ipynb) después del ensayo V1.
Incorpora 230 clips AIRTLab de 115 escenas, con negativos difíciles; ambas
cámaras de una escena permanecen en una única partición. Se descargan de
Supabase mediante el acceso privado adicional `acceso_airtlab_24h.json`. Si
los datos están en caché, no se necesita volver a descargarlos.

Se conservan los pesos V1 y su caché; se ajusta otra cabeza con 342 clips train
y 55 val. Se comparan los dos candidatos en las dos pruebas (42 histórica y
60 AIRTLab) sin usar test para seleccionar época o umbral. Los resultados
quedan en Drive bajo `resultados_v2/`. El lote AIRTLab consta de escenas
actuadas; no reemplaza la evaluación de cámaras reales. Véase la sección 13
del informe para preparación, compresión, resultados de control y límites.
