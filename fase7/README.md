# Fase 7 — Entrenamiento y evaluación de IA

Esta carpeta contiene el trabajo autónomo de la Fase 7, en la rama
`Joel/fase7-entrenamiento`. El modelo actual del monitor permanece intacto.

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

## Alcance de la fase

El objetivo principal es apoyar alertas de **asaltos y robos, violencia letal asociada al robo, emergencias cardíacas y accidentes infantiles en casa**. La IA busca señales observables: armas, acciones agresivas, caídas/desplomes y proximidad a zonas de riesgo. No diagnostica infartos ni confirma muerte, delito o intención. Véase la [matriz de alcance y plan de datos, sección 15](INFORME_TECNICO_FASE7.md#15-alcance-principal-corregido-y-plan-de-evaluación). Los ensayos R3D-18 son únicamente un componente auxiliar de agresión física.

## Qué se entrenó: subexperimento de agresión física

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

## Resultado V2 y próximos pasos

V2 concluyó en Colab CPU (48 épocas, mejor época 18). Disminuyeron las falsas
alarmas, pero en la prueba histórica el recall cayó de 84 % a 44 %. Ambos
candidatos quedan experimentales, sin activación. Se priorizarán los datos
de asaltos/armas y caídas/desplomes, y escenarios domésticos seguros.
Continuar en el mismo cuaderno operativo de Colab, sin sobrescribir pesos
ni resultados. Ver secciones 14 y 15 del informe.

## Siguiente ejecución: seguridad integral

64 clips GMDCSA24 para caída/actividad cotidiana, separados por participante, y 60 imágenes sintéticas CCTV con cajas de armas visibles. Los datos y las herramientas se almacenan privadamente en Drive; el lote de agresión física sigue en Supabase. Compresión GMDCSA: 445,23 → 163,99 MB; 14 originales preservados. Véase [la sección 16 del informe](INFORME_TECNICO_FASE7.md#16-expansión-a-seguridad-integral-primer-lote-de-caídas-y-armas-02122026).

El siguiente bloque de Colab entrena un candidato de caída basado en YOLO26n-pose y otro YOLO26n para armas visibles; CPU o GPU. Son pilotos, no una solución validada de asaltos, infartos, muertes o accidentes infantiles. Las reglas de zona son pruebas funcionales, no una certificación de seguridad.

**Audio SESA:** 585 clips, lote de 26,25 MB; se completó un primer ensayo CPU de sonido compatible con disparo (19/21 positivos, 1/84 falsas alarmas en test). No se permite afirmar detección de eventos reales sin evaluación continua. Véase sección 16.4 y `CONTINUAR_COLAB.md`.

## Resultado del piloto integral en Colab

El 02/12/2026 finalizaron las tres etapas: audio (19/21 positivos, 1 FP), caída (6/8 positivos, 1 FP) y arma (2/9 positivos, 0 FP). La sensibilidad de arma sintética fue 22,22 % y la caída tampoco cumplió el objetivo de recall de validación. Ninguno se activa en el monitor. Véase [sección 17](INFORME_TECNICO_FASE7.md#17-resultados-de-la-ejecución-integral-en-colab-02122026). No repetir los tres entrenamientos; siguiente hito: datos de armas anotados y cobertura de pose.

## Siguiente candidato de armas con grabaciones anotadas

Se prepararon 272 cuadros de 68 grabaciones académicas actuadas UCLM, separados por sujeto, con 168 cajas de armas y 104 negativos. El ZIP privado de Drive mide 41,33 MB. Nuevo piloto independiente de YOLO26n, sin resultados aún. Ver [sección 18](INFORME_TECNICO_FASE7.md#18-siguiente-candidato-de-armas-grabaciones-académicas-anotadas-uclm) y el bloque de continuación en Colab.

**Resultado UCLM:** 15 épocas CPU; test por cuadro 37/64 positivos y 8/40 negativos con alarma; por grabación muestreada 15/16 positivas, pero 7/10 negativas con alarma. No cumple el requisito de validación. Véase sección 19 del informe; conservar el candidato sin integrar.

## Segundo candidato de caídas

100 videos CAUCAFall v5 de 10 sujetos (50 caídas simuladas, 50 actividades normales). Particiones 60/20/20 por participante; compresión 135,04 a 76,13 MB sin reducción de resolución o FPS. Extractor YOLO26n-pose V2 con geometría de caja de respaldo, seis pruebas aprobadas. Candidato y calibración sólo en validación; entrenamiento pendiente. Véase sección 20 y CONTINUAR_COLAB.md. No constituye diagnóstico de infarto ni evaluación de incidentes infantiles.

**Resultado CAUCAFall V2:** GPU, 75,31 s; 100/100 clips con cobertura mínima. Regresión logística elegida en val (9/10 positivos, 0/10 FP), test 8/10 positivos y 0/10 FP. Dos caídas hacia delante omitidas. Se conserva como candidato experimental sin integrar. Véase sección 21.

## Evaluación de cierre (candidatos congelados)

La [última celda de Colab](CONTINUAR_COLAB.md#evaluación-final-de-candidatos-congelados) evalúa audio por ventanas, caídas por ventanas y transferencia CAUCAFall–GMDCSA, y arma sobre 26 grabaciones completas UCLM (182,56 MB de ZIP dividido en dos partes privadas). No se reentrena ni se reajustan umbrales sobre el test. Un primer diagnóstico local de audio pasó de 1 a 5 falsos positivos con 19/21 positivos detectados; fue reproducido en Colab con scikit-learn 1.6.1. Véase el cierre registrado al final de este README. Las 22 pruebas nuevas del evaluador y correlador pasaron. Véase [sección 22](INFORME_TECNICO_FASE7.md#22-evaluación-de-cierre-y-preparación-de-fase-8-02122026) (32 figuras acumuladas) y el [contrato experimental de Fase 8](CONTRATO_INTEGRACION_FASE8.md). El correlador solo presenta solicitudes de revisión humana, no reconoce delitos ni diagnostica emergencias médicas. No se modifica el monitor ni se fusiona con main.

## Cierre técnico académico — 02/12/2026

Se completó la evaluación de los 215 archivos en GPU en 238,04 s de procesamiento. Predicciones exportadas y métricas recalculadas: audio 19/21 positivos y 5/84 FP; CAUCAFall ventanas 9/10 positivos y 2/10 FP; transferencia GMDCSA ventanas 26/32 y 5/32 FP. Armas: 16/16 grabaciones positivas con alarma temporal, pero 10/10 negativas con alarma (9/10 con persistencia). **No se activa ningún candidato.** Informe actualizado a 32 figuras en [sección 23](INFORME_TECNICO_FASE7.md#23-resultados-finales-y-decisión-de-cierre-02122026), con evidencias y recálculo reproducible. Se cierra el prototipo académico; la validación independiente y los objetivos específicos sin datos quedan abiertos antes de producción. La Fase 8 dispone de un contrato de revisión humana, no una autorización de despliegue.
