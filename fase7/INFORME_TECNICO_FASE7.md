# Seguridad con Visión
## Informe técnico — Fase 7: entrenamiento y evaluación de IA

**Responsable:** Cristopher Saldaña  
**Rama:** `Joel/fase7-entrenamiento`  
**Última actualización:** 2 de diciembre de 2026 (hora de Perú)  
**Estado:** cierre técnico académico completado; candidatos experimentales no autorizados para producción.

Este documento reúne las decisiones, implementaciones, pruebas, errores, correcciones y evidencias de la Fase 7. Las secciones 1–22 conservan la secuencia histórica de trabajo; sus pendientes de ejecución quedan resueltos en la sección 23 cuando corresponde. Se mantiene el modelo actual sin cambios: la evaluación final no autoriza activar los candidatos en producción.

## 1. Objetivo y alcance

Mejorar la capacidad del sistema para reconocer objetos y posibles situaciones de riesgo en video, reduciendo falsas alarmas y omisiones mediante datos etiquetados y evaluación reproducible. Se busca aprovechar recursos gratuitos, limitar el tamaño de almacenamiento y evitar interferir con el trabajo de las demás fases del equipo.

**YOLO26** es la familia de detección de objetos adoptada para el proyecto. La clasificación temporal de peleas se aborda como una tarea complementaria: reconocer un objeto en un cuadro aislado no basta para determinar si existe una agresión. Por eso se preparó un clasificador de secuencias R3D-18. No se ha entrenado YOLO26 con el lote de peleas; sus etiquetas son de clip completo, no cajas de objetos.

El alcance principal, aclarado por el responsable el 02/12/2026, comprende **asaltos y robos, hechos de violencia potencialmente letal asociados al robo, emergencias cardíacas y accidentes infantiles en el hogar**. Son objetivos de asistencia y alerta, no diagnósticos médicos ni determinaciones jurídicas. La matriz de requisitos y plan de datos se detalla en la sección 15.

Los dos primeros lotes cubren solamente **agresión física/no agresión** y constituyen un subexperimento complementario del módulo de seguridad. No sirven para confirmar robos, homicidios, infartos ni accidentes infantiles. No se continuará optimizando ese subexperimento en detrimento de los objetivos principales. Los detectores de objetos, las secuencias de desplome/caída, zonas de peligro y audio se prepararán y evaluarán por separado.

## 2. Arquitectura y herramientas

```mermaid
flowchart TD
    A[Clips de fuente documentada] --> B[Compresión y control de calidad]
    B --> C[Supabase Storage privado]
    B --> D[Catálogo PostgreSQL]
    C --> E[Google Colab: descarga y verificación]
    D --> E
    E --> F[Extracción temporal R3D-18]
    F --> G[Entrenamiento y evaluación]
    F --> H[Drive: caché de rasgos]
    G --> I[Drive: pesos e informes]
    I --> J[Validación previa a Fase 8]
```

| Herramienta | Función en la fase |
|---|---|
| Python | Preparación del dataset, descarga, entrenamiento, métricas y pruebas. |
| FFmpeg / FFprobe | Codificación H.264, detección de propiedades y verificación de video/audio. |
| OpenCV y NumPy | Decodificación de cuadros y transformación de datos. |
| PyTorch 2.9.1 / Torchvision 0.24.1 | Pesos oficiales de R3D-18, extracción de rasgos y entrenamiento del clasificador. |
| Supabase Storage / PostgreSQL | Archivos privados, catálogo, procedencia, particiones, hashes y accesos. |
| Supabase Edge Functions | Autorización limitada y emisión de URLs firmadas de descarga. |
| Google Colab | Ejecución en servidores de Google con GPU si disponible o CPU. |
| Google Drive | Conservación de caché, resultados y pesos entre sesiones. |
| GitHub | Versionado del código, documentación, manifiestos y evidencias en `fase7/`. |

Supabase ofrece almacenamiento y base de datos; el cómputo de entrenamiento se realiza en Colab o una máquina local. No se contrató un plan de pago para este flujo. Las cuotas gratuitas de almacenamiento, transferencias y cómputo siguen aplicando.

## 3. Adquisición y control del dataset

Fuente inicial: [Surveillance Camera Fight Dataset](https://github.com/seymanurakti/fight-detection-surv-dataset), revisión `ff83b7c521e5ca4eb67a212cc42dbc54f39d6290`. Se descargaron 300 clips publicados por los autores, 150 de peleas y 150 de escenas sin pelea. Se conservan la licencia, las referencias originales y la documentación de procedencia. No se utilizan grabaciones personales del equipo como parte de este lote.

El archivo de fuentes `videos.txt` presentó 30 clips sin fuente y un clip (`nofi022`) con dos fuentes contradictorias. Se conservaron los archivos para revisión, pero se excluyeron del entrenamiento y de la evaluación. No se imputaron fuentes desconocidas.

| Partición | Clips | Finalidad |
|---|---:|---|
| Entrenamiento (train) | 212 | Ajustar los parámetros del candidato. |
| Validación (val) | 15 | Seleccionar época y umbral. |
| Prueba (test) | 42 | Evaluar el candidato con datos no usados para ajuste. |
| Excluidos | 31 | Procedencia desconocida o contradictoria. |
| **Total** | **300** | **269 utilizables para entrenamiento/evaluación.** |

Las particiones se asignaron por grabación de origen, de modo que sus fragmentos no se distribuyan entre train, val y test. El test es histórico y fue consultado en experimentos previos; aún se necesita un conjunto externo independiente, revisión de duplicados visuales con URLs distintas y más ejemplos negativos difíciles. El grupo de validación contiene 11 positivos y cuatro negativos, lo que limita la estabilidad de la selección de umbral.

La asignación se realiza calculando SHA256 de la URL fuente. Si el primer byte del hash es menor que 64, se conserva el grupo en test; para el resto, si el segundo byte es menor que 51 se asigna a val y, en caso contrario, a train. La etiqueta binaria se deriva de `fight/` (1) o `noFight/` (0). El manifiesto incluye rutas relativas, fuentes, etiquetas, propiedades audiovisuales, hashes originales y finales, tamaño y decisión de compresión.

![Figura 1. Distribución del dataset por partición.](figuras/01_particiones_dataset.svg)

*Figura 1. Distribución de los 300 clips, incluyendo los excluidos.*

## 4. Optimización de almacenamiento sin degradación excesiva

Se implementó [`backend/preparar_videos_nube.py`](backend/preparar_videos_nube.py) para generar copias H.264 sin reemplazar los originales. Se empleó CRF 20 y se estableció SSIM mínimo de 0,97. La conversión conserva resolución, número de cuadros, FPS y duración, y copia las pistas de audio sin recodificarlas cuando existen. Si el candidato comprimido no ahorra espacio o incumple el control de calidad, se conserva una copia del archivo original.

### 4.1 Procedimiento de compresión y empaquetado

1. Inspeccionar el video original con FFprobe (`-count_frames -show_streams -show_format -of json`) y validar una pista de video, FPS, cuadros, duración y características de audio.
2. Decodificar completamente el archivo original con FFmpeg. Cualquier error impide completar el lote.
3. Codificar a un archivo temporal separado con `libx264`, preset `medium`, CRF 20, formato de píxel `yuv420p`, dos hilos, FPS en modo `passthrough`, copia de audio y `faststart`.
4. Repetir inspección y decodificación del candidato. Deben coincidir tamaño de imagen, FPS, cantidad de cuadros y audio; la diferencia de duración permitida es como máximo 0,05 s.
5. Calcular SSIM con FFmpeg sobre el original y el candidato a igual resolución, sincronizando las marcas temporales. Si el candidato es mayor o SSIM es inferior a 0,97, copiar el original y registrar la causa.
6. Calcular SHA256 de los archivos, generar `manifest.json`, preservar documentación de fuentes y licencia, comprobar que no hay fuga entre particiones y crear ZIP con `ZIP_STORED` (los MP4 ya están comprimidos).

Ejemplo del comando de codificación que utiliza el script, sin modificar el original:

```bash
ffmpeg -v error -nostdin -n -i original.mp4 -map 0:v:0 -map '0:a?' -c:v libx264 -preset medium -crf 20 -threads 2 -pix_fmt yuv420p -fps_mode passthrough -c:a copy -movflags +faststart candidato.parcial.mp4
```

Para reproducir el lote completo, desde `fase7/` y con FFmpeg/FFprobe disponibles:

```powershell
python backend/preparar_videos_nube.py D:\Datos\peleas D:\Datos\peleas_h264 --crf 20 --ssim-min 0.97 --zip D:\Datos\peleas_h264_v1.zip
```

El directorio de salida debe ser nuevo y estar separado del original. El ZIP sólo se crea tras verificar el lote completo. Este método se inspira en la compresión de videos para almacenamiento y transmisión, pero no utiliza YouTube como alojamiento ni descarga sus videos mediante automatización.

### 4.2 Resultados de compresión

| Indicador | Resultado comprobado |
|---|---:|
| Clips verificados | 300 |
| Tamaño original | 91.539.597 bytes (91,54 MB) |
| Tamaño final de videos | 85.973.151 bytes (85,97 MB) |
| Reducción | 5.566.446 bytes (6,08 %) |
| Conversiones seleccionadas | 215 |
| Originales conservados por menor tamaño | 85 |
| SSIM mínimo observado en candidatos | 0,982593 |
| ZIP con metadatos, licencia y manifiesto | 86.338.495 bytes |

![Figura 2. Tamaño original y optimizado.](figuras/02_compresion.svg)

*Figura 2. Comparación de almacenamiento con la misma resolución y FPS.*

El ahorro fue moderado porque los archivos ya utilizaban compresión H.264. Se priorizó conservar los detalles visuales y temporales relevantes. En una muestra ordenada de 24 clips, 12 positivos y 12 negativos, el clasificador histórico mantuvo su decisión antes y después de comprimir (24/24). Esta comprobación no demuestra equivalencia en todos los clips ni en los futuros detectores de objetos pequeños.

Se superaron seis pruebas automatizadas relacionadas con la compresión, decodificación, preservación de originales y audio, hashes y separación de fuentes. Evidencias: [resumen de compresión](evidencias_fase7/compresion_resumen.json), [comparación de 24 clips](evidencias_fase7/comparacion_clasificador_24_clips.json) y [procedimiento completo](VIDEOS_NUBE_FASE7.md).

## 5. Almacenamiento seguro y descarga reproducible

Se creó el proyecto gratuito de Supabase `SeguridadConVision-Entrenamiento`, con el bucket privado `training-private` y el dataset versionado `peleas-v1`. Para respetar el límite por archivo del plan gratuito, el ZIP fue dividido en tres partes binarias de hasta 32 MiB. Se almacenó también el manifiesto. La ocupación total verificada de los cuatro objetos fue 86.657.062 bytes.

El catálogo PostgreSQL registra versión, etiquetas, fuente, partición, tamaño y SHA256, y distingue los resultados experimentales de los candidatos aceptables. Las tablas tienen RLS, sin acceso directo para usuarios anónimos o autenticados externos a la función. Los tokens aleatorios se limitan al dataset, operación y tiempo de validez; sólo el hash del token se almacena en la base de datos. Las URLs firmadas de descarga caducan a los diez minutos. La clave de servicio no se publica ni se incorpora al notebook o a GitHub; la autorización de subida inicial fue revocada.

### 5.1 Esquema diseñado en PostgreSQL

| Tabla | Contenido y función |
|---|---|
| `training_datasets` | Identificador de versión, nombre, fuente, revisión, hash del ZIP, resumen y estado (`staging`, `ready`, `retired`). |
| `training_artifacts` | Ruta del objeto, tamaño, SHA256, tipo, índice de parte y fecha de verificación; clave foránea al dataset. |
| `training_clips` | Un registro por clip: etiqueta 0/1, fuente, split, hash, tamaño y metadatos JSON. Clave primaria compuesta por dataset y ruta. |
| `training_runs` | Experimentos, modelo, métricas JSON, fecha y estado (`experimental`, `rejected`, `candidate`). |
| `training_access_grants` | Hash de la credencial, dataset autorizado, alcance `upload` o `read`, caducidad y estado activo. No contiene el secreto en claro. |

La relación de las cuatro tablas dependientes con `training_datasets` se define mediante claves foráneas. Se agregaron índices de búsqueda por dataset y partición, y restricciones para etiquetas, estados, tamaños, SHA256 y fuentes desconocidas. El bucket acepta los tipos requeridos y limita los objetos a 50.000.000 bytes. La migración está en `supabase/training_schema.sql`.

```mermaid
sequenceDiagram
    participant C as Colab
    participant F as Función training-access
    participant B as PostgreSQL
    participant S as Storage privado
    C->>F: Solicitud de descarga con token temporal
    F->>B: Verificar hash, alcance y caducidad
    B-->>F: Dataset ready y catálogo verificado
    F->>S: Solicitar enlaces firmados
    S-->>F: URLs temporales
    F-->>C: Partes, tamaños y hashes
    C->>S: Descargar partes en orden
    S-->>C: Archivos privados
    Note over C: Verificar y reconstruir ZIP
```

### 5.2 Carga inicial y consumo de almacenamiento

El paquete se dividió en partes de 32 MiB: 33.554.432, 33.554.432 y 19.229.631 bytes, más el manifiesto de 318.567 bytes. La función `training-access` verifica el hash SHA256 de un token temporal y sólo autoriza una subida de objetos previamente registrados mientras el dataset está en `staging`. Después de subir, se comprobó catálogo, tamaños y existencia de objetos; se marcó el dataset como `ready` y se desactivó la autorización de subida. A continuación se probó la descarga completa y su integridad. El resultado es un lote versionado, de lectura privada.

### 5.3 Descarga, integridad y almacenamiento temporal

El cliente [`backend/dataset_supabase.py`](backend/dataset_supabase.py) reconstruye el ZIP tras comprobar las partes, valida el SHA256 del paquete, extrae de forma controlada y comprueba el manifiesto y los 300 hashes. Si los datos locales son íntegros, reutiliza la caché sin conexión; esto evita transferencias repetidas y duplicación innecesaria de archivos temporales.

El cliente comprueba que la URL firmada sea HTTPS y pertenezca al proyecto, limita tamaño de cada objeto, verifica número y orden de las partes, impide rutas fuera del directorio de extracción y limita el tamaño descomprimido a 150 MiB. Descarga por bloques de 1 MiB, verifica bytes y SHA256 antes de aceptar cada parte y elimina archivos `.parcial`, las partes y el ZIP temporal cuando finaliza. Sólo se conserva el dataset verificado. La función y las versiones esperadas se documentan en `supabase/functions/training-access/` y `supabase/dataset_config.json`.

Para reproducir la descarga en una PC, se genera un token local (no publicado), se autoriza su hash mediante el SQL que muestra el script y se ejecuta:

```powershell
python backend/crear_acceso_dataset.py --token-file .env.training-token
# Ejecutar el SQL mostrado por el programa en el proyecto de entrenamiento.
python backend/dataset_supabase.py --token-file .env.training-token
```

En Colab, el notebook usa el acceso temporal autorizado por el responsable y el dataset permanece en el disco temporal de la sesión. Los rasgos y los resultados se guardan en Drive. El modelo de referencia y, posteriormente, el resultado R3D-18 se registraron en `training_runs` para conservar la trazabilidad del ensayo.

| Verificación | Resultado |
|---|---|
| Descarga completa y reconstrucción ZIP | Correcta |
| Hash de los videos | 300/300 verificados |
| Reutilización de caché sin red | Correcta |
| Solicitud sin token válido | HTTP 401 |
| Token de lectura intentando subir | HTTP 403 |
| Token de subida revocado | HTTP 401 |
| Pruebas automatizadas acumuladas de preparación y descarga | 10 aprobadas |
| Asesor de seguridad Supabase, en la comprobación registrada | 0 críticos, 0 advertencias, 5 informativos (RLS sin política directa, intencionado) |

El asesor y los códigos HTTP describen las comprobaciones realizadas, no una certificación de seguridad. Véase [configuración de Supabase](SUPABASE_FASE7.md), [esquema SQL](supabase/training_schema.sql) y [registro de verificación](evidencias_fase7/supabase_verificacion.json).

## 6. Primer modelo de referencia: flujo óptico

Se preparó y entrenó un modelo lineal sobre rasgos de movimiento para comprobar que el proceso completo de datos y métricas era reproducible. Se ajustó con 212 clips y se seleccionó el umbral 0,25 por F1 en los 15 clips de validación. El modelo no se incorporó al monitor.

| Evaluación | VP | VN | FP | FN | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train (212) | 114 | 17 | 81 | 0 | 58,46 % | 100 % | 73,79 % |
| Val (15) | 11 | 0 | 4 | 0 | 73,33 % | 100 % | 84,62 % |
| Test (42) | 25 | 2 | 15 | 0 | 62,50 % | 100 % | 76,92 % |

**Interpretación:** en test detectó los 25 clips etiquetados como pelea, pero clasificó erróneamente 15 de 17 clips normales (88,24 % de falsos positivos entre los negativos). Su exactitud equilibrada fue 55,88 %. La recuperación elevada aislada no significa que el modelo sea útil para vigilancia. La función F1 escogió un umbral que favorecía detectar positivos; se rechazó el candidato por exceso de falsas alarmas.

![Figura 3. Matriz de confusión de la referencia.](figuras/03_matriz_confusion_referencia.svg)

*Figura 3. La referencia tiene 15 falsas alarmas de los 17 negativos evaluados.*

Evidencia: [informe reproducible de la referencia](evidencias_fase7/referencia_entrenamiento_no_integrar.json).

## 7. Nuevo candidato temporal R3D-18

Se adoptó [`backend/entrenar_peleas_r3d.py`](backend/entrenar_peleas_r3d.py). R3D-18 realiza convoluciones tridimensionales sobre cuadros consecutivos para extraer características espaciales y temporales. Se inicia con pesos oficiales preentrenados Kinetics-400; el extractor permanece congelado y se entrena una cabeza binaria ligera de 512 rasgos para el problema pelea/no pelea. No se entrena desde cero ni se ajustan todos los parámetros de la red.

| Parámetro | Configuración |
|---|---|
| Cuadros por clip | 16, muestreados uniformemente |
| Transformación | Preprocesamiento oficial de los pesos de Torchvision; entrada de 171×128 y recorte central de 112×112 |
| Rasgos por clip | 512 |
| Semilla | 2026 |
| Optimizador de la cabeza | AdamW, tasa 0,001, weight decay 0,01 |
| Pérdida | BCEWithLogitsLoss ponderada por balance de clases de train |
| Épocas máximas | 200 |
| Parada temprana | 30 épocas sin mejora |
| Selección | Exactitud equilibrada en validación, desempate penalizando falsos positivos; test separado |
| Recuperación ante cortes | Caché de rasgos en Drive, guardada cada 10 clips y al finalizar |

La normalización de rasgos se calcula sólo con train. La cabeza ligera trabaja en CPU incluso si la GPU está disponible para extraer rasgos. Se comprobó la carga de pesos del modelo, salida de inferencia `(1, 512)` y una ejecución completa de seis clips y tres épocas en CPU. Se trata de una **prueba de funcionamiento**, no de precisión representativa. Evidencia: [preparación del candidato](evidencias_fase7/colab_preparacion.json).

## 8. Incidencias, correcciones y resultados durante la implementación

| Incidencia o hallazgo | Causa observada / diagnóstico | Corrección y estado |
|---|---|---|
| Compresión con ahorro inferior al esperado | Los videos originales ya estaban en H.264. | Se seleccionó el archivo más pequeño compatible con SSIM; ahorro real 6,08 %, sin reducir resolución ni FPS. Resuelto para este lote. |
| 31 clips sin procedencia fiable | 30 sin fuente y uno con asociación contradictoria. | Se conservaron, pero quedaron fuera de train, val y test. Resuelto para este lote; falta auditoría de duplicados visuales. |
| El ZIP excedía el límite de tamaño por archivo de Supabase Free | Paquete de 86,34 MB frente al límite de 50 MB. | Se dividió en tres partes y se comprobó la reconstrucción y hashes. Resuelto. |
| Riesgo de descargas repetidas y credenciales expuestas | Una descarga por época elevaría consumo; una clave de servicio en el notebook comprometería el almacenamiento. | Bucket privado, acceso temporal limitado, URLs firmadas y caché validada. Verificaciones HTTP y de integridad aprobadas. |
| Exceso de falsas alarmas del clasificador de flujo óptico | 15/17 clips normales clasificados como pelea en test. | Se conservó como referencia experimental; se desaconsejó integrar y se preparó el candidato R3D-18. Corrección de modelo pendiente de evaluación. |
| Colab mostraba «Conectando…» | Todavía no había un entorno de ejecución asignado; no había comenzado el entrenamiento. | Se esperó la conexión. Se logró montar Drive y ejecutar la primera celda. La disponibilidad de GPU gratuita depende de Colab. |
| `RuntimeError: No hay GPU asignada. Selecciona GPU T4 y vuelve a ejecutar.` | La primera versión del notebook exigía CUDA, pero Colab había asignado CPU. | Se reanudó desde la celda 2 sin repetir la instalación. Se corrigió el notebook para detectar GPU y elegir instalación CPU/GPU; si CUDA no está disponible continúa en CPU. Probadas mediante simulación una sesión CPU nueva, GPU nueva y CPU con dependencias instaladas. El cuaderno del usuario continuó en CPU. |
| Posible interrupción de la sesión gratuita | La máquina temporal de Colab puede desconectarse. | Se implementó caché de rasgos persistente para reanudar; su reutilización está implementada. No se considera confirmada la recuperación tras un corte real hasta probarla. |
| Diferencia de versión de NumPy en Colab | El informe real registró NumPy 2.4.6 aunque el cuaderno solicita 2.3.5; no se ha confirmado la causa. | Se conserva la versión efectiva en la evidencia. En los siguientes ensayos se comprobarán las versiones importadas y, si hay diferencia, se reiniciará el entorno antes de repetir. No se alteran las métricas ya obtenidas. |

## 9. Registro de avance del entrenamiento en Colab

El 2 de diciembre de 2026 se inició el cuaderno del responsable en Google Colab. La salida guardada confirma el montaje de Drive, la autorización, descarga de las tres partes, reconstrucción y verificación del dataset. El entorno asignado es CPU. Se procesan 269 clips utilizables (incluye extracción de rasgos para train, val y test; únicamente train ajusta la cabeza).

| Hora local (Perú) | Hito observado |
|---|---|
| 01:08 aprox. | Descarga íntegra confirmada, ejecución en CPU y 70/269 clips procesados (26,02 %). |
| 01:11 | 150/269 clips procesados (55,76 %), según la salida persistida. Sin métricas finales guardadas aún. |
| 01:16 | 269/269 clips procesados (100 %). Pesos de la cabeza, informe e historial confirmados en Drive; métricas de train, val y test completas. |

La cifra representa el avance de extracción de características, no la exactitud del modelo ni el porcentaje total de la Fase 7. La evidencia sanitizada se encuentra en [registro de ejecución Colab](evidencias_fase7/colab_ejecucion_2026-12-02.json). No se adjuntan credenciales ni los datos privados del cuaderno.

### 9.1 Resultados completos del candidato R3D-18

Se verificaron los tres artefactos finales en Drive: `candidato_r3d_head.pt` (8.715 bytes), `informe.json` (8.998 bytes) e `historial.json` (12.274 bytes). Los informes de métricas e historial se incorporaron a GitHub; los pesos permanecen en Drive. El identificador del ensayo es `20261202_060546_156405` y sus métricas se registraron también en Supabase con estado `experimental`.

| Característica | Resultado real |
|---|---|
| Dispositivo | CPU de Google Colab |
| Duración medida del entrenamiento con extracción de rasgos | 665,36 s (11 min 5 s) |
| Versiones efectivas | Torch 2.9.1+cu128; Torchvision 0.24.1+cu128; NumPy 2.4.6 |
| Épocas ejecutadas | 36 (parada temprana) |
| Época seleccionada en validación | 6 |
| Umbral seleccionado | 0,425 |
| Dataset / split | 269 clips: 212 train, 15 val, 42 test |

| Evaluación | VP | VN | FP | FN | Precisión | Recall | Especificidad | Exactitud equilibrada | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Train (212) | 97 | 56 | 42 | 17 | 69,78 % | 85,09 % | 57,14 % | 71,12 % | 76,68 % |
| Val (15) | 10 | 4 | 0 | 1 | 100 % | 90,91 % | 100 % | 95,45 % | 95,24 % |
| Test (42) | 21 | 10 | 7 | 4 | 75,00 % | 84,00 % | 58,82 % | 71,41 % | 79,25 % |

![Figura 4. Matriz de confusión del candidato en test.](figuras/04_matriz_confusion_r3d.svg)

*Figura 4. R3D-18 acierta en 21 peleas y 10 clips normales; todavía genera siete falsos positivos y cuatro falsos negativos.*

### 9.2 Comparación y decisión técnica

| Indicador en test (mismos 42 clips) | Flujo óptico | R3D-18 | Cambio |
|---|---:|---:|---:|
| Falsos positivos | 15 | 7 | −8 (−53,33 % relativo) |
| Falsos negativos | 0 | 4 | +4 |
| Precisión | 62,50 % | 75,00 % | +12,50 pp |
| Recall | 100 % | 84,00 % | −16,00 pp |
| Tasa de falsos positivos | 88,24 % | 41,18 % | −47,06 pp |
| Exactitud equilibrada | 55,88 % | 71,41 % | +15,53 pp |
| Exactitud general | 64,29 % | 73,81 % | +9,52 pp |
| F1 | 76,92 % | 79,25 % | +2,33 pp |

**Acierto:** el modelo reduce más de la mitad de las falsas alarmas de la referencia y mejora precisión y exactitud equilibrada. **Error pendiente:** todavía clasifica como pelea al 41,18 % de los clips normales y pierde cuatro de 25 peleas. El 100 % de precisión de validación proviene de un conjunto de sólo 15 clips, por lo que no representa una precisión garantizada en cámara real. Se conserva R3D-18 como candidato experimental, sin activar alertas operativas.

![Figura 5. Comparación de métricas de ambos modelos.](figuras/05_comparacion_modelos.svg)

*Figura 5. Comparación directa en el test histórico. Los resultados no demuestran generalización a otras cámaras.*

![Figura 6. Curvas de entrenamiento y validación de R3D-18.](figuras/06_entrenamiento_r3d.svg)

*Figura 6. La pérdida de train continúa descendiendo, pero la exactitud equilibrada de validación empeora después de su máximo. Se conservó la época 6; seguir entrenando no garantizó mejorar.*

Evidencias: [informe completo](evidencias_fase7/r3d18_resultado_2026-12-02.json) y [historial por época](evidencias_fase7/r3d18_historial_2026-12-02.json). Las gráficas SVG son vectoriales, elaboradas a partir de estos JSON con [`backend/generar_figuras_informe.py`](backend/generar_figuras_informe.py), no capturas de pantalla. Se pueden regenerar con `python backend/generar_figuras_informe.py` (Matplotlib 3.10.8).

## 10. Evaluación final y criterios de aceptación (pendientes)

Para cada candidato se registrará la matriz de confusión y se calcularán:

- Precisión = VP / (VP + FP): proporción de indicios positivos que se corresponden con la etiqueta correcta.
- Recall = VP / (VP + FN): proporción de positivos reconocidos.
- Tasa de falsos positivos = FP / (FP + VN): proporción de clips normales marcados erróneamente.
- Exactitud equilibrada = (recall + especificidad) / 2; especificidad = VN / (VN + FP).
- F1 = 2 × precisión × recall / (precisión + recall).

Durante el cierre se compararán el candidato y la referencia sobre los mismos datos. También se necesitarán más grabaciones independientes y negativas difíciles (juegos, abrazos, movimientos rápidos, multitudes), así como pruebas con cámaras reales a distintas distancias, perspectivas y condiciones de luz. La evaluación por clip no sustituye medir falsas alarmas por hora, omisiones por evento, latencia, FPS, memoria y estabilidad en video continuo. Los umbrales de aceptación deben acordarse con el equipo antes de integrar; no se ajustarán contra los datos externos de prueba.

| Entregable / comprobación | Estado |
|---|---|
| Datos y procedencia, compresión y almacenamiento | Completado para el primer lote de peleas |
| Descarga verificada, seguridad de acceso y scripts | Completado para el primer lote |
| Entrenamiento de referencia | Ejecutado, candidato rechazado |
| Candidato R3D-18: prueba de código | Completada |
| Candidato R3D-18: entrenamiento completo | Completado; 36 épocas en CPU |
| Métricas del candidato R3D-18 y comparación | Completado en el test histórico |
| Validación externa con cámaras y negativos difíciles | Pendiente |
| Datasets/modelos de armas, asaltos, caídas y disparos | Pendiente |
| Entrega de candidato validado y requisitos a Fase 8 | Pendiente |

### 10.1 Siguientes pasos concretos

1. Congelar este ensayo (pesos, umbral y versión del dataset). No ajustar parámetros a partir de los 42 clips históricos de test.
2. Reunir un segundo lote de videos independientes, con positivos y suficientes negativos difíciles (personas jugando, corriendo, abrazándose, bailando o gesticulando; cámaras con cambios de luz, distancia y movimiento). Registrar procedencia y consentimiento cuando corresponda. Separar por fuente y revisar etiquetas y posibles duplicados.
3. Usar un subconjunto externo que no participe en ajustes para medir el candidato actual. Con los fallos observados en datos de entrenamiento/validación nuevos, enriquecer el dataset y entrenar la siguiente versión en Colab. Comparar sobre test externo fijo, con métricas de ambos tipos de errores.
4. Evaluar el candidato sobre video continuo y cámaras reales: falsas alarmas por hora, omisiones por evento, latencia, FPS y consumo. Acordar umbrales razonables con el equipo; si no se alcanzan, conservar el candidato como experimental.
5. Preparar lotes especializados para detección de armas visibles mediante YOLO26 (anotaciones de cajas), caídas y posibles asaltos (secuencias y etiquetas temporales), y sonidos de disparos (audio con negativos cotidianos). Evaluarlos de manera separada antes de combinar sus señales.
6. Entregar a Fase 8 las versiones aceptadas con pesos, parámetros, condiciones de uso, informes y una opción de volver al modelo anterior.

## 11. Organización, reproducibilidad y evidencias

La Fase 7 se mantiene en la carpeta `fase7/` y en su rama independiente. Los cambios no se fusionan con `main` ni con las ramas de colaboradores hasta coordinar la integración. No se versionan videos, pesos binarios, tokens ni archivos `.env`. El manifiesto SHA256 permite comprobar la integridad de los archivos versionados.

- [Guía de ejecución en Colab](README.md) y [cuaderno](ENTRENAR_COLAB.ipynb).
- [Preparación de videos](VIDEOS_NUBE_FASE7.md) y [configuración de almacenamiento](SUPABASE_FASE7.md).
- [Carpeta de evidencias técnicas](evidencias_fase7/): métricas, comprobaciones y registros sanitizados.
- [Manifiesto de integridad](MANIFIESTO_FASE7_SHA256.json).

**Fuentes técnicas de referencia:** [YOLO26 de Ultralytics](https://docs.ultralytics.com/models/yolo26/), [R3D-18 de Torchvision](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.video.r3d_18.html), [Supabase Storage](https://supabase.com/docs/guides/storage), [Google Colab FAQ](https://research.google.com/colaboratory/faq.html) y [FFmpeg](https://ffmpeg.org/documentation.html).

## 12. Conclusión provisional

La infraestructura de datos y el procedimiento de preparación y descarga están verificados. El primer clasificador no logró reducir las falsas alarmas y fue descartado para integración. El entrenamiento completo del candidato R3D-18 en Colab CPU concluyó y mejoró la exactitud equilibrada histórica del 55,88 % al 71,41 %, con ocho falsas alarmas menos, a costa de cuatro omisiones. El candidato no cumple aún una validación operativa. El cierre de la fase depende de ampliar y evaluar con datos independientes, comprobar cámaras y cubrir los demás tipos de riesgo del proyecto.

## 13. Segunda iteración — Ampliación de datos y candidato R3D-18 V2 (02/12/2026)

**Estado:** preparación, infraestructura, prueba funcional, cuaderno y entrenamiento V2 completo en Colab CPU; resultados en la sección 14. Se conserva el ensayo
V1 sin sobrescribir archivos. El modelo YOLO26 del monitor sigue separado;
la nueva cabeza aborda agresión física por secuencia, no detección de armas.

### 13.1. Procedencia y estrategia de particionado

Se incorporó el dataset académico [AIRTLab](https://github.com/airtlab/A-Dataset-for-Automatic-Violence-Detection-in-Videos),
revisión `1f7747e104301ccaa82ef5a2f6804b51ced1c398`, publicado para investigación
y educación. Referencia: Bianculli et al. (2020), *A dataset for automatic
violence detection in videos*, Data in Brief, 33, 106587.
[DOI 10.1016/j.dib.2020.106587](https://doi.org/10.1016/j.dib.2020.106587).
De los 350 videos originales (175 escenas en dos cámaras), se seleccionaron
230 (115 escenas): 55 escenas de agresión física y 60 no violentas.
Se conservaron negativos difíciles (abrazos, gestos, juegos y movimientos
similares a golpes), y se excluyeron agresiones etiquetadas con arma de fuego,
arma blanca u objetos de golpeo. Las etiquetas positivas de AIRTLab representan
agresión física simulada, no necesariamente una pelea recíproca.

La asignación se realizó por escena, con orden determinista SHA256 y semilla
`scv-v2-2026`; por clase, 15 escenas se destinaron a test, 10 a validación y
las restantes a train. Las dos vistas de cada escena permanecen en una sola
partición. No se ha demostrado independencia de actores entre particiones;
las grabaciones son actuaciones en un mismo recinto. No equivalen a CCTV real.

| Partición | Histórico elegible | AIRTLab normal | AIRTLab agresión | AIRTLab total | Total conjunto |
|---|---:|---:|---:|---:|---:|
| Train | 212 | 70 | 60 | 130 | 342 |
| Val | 15 | 20 | 20 | 40 | 55 |
| Test | 42 | 30 | 30 | 60 | 102 |
| Total | 269 | 120 | 110 | 230 | 499 |

![Figura 7. Particiones por corpus.](figuras/07_airtlab_particiones.svg)

*Figura 7. Los dos conjuntos test se reportan por separado; las cámaras de una
misma escena no cruzan particiones.*

La selección exacta está en [airtlab_escenas.json](evidencias_fase7/airtlab_escenas.json);
el catálogo completo con archivos, procedencia, parámetros y hashes SHA256 se
conserva en el almacenamiento privado. El script de selección y compresión
es [preparar_airtlab_v2.py](backend/preparar_airtlab_v2.py).

### 13.2. Compresión adaptada y pruebas de calidad

Dado que las fuentes AIRTLab son Full HD, se aplicó FFmpeg con reducción
Lanczos a 640 × 360, H.264/libx264 CRF 20, preset fast, pixel format yuv420p,
FPS passthrough y copia de audio si existe. Se mantuvieron número de cuadros,
FPS y propiedades de audio, y se verificó una tolerancia de duración de 0,05 s,
decodificación completa y SSIM mínimo 0,97 **frente a original reducido** a
640 × 360. No se trata de una medida de pérdida de resolución respecto a
Full HD. Los 230 clips aprobaron con CRF 20; SSIM mínimo 0,982016.

| Medición | Valor |
|---|---:|
| Bytes originales de video | 720 328 152 |
| Bytes de video reducidos | 126 986 270 |
| Reducción | 82,37 % |
| Paquete ZIP final (incluye manifiesto y fuentes) | 127 333 081 bytes |
| Manifiesto separado | 306 929 bytes |

![Figura 8. Compresión AIRTLab.](figuras/08_airtlab_compresion.svg)

*Figura 8. Tamaño de video antes/después; no incluye la sobrecarga del paquete.*

Se probaron además seis escenas de train (12 clips, dos vistas cada una) con
los pesos V1 originales. Sólo nueve de 12 mantuvieron la decisión al umbral
0,425; la desviación absoluta media del puntaje fue 0,02463. Un clip negativo y
dos vistas positivas cambiaron de decisión cerca del umbral. **Error/limitación:**
la similitud visual alta no demuestra equivalencia de inferencia y no permite
garantizar conservación de detalles de armas. La V2 se ajusta y evalúa en la
misma representación de video comprimida; la comparación V1/V2 usa entradas
idénticas por corpus. No se extrapola el resultado de esta pequeña muestra
no aleatoria a todo el lote o a cámara real. El control no empleó test.

### 13.3. Supabase y control de acceso

El dataset `airtlab-v1` se registró en la misma infraestructura existente,
sin duplicar el esquema ni tocar la base de datos funcional del monitor.
Se almacenaron cuatro partes de hasta 32 MiB y un manifiesto separado.
Los cinco objetos suman 127 640 010 bytes; junto con el lote histórico,
el bucket ocupa 214 297 072 bytes (214,30 MB decimales). El tamaño permanece
por debajo del límite de 1 GB del plan gratuito, sin asumir que los recursos
o límites del proveedor sean ilimitados o permanentes.

Se comprobó tamaño de cada objeto, reconstrucción SHA256 del ZIP, extracción
segura, integridad de los 230 clips, separación de escenas y reutilización
de caché sin descargar. El lote se marcó `ready`. El acceso de subida se
revocó; las solicitudes anónimas y con credencial revocada devolvieron HTTP 401.
Colab recibe otro acceso temporal y limitado a lectura, guardado en Drive
privado, separado del repositorio. No se incluyen credenciales ni videos en Git.

Evidencias: [preparación y almacenamiento](evidencias_fase7/airtlab_preparacion.json),
[control de compresión](evidencias_fase7/airtlab_comparacion_compresion.json),
[configuración fijada](supabase/dataset_config_airtlab.json).

### 13.4. Diseño del segundo ensayo

El cuaderno [ENTRENAR_COLAB_V2.ipynb](ENTRENAR_COLAB_V2.ipynb) comprueba los
pesos originales V1 por SHA256, recupera ambos lotes, reutiliza los rasgos
compatibles y extrae los pendientes con R3D-18 congelado. Se normaliza usando
sólo train y se ponderan por igual las cuatro combinaciones corpus/clase.
La cabeza se entrena con BCE con logits y AdamW; selección de época y umbral
por exactitud equilibrada macro entre los corpus de validación, priorizando
menores falsos positivos en empates. Se utiliza parada temprana. Test no
participa en selección ni normalización. Se reportan métricas por corpus,
modelo y partición, con predicciones por clip en ambos test.

Se verificó la compilación del cuaderno, 13 pruebas automatizadas aprobadas
(incluidas tres nuevas), y un ensayo funcional en CPU con 12 clips, seis
por corpus y tres épocas. Este ensayo sólo verifica ejecución de extremo a
extremo; incluyó dos ejemplos test por corpus para comprobar los informes,
sin usar esos resultados para modificar la selección o ajustar hiperparámetros.
No aporta una estimación de rendimiento ni sustituye el ensayo completo.
Los resultados V2 reales se guardaron en `resultados_v2/` de Drive: pesos
de la cabeza, informe, historial y predicciones test. La prueba histórica
debe considerarse ya consultada; AIRTLab añade otro dominio, pero no constituye
una validación independiente de actores o de cámaras de producción.

**Hito completado:** ejecución completa en Colab y documentación de V1/V2 (sección 14). Los tests de ambos corpus ya se consultaron: no son una nueva prueba final independiente. El siguiente hito es preparar los módulos prioritarios conforme a la sección 15.

## 14. Resultados reales de la segunda iteración (02/12/2026)

La V2 se completó en el mismo cuaderno operativo de Colab, usando CPU. Se
validaron ambos datasets y los pesos V1; se reutilizaron los 269 rasgos
históricos y se extrajeron los 230 restantes. Se ejecutaron 48 épocas,
seleccionando la 18 con umbral 0,50, exactitud equilibrada macro de validación
78,64 % y tasa macro de falsos positivos de validación 10 %. Tiempo medido
por el entrenador: 698,99 s (11 min 39 s). La GPU no estaba disponible,
pero no impidió terminar el ensayo. Versiones: PyTorch 2.9.1+cu128,
Torchvision 0.24.1+cu128, NumPy 2.4.6; dispositivo efectivo CPU.

| Prueba y candidato | VP | VN | FP | FN | Precisión | Recall | Exactitud equilibrada | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Histórico V1 | 21 | 10 | 7 | 4 | 75,00 % | 84,00 % | 71,41 % | 79,25 % |
| Histórico V2 | 11 | 14 | 3 | 14 | 78,57 % | 44,00 % | 63,18 % | 56,41 % |
| AIRTLab V1 | 21 | 14 | 16 | 9 | 56,76 % | 70,00 % | 58,33 % | 62,69 % |
| AIRTLab V2 | 20 | 22 | 8 | 10 | 71,43 % | 66,67 % | 70,00 % | 68,97 % |

![Figura 9. Comparación de métricas por corpus y modelo.](figuras/09_r3d_v2_metricas.svg)

![Figura 10. Evolución de errores de ambos modelos.](figuras/10_r3d_v2_errores.svg)

![Figura 11. Historial de entrenamiento V2.](figuras/11_r3d_v2_historial.svg)

La V2 reduce FP de 7 a 3 en histórico y de 16 a 8 en AIRTLab (23 a 11 en
el conjunto de ambos conteos), pero aumenta FN de 4 a 14 y de 9 a 10,
respectivamente (13 a 24 en total). La mejora de AIRTLab no compensa la
pérdida de sensibilidad del histórico en una aplicación de seguridad.
Los cuatro conteos se comprobaron agrupando las 204 predicciones registradas
(102 clips evaluados por cada candidato); coinciden con el informe.

La validación V2 histórica tenía sólo 11 positivos y cuatro negativos;
su recall fue 54,55 % (6/11), frente a 80 % (16/20) en AIRTLab. La selección
macro por exactitud equilibrada no impuso un mínimo de recall por dominio.
Esto explica por qué un resultado macro alto puede coexistir con baja
sensibilidad para un corpus. No permite identificar por sí solo la causa de
cada error ni demuestra que cambiar el umbral vaya a solucionar el problema.
El test histórico y AIRTLab ya fueron inspeccionados: no se utilizarán para
ajustar nuevas versiones ni se presentarán como evaluación final independiente.

**Decisión:** conservar V1 y V2 como experimentos, no sustituir el modelo
operativo ni certificar ninguno. La detección de agresiones físicas es un
componente auxiliar y no demuestra detección de asaltos, muerte, emergencias
médicas o accidentes de menores. Se cierra esta ronda de experimentos para
priorizar las tareas de la sección 15.

Resultados originales conservados en Drive, carpeta
`resultados_v2/20261202_064052_288301`. Los pesos V2 tienen SHA256
`8ba6128c23fb795f89a8a8654057a025a63139c57b65a01d171d4ab5d9d4f250`.
Se versionan únicamente evidencias textuales del ensayo, no pesos ni videos:
[informe](evidencias_fase7/r3d18_v2_resultado_2026-12-02.json),
[historial](evidencias_fase7/r3d18_v2_historial_2026-12-02.json) y
[predicciones](evidencias_fase7/r3d18_v2_predicciones_2026-12-02.json).

## 15. Alcance principal corregido y plan de evaluación

La especificación del responsable prioriza asaltos, robos con violencia
potencialmente letal, emergencias cardíacas y accidentes infantiles en casa.
El sistema estima señales observables para producir avisos de revisión humana.
No etiqueta personas como delincuentes ni determina intención, causa de
muerte, diagnóstico médico o identidad. Los experimentos deben corresponder
a señales medibles y a datos con autorización.

| Objetivo del proyecto | Señales y etiquetas de entrenamiento | Enfoque propuesto | Estado |
|---|---|---|---|
| Asalto/robo | Arma visible, amenaza o interacción agresiva, contexto de posible robo; negativos cotidianos y objetos parecidos | YOLO26 para objetos anotados; secuencias temporales para acciones; revisión de evento | Pendiente; agresión física sólo explorada |
| Robo con violencia letal | Arma, posible disparo (si existe audio), desplome o inmovilidad tras un evento; no etiquetar muerte o intención a partir de postura | Detección de objetos, audio opcional separado, señales temporales y correlación | Pendiente |
| Emergencia cardíaca | Desplome, caída o inmovilidad anormal visible; negativos: dormir, descansar, estar sentado o recostarse | Visión temporal/pose con seguimiento de persona; alerta inespecífica de posible emergencia | Pendiente; no diagnóstico de infarto |
| Accidentes infantiles en el hogar | Caída, acercamiento a zona configurada peligrosa, interacción con objetos de riesgo; cada peligro debe tener etiquetas verificables | YOLO26, seguimiento/pose, reglas temporales y zonas; evaluación de escenarios simulados seguros | Pendiente; no validado en menores |

Un infarto y un paro cardíaco son condiciones diferentes; un infarto puede
ocurrir con síntomas leves o sin síntomas apreciables. Una cámara no confirma
ni descarta un infarto. El aviso de desplome/inmovilidad debe indicar posible
emergencia y requerir verificación humana; no sustituye atención médica.
Referencia: [American Heart Association, diferencias entre infarto y paro
cardíaco](https://www.heart.org/en/health-topics/heart-attack/about-heart-attacks/heart-attack-or-sudden-cardiac-arrest-how-are-they-different).

### 15.1. Adquisición de datos prioritaria

| Fuente candidata | Aporte | Condiciones antes de ingestión |
|---|---|---|
| [UCF-Crime, Universidad de Florida Central](https://www.crcv.ucf.edu/projects/real-world/) | Videos de vigilancia para anomalías, con categorías Robbery, Burglary, Assault y Shooting | Confirmar condiciones de uso y almacenamiento; etiquetas de segmento/acción, selección por origen, negativos difíciles; limitar material sensible. |
| [UR Fall Detection](https://fenix.ur.edu.pl/~mkepski/ds/uf.html) | Secuencias RGB de caídas y actividades cotidianas, para prototipo de desplome | Comprobar licencia, disponibilidad y particiones sin fuga; no es un dataset médico ni infantil. |
| [UP-Fall Detection Dataset](https://doi.org/10.3390/s19091988) | Caídas simuladas y actividades cotidianas, 17 adultos jóvenes, varias modalidades | Seleccionar sólo RGB y subconjunto razonable; corpus completo demasiado grande para cuota gratuita. Separar por participante. |
| Escenas domésticas simuladas y autorizadas | Pruebas de zonas de peligro, caídas simuladas o maniquíes y negativos seguros | No provocar accidentes reales; no recopilar grabaciones de menores sin autorización apropiada; no afirmar validez en niños a partir de adultos/maniquíes. |

Las fuentes anteriores son candidatas investigadas, **no lotes ya descargados,
redistribuidos o entrenados**. Se validará disponibilidad, permisos de uso y
calidad de anotaciones antes de subir archivos. Se utilizarán identificadores
de versiones independientes por tarea y se comprobará la cuota total de
Supabase antes de incorporar material. Para armas u objetos pequeños no se
aplicará la reducción a 360p de forma indiscriminada; se preservará detalle
y se verificará la incidencia en detección. Para audio se conservará la pista
y se evaluarán confusores.

### 15.2. Orden de trabajo y entregables

1. Preparar lote de asaltos/armas visibles y negativos, con anotación de cajas
   para YOLO26 y segmentos de evento cuando existan. No usar una etiqueta de
   pelea como sustituto de robo.
2. Preparar lote de caídas/desplomes y actividades cotidianas; entrenar y
   evaluar señales de posible emergencia. Incorporar escenarios domésticos
   autorizados y seguros con zonas configurables.
3. Preparar señales acústicas de posibles disparos cuando exista audio.
4. Evaluar cada módulo por separado y luego en video continuo: por evento,
   omisiones, falsas alarmas por hora, latencia, FPS, condiciones reales y
   consumo de recursos. Registrar limitaciones, criterio de aceptación y
   pruebas verdaderamente nuevas antes de integrar.
5. Continuar en el mismo cuaderno de Colab con nuevas celdas que carguen
   scripts versionados; guardar resultados y cachés en Drive y datos en
   Supabase. Sin modificar las ramas de los otros colaboradores.

La entrega final de Fase 7 reunirá la arquitectura, datos, condiciones
de uso, experimentos, gráficas reproducibles, criterios de aceptación,
limitaciones y recomendaciones a Fase 8. No se considerarán cubiertas las
cuatro situaciones hasta obtener evidencia específica para cada una.

## 16. Expansión a seguridad integral: primer lote de caídas y armas (02/12/2026)

Se mantiene la Fase 7 en la rama independiente; el objetivo no es sólo identificar peleas. El nuevo trabajo se divide en señales complementarias: presencia de arma de fuego, acciones de riesgo, caída/desplome, permanencia en zonas configuradas y sonidos de posible disparo. La cobertura de un asalto completo, una emergencia médica real o un accidente de un menor requiere evidencia específica adicional; no se atribuye a estos primeros pilotos.

### 16.1. Caídas y actividades cotidianas: GMDCSA24

Fuente: [Alam et al., GMDCSA24 v2.0](https://doi.org/10.5281/zenodo.12921216), licencia CC BY 4.0; [artículo de datos](https://pmc.ncbi.nlm.nih.gov/articles/PMC11416611/). Revisión del repositorio oficial: `d3edb5d8d5c1d047270c11139396796469d08fbc`. Se seleccionaron ocho videos de cada clase (caída y actividad cotidiana) por cada uno de sus cuatro participantes mediante SHA256 del nombre de origen y semilla fija. Los 64 objetos fuente se verificaron por tamaño y Git SHA-1 de blob.

| Partición | Participantes | Caída | Actividad normal | Total |
|---|---|---:|---:|---:|
| Entrenamiento | 1 y 2 | 16 | 16 | 32 |
| Validación | 3 | 8 | 8 | 16 |
| Prueba | 4 | 8 | 8 | 16 |

Compresión por H.264 CRF 20 y, si es necesario, 17; escalado proporcional a máximo 640×480, sin amplificar. Se verifica totalidad de cuadros, duración (tolerancia de 0,1 s), diferencia de FPS inferior a 0,1, pistas de audio copiadas, decodificación y SSIM >= 0,97 contra la referencia redimensionada. Este SSIM no mide la información perdida al reducir resolución. Se mantiene el original si el candidato no supera los requisitos.

| Indicador medido | Resultado |
|---|---:|
| Bytes originales | 445 234 126 |
| Bytes finales de videos | 163 988 325 |
| Ahorro | 63,17 % |
| Videos optimizados | 50 |
| Originales conservados | 14 |
| SSIM mínimo de los optimizados | 0,970051 |

![Figura 12. Compresión de GMDCSA24](figuras/12_gmdcsa_compresion.svg)

El paquete íntegro mide 164 078 995 bytes. La primera carga falló con HTTP 413 (límite de transferencia de 100 MiB); se dividió en dos objetos de 85 000 000 y 79 078 995 bytes en Drive privado. Cada parte y el paquete reconstruido tienen SHA256 fijado. Se verificaron la reconstrucción local, extracción segura, manifiesto, hashes por clip y reutilización de caché. No se necesita otro proyecto Supabase ni exponer los datos; los 530 videos de agresión física anteriores permanecen en Supabase.

### 16.2. Armas visibles: muestra sintética CCTV

Fuente: [Simuletic, Hegardt, 2026](https://doi.org/10.5281/zenodo.23484059), CC BY-NC 4.0, restringida a uso académico/no comercial sin permiso adicional. El archivo original (23 251 881 bytes) coincide con el MD5 publicado. Consta de 60 imágenes sintéticas con cajas YOLO y COCO, no de delitos reales. Se preservaron todos los JPEG sin reducir detalle. Se remapearon las cuatro categorías de arma larga/corta a una sola clase, `arma_de_fuego_visible`; las cajas de personas no son objetivos de ese detector. Quedan 45 cajas de arma y 15 negativos difíciles (objetos de apariencia similar). Se preserva la prueba oficial de 12 imágenes, se subdivide el train oficial por clase en 36 train y 12 val. Se verifican cajas normalizadas, etiquetas e imágenes duplicadas exactas; no hay garantía de independencia del generador sintético.

| Partición | Con arma | Sin arma | Total |
|---|---:|---:|---:|
| Entrenamiento | 28 | 8 | 36 |
| Validación | 8 | 4 | 12 |
| Prueba | 9 | 3 | 12 |

![Figura 13. Particiones de ambos pilotos](figuras/13_integral_particiones.svg)

Los datos de ambas tareas están en Drive privado, no en Git. Para la ampliación con videos reales anotados se identificó [Ruiz-Santaquiteria et al., dataset UCLM](https://doi.org/10.17632/bbzpxhd22j.2), con videos y cajas COCO. El archivo fuente de 2,25 GB no se incorporó en este paso; requiere selección y revisión de derechos (CC BY-NC 3.0) antes de subirlo o utilizarlo comercialmente.

### 16.3. Metodología de los nuevos candidatos

- **Caída:** YOLO26n-pose preentrenado como extractor de 24 fotogramas por clip. Se registra continuidad espacial de una persona, orientación del torso, razón de aspecto de caja, descenso del centro, amplitud y visibilidad. Se entrenará una regresión logística sobre 30 rasgos temporales; normalización sólo con train. El umbral se elige en val priorizando recall mínimo de 87,5 % como objetivo experimental, no garantía clínica. Clips sin pose suficiente se contabilizan como ausencia de alarma, con cobertura explícita. Los pesos y rasgos se guardarán en Drive.
- **Arma:** ajuste fino de YOLO26n para cajas de arma de fuego visible. 15 épocas iniciales, tamaño de entrada 640, CPU o GPU. Se informará mAP50, mAP50-95 y matriz de alarmas por imagen a confianza prefijada 0,25. La métrica sobre 12 imágenes sintéticas no implica rendimiento operativo.
- **Riesgos domésticos:** prototipo aislado de zona poligonal normalizada con permanencia, confianza y supresión de repetición mediante identificador efímero. No estima edad, identidad ni peligro intrínseco del lugar. Requiere configuración por cámara y pruebas autorizadas.

Se aprobaron 11 pruebas unitarias nuevas sobre cálculo, omisiones, elección de umbral, geometría, persistencia y etiquetas inválidas. La preparación real de archivos y caché se probó por separado. El entorno local no tiene PyTorch/Ultralytics instalado; el entrenamiento neuronal completo aún debe ejecutarse en el Colab existente. No hay resultados inventados ni modelos nuevos habilitados en el monitor.

Evidencias: [manifiesto GMDCSA](evidencias_fase7/gmdcsa_manifest.json), [manifiesto armas](evidencias_fase7/armas_sinteticas_manifest.json) y [resumen](evidencias_fase7/seguridad_integral_preparacion.json). En Supabase se registró R3D-18 V2 con estado `rejected` debido al recall histórico de 44 %. Los dos candidatos de agresión física quedan conservados para comparación.

### 16.4. Audio de vigilancia: SESA (primer resultado medido)

Fuente: [Tito Spadini, Sound Events for Surveillance Applications](https://doi.org/10.5281/zenodo.3519845), licencia declarada CC BY 4.0, sonidos obtenidos de Freesound. El archivo de 26 250 256 bytes coincide con MD5 publicado y se conserva intacto (sin recompresión con pérdida). No se dispone de atribuciones individualizadas ni identificadores de la grabación original; se conserva la atribución del dataset y los datos se destinan al piloto académico privado.

Los 585 clips PCM mono de 16 kHz se procesaron correctamente, sin duplicados exactos de PCM. Se mantuvo el test original (105); se subdividió el train de 480 por clase (384 train, 96 val). Se extrajeron rasgos STFT en 24 bandas, percentiles temporales de energía, y cruces por cero; se ajustó una regresión logística con escalado a partir de train. El umbral 0,60 se escogió exclusivamente en val. El entrenamiento local efectivo en CPU tardó 3,19 s; reproducción disponible en la misma ejecución Colab.

| Partición | VP | VN | FP | FN | Precisión | Recall | Exactitud equilibrada |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 64 | 317 | 3 | 0 | 95,52 % | 100,00 % | 99,53 % |
| Val | 14 | 79 | 1 | 2 | 93,33 % | 87,50 % | 93,13 % |
| Test | 19 | 83 | 1 | 2 | 95,00 % | 90,48 % | 94,64 % |

En test, 0/39 explosiones, 0/16 sirenas y 1/29 audios casuales activaron alarma. El F1 es 92,68 %. Estas cifras son por clip, no por hora; el corpus no separa por grabación original conocida. No se afirma sensibilidad en hogares o cámaras reales. La clasificación acústica indica sonido compatible con disparo, no prueba del evento. Se mantiene como candidato experimental y requiere evaluación nueva antes de una eventual integración.

![Figura 14. Matriz de confusión del piloto acústico](figuras/14_audio_matriz.svg)

[Informe medido](evidencias_fase7/sesa_resultado.json) y [predicciones](evidencias_fase7/sesa_predicciones.json). El mismo Colab puede ejecutar audio, caída y armas en orden, guardar cada resultado en carpeta nueva y conservar caché; no necesita repetir V1/V2.

## 17. Resultados de la ejecución integral en Colab (02/12/2026)

Se comprobó la ejecución real de las tres etapas en el mismo cuaderno. Inicio a las 08:06:15 y cierre de estado a las 08:21:33 (hora peruana, UTC−05), aproximadamente 15 min 19 s de tiempo de pared. El archivo de estado confirma audio, caídas y armas terminadas. Los artefactos se preservaron en la carpeta privada de Drive `resultados_seguridad_integral/20261202_130615_126292`. Se extrajeron informes originales, predicciones y curva CSV y se recalcularon las matrices a partir de predicciones individuales, con coincidencia exacta.

| Prueba | N | VP | VN | FP | FN | Precisión | Sensibilidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Audio SESA | 105 | 19 | 83 | 1 | 2 | 95,00 % | 90,48 % | 92,68 % |
| Caída visible GMDCSA24 | 16 | 6 | 7 | 1 | 2 | 85,71 % | 75,00 % | 80,00 % |
| Armas visibles sintéticas | 12 | 2 | 3 | 0 | 7 | 100,00 % | 22,22 % | 36,36 % |

![Figura 15. Precisión y sensibilidad por piloto](figuras/15_integral_colab_metricas.svg)

![Figura 16. Positivos detectados y errores por módulo](figuras/16_integral_colab_errores.svg)

### 17.1 Audio

La reproducción en Colab tardó 10,97 s (NumPy 2.4.6, SciPy 1.16.3, sklearn 1.6.1). Repitió las cuatro cifras del test local y el umbral 0,60. No es una segunda prueba independiente; persiste la necesidad de audio continuo, nueva procedencia, ruidos de contexto y evaluación por hora.

### 17.2 Caídas

YOLO26n-pose más regresión logística se ejecutó en CPU (304,75 s). Torch 2.14.1+cpu, Ultralytics 8.4.225 y sklearn 1.6.1. Se eligió umbral 0,225 solo con validación. Recall de validación de 75 %: no alcanzó el objetivo preestablecido de 87,5 %. Resultado de test: exactitud equilibrada 81,25 %, especificidad 87,5 %. Cinco clips de 64 no tuvieron pose suficiente (dos train, dos val y uno test), contabilizados sin alarma. Los dos positivos sin pose suficiente de val limitan el recall máximo a 6/8 para ese extractor y regla de cobertura; bajar umbral no subsana datos de pose ausentes. Se necesita mejorar cobertura, añadir participantes y escenarios independientes; no ajustar sobre test ya inspeccionado ni inferir infarto, muerte o seguridad de menores.

### 17.3 Armas

YOLO26n ajustado durante 15 épocas en CPU (567,07 s del programa), Ultralytics 8.4.225. Test de cajas mAP50 = 26,61 % y mAP50-95 = 11,74 %. La alarma por imagen evaluada a confianza 0,25 detectó 2/9 positivos y omitió siete. El 100 % de precisión resulta de únicamente dos alarmas y no compensa la baja sensibilidad. En las tres imágenes negativas del test no hubo alarmas, muestra insuficiente para medir falsos positivos en operación.

![Figura 17. Curva de validación de YOLO26](figuras/17_yolo26_armas_validacion.svg)

La escasez y el dominio sintético, las 15 épocas y objetos pequeños limitan la evidencia; no puede atribuirse cada fallo a una sola causa. El siguiente paso es ampliar con videos reales anotados, separar por origen/escena, conservar resolución de objetos pequeños y seleccionar umbral con validación antes de evaluar un test externo nuevo. La prueba sintética ya observada no será utilizada para ajuste.

### 17.4 Decisión y trazabilidad

Los tres modelos quedan experimentales, sin activar en el monitor ni fusionar en Fase 8. El de armas sintético se descarta como candidato de integración; el de caídas tampoco supera su criterio de validación. El acústico es prometedor como clasificación de clips, no como sistema de alarma continua. El entrenamiento exitoso no equivale a detección fiable de asaltos, accidentes o emergencias clínicas.

Evidencias: [estado](evidencias_fase7/integral_colab_estado.json), [audio](evidencias_fase7/integral_colab_informe_audio.json), [caídas](evidencias_fase7/integral_colab_informe_caidas.json), [armas](evidencias_fase7/integral_colab_informe_armas.json), [curva YOLO26](evidencias_fase7/integral_colab_armas_results.csv) y predicciones individuales `integral_colab_predicciones_*.json`. Los pesos se conservan únicamente en Drive privado.

## 18. Siguiente candidato de armas: grabaciones académicas anotadas UCLM

A raíz de la baja sensibilidad de 22,22 % del piloto sintético, se preparó un nuevo conjunto a partir de Ruiz-Santaquiteria et al. (2024), [artículo](https://doi.org/10.1016/j.dib.2024.110030) y [dataset v2](https://doi.org/10.17632/bbzpxhd22j.2). Las grabaciones son acciones actuadas de personas, no incidentes delictivos reales. El metadato de anotaciones indica CC BY-NC 3.0; uso académico no comercial. No se subieron las imágenes a GitHub.

Se leyó el directorio central del ZIP remoto de 2 248 654 752 bytes usando peticiones HTTP Range; no se descargó el ZIP completo. Se eligieron 68 grabaciones con diversidad de acciones mediante orden determinista y separación por persona (V1–V4 según el artículo). Se excluyó un video positivo sin anotación; las clases No_Gun no requieren fichero de cajas. En el primer intento, muchas redirecciones Mendeley devolvieron JSON de error en lugar de fragmentos binarios; se recuperó usando el destino S3 oficial de la redirección y se verificaron tamaño y CRC de cada miembro. Las 68 grabaciones finalmente estuvieron completas.

La muestra fuente (490 144 320 bytes de video y etiquetas sin comprimir como miembros ZIP) se convirtió en 272 cuadros JPEG de calidad alta, cuatro por grabación. Se preservaron las resoluciones fuente (212 cuadros 1920×1080 y 60 cuadros 640×480), se verificó correspondencia de ID de cuadro COCO con el número de cuadros del video y se eligieron únicamente cuadros anotados cuando la clase era positiva. Se transformaron las cajas xywh a coordenadas YOLO normalizadas, y las escenas sin arma recibieron etiquetas vacías. Se comprobaron hashes, cajas dentro del cuadro, ausencia de duplicados exactos y ausencia de sujetos/grabaciones compartidos entre particiones; revisión visual de una muestra. 168 cajas positivas. El paquete de imágenes y manifiesto mide 41 326 923 bytes y se depositó en Drive privado. Esto es muestreo de cuadros, no compresión conservando todo el contenido temporal.

| Partición | Sujetos | Videos | Pistola (cuadros) | Arma larga (cuadros) | Sin arma (cuadros) | Total |
|---|---|---:|---:|---:|---:|---:|
| train | V1 | 30 | 40 | 40 | 40 | 120 |
| val | V3 | 12 | 0 | 24 | 24 | 48 |
| test | V2 y V4 | 26 | 24 | 40 | 40 | 104 |
| Total | 4 | 68 | 64 | 104 | 104 | 272 |

![Figura 18. Particiones UCLM](figuras/18_uclm_particiones.svg)

Limitaciones importantes: no hay pistolas de V3/V4 en el corpus; reservar V2 para prueba deja validación sin pistolas y entrenamiento de una persona. El test no es totalmente independiente del lugar/cámara; todos los clips del lote tienen etiqueta de luminosidad HB. Se requiere más diversidad y negativos reales de trabajo y hogar antes de integrar.

Se preparó un entrenamiento independiente desde YOLO26n preentrenado, 15 épocas CPU o 20 GPU, tamaño de entrada 640, selección de pesos por validación y calibración de alarma exclusivamente en val (se maximiza especificidad sujeto a sensibilidad de 87,5 % si alcanzable). Se evaluarán mAP50 y mAP50-95 de cajas, matrices por cuadro y por grabación muestreada, y desglose por sujeto/categoría. El test sintético previo no se reutiliza para seleccionar parámetros. No existe todavía resultado medido de este candidato; se debe ejecutar en Colab. No se confunde presencia de arma con asalto ni se estima rendimiento en video continuo.

Evidencias: [selección fija](evidencias_fase7/uclm_seleccion.json), [manifiesto](evidencias_fase7/uclm_manifest_armas.json), [resumen de preparación](evidencias_fase7/uclm_preparacion.json). Código de descarga por rangos, preparación y entrenamiento en backend. Se verificaron funciones de transformación de cajas, métricas, calibración y la integridad de los 272 archivos; los pesos nuevos aún no existen.

## 19. Resultados del candidato UCLM (02/12/2026)

El segundo piloto de armas terminó en Colab CPU (15 épocas, 1753,94 s, 29 min 14 s). Se recuperaron informes originales, calibración, predicciones y CSV de la carpeta privada `resultados_armas_reales/20261202_134124_307035`. Las métricas se recalcularon desde las predicciones y coincidieron exactamente. La calibración se hizo exclusivamente en val con umbral 0,05: el requisito de recall 87,5 % no se alcanzó (45,83 %).

| Partición/unidad | N | VP | VN | FP | FN | Precisión | Recall | Especificidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Val cuadros | 48 | 11 | 20 | 4 | 13 | 73,33 % | 45,83 % | 83,33 % | 56,41 % |
| Test cuadros | 104 | 37 | 32 | 8 | 27 | 82,22 % | 57,81 % | 80,00 % | 67,89 % |
| Test grabación muestreada | 26 | 15 | 3 | 7 | 1 | 68,18 % | 93,75 % | 30,00 % | 78,95 % |

![Figura 19. Detecciones y errores UCLM](figuras/19_uclm_colab_errores.svg)

La alarma agrupada por máximo de cuatro cuadros mejora sensibilidad, a costa de 7/10 grabaciones negativas con alarma; no mide video continuo. El test de cajas alcanzó mAP50 23,19 % y mAP50-95 7,73 %. No cabe interpretar el aumento de recall por cuadro (57,81 % frente a 22,22 % del piloto sintético) como una mejora controlada: difieren datos, sujetos, umbral y tamaños de prueba.

Por categoría: 14/24 cuadros positivos de pistola, 23/40 de arma larga, 8/40 negativos activados. Por sujeto: V2 33/48 positivos (68,75 %); V4 4/16 (25 %). No es posible separar el efecto del participante de las diferencias de escena/categoría con estas muestras.

![Figura 20. Sensibilidad por sujeto](figuras/20_uclm_colab_sujetos.svg)

![Figura 21. Curva de validación de cajas UCLM](figuras/21_uclm_colab_validacion.svg)

**Decisión:** candidato experimental no integrar; no satisface criterio de validación. Se preserva en Drive y no se reajusta con el test consultado. Se prioriza mejorar cobertura temporal de caídas con nuevos participantes y escenarios. Las métricas no prueban detección fiable de delitos, lesiones ni emergencias médicas.

Evidencias: [informe](evidencias_fase7/uclm_colab_informe.json), [calibración](evidencias_fase7/uclm_colab_calibracion.json), [predicciones](evidencias_fase7/uclm_colab_predicciones.json), [CSV](evidencias_fase7/uclm_colab_results.csv).

## 20. Segundo candidato de caídas: CAUCAFall v5 y respaldo geométrico

Fuente: Eraso, Muñoz, Muñoz y Pinto (2025), [CAUCAFall v5](https://doi.org/10.17632/7w7fccy7ky.5), licencia CC BY 4.0 declarada en los metadatos oficiales. Son caídas simuladas y actividades cotidianas, no emergencias clínicas. Incluye variación de iluminación, oclusiones, escenarios y participantes; no demuestra rendimiento ante accidentes infantiles.

Se consultaron las carpetas públicas de Mendeley y se seleccionaron únicamente los 100 videos AVI, evitando descargar las imágenes PNG y sus etiquetas redundantes para esta tarea por clip. Las diez carpetas de actividad por sujeto incluyen cinco caídas (hacia delante, atrás, izquierda, derecha y desde sentado) y cinco actividades normales (caminar, saltar, recoger un objeto, sentarse y arrodillarse). Cada video se descargó con tamaño y SHA256 declarado; tres descargas lentas se recuperaron por el destino oficial de su redirección. Se verificaron los cien archivos finales y no hay duplicados exactos.

| Partición | Participantes | Caída | Actividad normal | Total |
|---|---|---:|---:|---:|
| Train | S01–S06 | 30 | 30 | 60 |
| Val | S07–S08 | 10 | 10 | 20 |
| Test | S09–S10 | 10 | 10 | 20 |

![Figura 22. Particiones por participante CAUCAFall](figuras/22_cauca_particiones.svg)

La compresión H.264 CRF 20 se aceptó para los 100 archivos: resolución 720×480, 20 FPS, número de cuadros y duración preservados; se verificaron decodificación y SSIM a resolución original (mínimo 0,993674). 135 044 978 bytes originales se redujeron a 76 133 016 bytes de videos (43,62 % de ahorro), paquete ZIP 76 253 431 bytes. No se recortaron los clips. Se reconstruyó y verificó el ZIP completo, con hashes por clip y partición por participante. El paquete se deposita en Drive privado.

![Figura 23. Compresión CAUCAFall](figuras/23_cauca_compresion.svg)

**Extractor V2.** YOLO26n-pose congelado, 32 muestras uniformes por clip; se conserva la asociación espacial de la caja incluso cuando faltan hombros/caderas. Admite reasociación al perder tres muestras; puede asociar otra persona y no representa identidad. Se extraen 40 rasgos de trayectoria (centro, altura, ancho/altura, borde inferior y ancho), orientación del torso disponible y coberturas. Los cambios se normalizan por el intervalo de muestras observadas. Cuando faltan puntos, se mantiene la geometría de la caja sin inventar pose; la cobertura del torso se informa. Se requieren 16 de 32 cajas válidas, de lo contrario el clip se contabiliza sin alarma, no como situación segura.

Se comparan regresión logística (normalización solo train) y bosque aleatorio acotado, con semilla 2026. Se seleccionan candidato y umbral exclusivamente en validación, priorizando recall mínimo de 87,5 % cuando es alcanzable y exactitud equilibrada. El umbral se fija y se guarda antes de calcular test. Se informa sensibilidad, especificidad, precisión, F1, cobertura, desglose por sujeto y actividad. Se guardan caché resumida por clip y pesos en nueva carpeta privada. No se reusan los tests ya consultados de GMDCSA ni se afirma mejora directa entre corpus distintos.

Pasaron seis pruebas unitarias de respaldo por caja, ausencia de pose, cobertura, selección/reasociación y contabilización de omisiones. Se verificó el ZIP con el mismo validador que usará Colab. El entrenamiento neuronal y métricas aún están pendientes; no se inventan resultados. No se activa en el monitor ni se estima latencia por evento.

Evidencias: [selección](evidencias_fase7/cauca_seleccion.json), [manifiesto](evidencias_fase7/cauca_manifest.json), [resumen](evidencias_fase7/cauca_preparacion.json). [Continuación Colab](CONTINUAR_COLAB.md).

### 20.1. Recuperación ante reinicio del entorno Colab

El primer intento notificó `ModuleNotFoundError: No module named 'ultralytics'` antes de iniciar la extracción. Se corrigió la celda de continuación para instalar Ultralytics 8.4.225, scikit-learn y joblib con el mismo intérprete Python antes de lanzar el proceso. Los paquetes de datos y código verificados se mantienen; la nueva ejecución y sus métricas siguen pendientes. A partir de esta actualización, la rama de trabajo es `Joel/fase7-entrenamiento`.

## 21. Resultados CAUCAFall V2 en Colab (02/12/2026)

La instalación de Ultralytics tras el reinicio resolvió el error anterior. La ejecución terminó en GPU (dispositivo CUDA 0, PyTorch 2.14.1+cu130, Ultralytics 8.4.225, scikit-learn 1.6.1), en 75,31 s. Se recuperaron informe, selección en validación y predicciones originales de la carpeta privada `resultados_caidas_cauca/20261202_201939_206285`. Se recalcularon las métricas de las tres particiones a partir de las 100 predicciones individuales; coincidencia exacta.

### 21.1 Selección de candidato

| Candidato en val | Umbral | VP | VN | FP | FN | Recall | Especificidad | Exactitud equilibrada |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Regresión logística | 0,90 | 9 | 10 | 0 | 1 | 90 % | 100 % | 95 % |
| Random forest | 0,625 | 10 | 9 | 1 | 0 | 100 % | 90 % | 95 % |

Ambos alcanzaron la meta preestablecida de sensibilidad mínima 87,5 % en val y empataron en exactitud equilibrada. La regla fijada antes de analizar test eligió regresión logística por menor FP; el bosque aleatorio no se evaluó en test para escoger retrospectivamente un ganador. Umbral congelado 0,90.

| Partición | N | VP | VN | FP | FN | Precisión | Recall | Especificidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Train | 60 | 24 | 30 | 0 | 6 | 100 % | 80 % | 100 % | 88,89 % |
| Val | 20 | 9 | 10 | 0 | 1 | 100 % | 90 % | 100 % | 94,74 % |
| Test | 20 | 8 | 10 | 0 | 2 | 100 % | 80 % | 100 % | 88,89 % |

![Figura 24. Matriz CAUCAFall en test](figuras/24_cauca_colab_matriz.svg)

### 21.2 Error por actividad y cobertura

Los dos participantes de test tuvieron 4/5 caídas detectadas. Las dos omisiones corresponden a caída hacia delante (S09 y S10), no a falta de cobertura mínima. Se detectaron 2/2 caídas hacia atrás, izquierda, derecha y desde sentado, respectivamente. Ninguna actividad normal activó alarma (10 clips). Dos ejemplos por actividad no permiten generalizar por tipo de caída.

![Figura 25. Sensibilidad por tipo de caída](figuras/25_cauca_colab_actividad.svg)

| Partición | Cobertura media caja | Cobertura media torso | Clips sin cobertura mínima |
|---|---:|---:|---:|
| Train | 94,17 % | 93,44 % | 0/60 |
| Val | 91,41 % | 90,63 % | 0/20 |
| Test | 93,28 % | 92,19 % | 0/20 |

![Figura 26. Cobertura de señales](figuras/26_cauca_colab_cobertura.svg)

El respaldo geométrico permitió producir 100/100 vectores válidos en este corpus. No cabe afirmar que sea una mejora controlada frente a GMDCSA (corpus y participantes distintos). Precisión de 100 % representa solo ocho alarmas verdaderas y diez negativos sin falsa alarma, no garantía operativa.

**Decisión:** candidato experimental, cumple la meta de validación por clip, pero no supera 80 % de sensibilidad en prueba. Mantener pesos en Drive y no activar en Fase 8. Siguiente hito: evaluar en videos continuos con anotaciones temporales y nuevas personas/escenarios, incluyendo caídas hacia delante y actividades confundibles; medir omisiones, alarmas falsas por hora y latencia. No diagnostica infartos, lesiones o incidentes infantiles.

Evidencias: [informe](evidencias_fase7/cauca_colab_informe.json), [selección](evidencias_fase7/cauca_colab_seleccion_validacion.json), [predicciones](evidencias_fase7/cauca_colab_predicciones.json).

## 22. Evaluación de cierre y preparación de Fase 8 (02/12/2026)

Se congelan los candidatos existentes, sin reentrenar ni seleccionar umbrales sobre las pruebas consultadas. El objetivo es diagnosticar el cambio de comportamiento al pasar de clips/cuadros individuales a ventanas o grabaciones completas. No se trata de validación independiente ni de vigilancia operativa.

### 22.1 Audio: repetición temporal de SESA

El umbral 0,60 y el artefacto original no cambian. Ventanas de 4 s con paso de 1 s, disparo de alarma por clip si alguna ventana supera el umbral y agrupación de señales consecutivas. Comparación con los 105 clips test ya consultados:

| Método | VP | FN | FP | VN | Recall | Precisión | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Clip completo (Colab) | 19 | 2 | 1 | 83 | 90,48 % | 95 % | 92,68 % |
| Ventanas (diagnóstico local) | 19 | 2 | 5 | 79 | 90,48 % | 79,17 % | 84,44 % |

![Figura 27. Audio por ventana](figuras/27_audio_replay.svg)

La repetición local usó scikit-learn 1.8 y generó advertencia de compatibilidad con el artefacto entrenado en 1.6.1. Por ello se reprodujo en Colab con versión fijada (véase sección 23). Los cinco episodios falsos se observaron en 660,50 s de clips negativos; su extrapolación aritmética (27,25 episodios/hora) no equivale a una medición sobre una hora continua. No hay etiqueta de instante exacto del evento. Se descarta activación automática. Evidencias: [métricas](evidencias_fase7/audio_replay_local.json), [predicciones](evidencias_fase7/audio_replay_local_predicciones.json).

### 22.2 Armas: grabaciones completas del test UCLM

Se recuperaron las 26 grabaciones del test ya consultado de UCLM, verificando las huellas originales frente al manifiesto anterior: 16 positivas, 10 negativas. Se conservan anotaciones por cuadro (24 intervalos consecutivos de visibilidad), resolución, FPS, duración y número de fotogramas. Los archivos siguen sujetos a CC BY-NC 3.0 y se guardan en Drive privado para el uso académico no comercial.

![Figura 28. Compresión UCLM completa](figuras/28_uclm_continuo_compresion.svg)

231 744 819 bytes originales → 180 782 457 bytes de video H.264 (21,99 % de ahorro; SSIM mínimo 0,991084). ZIP con manifiesto/anotaciones: 182 563 007 bytes, dividido en dos partes verificadas SHA256. Exposición negativa total: 89,06 s; positiva: 156,08 s. La evaluación fijada toma cinco muestras/s y umbral 0,05 ya existente, compara alarma de una muestra frente a una regla diagnóstica fija de dos muestras consecutivas. Reporta resultados por muestra, grabación, intervalos anotados, retraso respecto a visibilidad y episodios falsos; no considera cuadros sin anotación de un video positivo como negativos confirmados. La corta exposición negativa impide deducir una tasa real de vigilancia. Resultados de inferencia en sección 23.

Evidencias: [manifiesto](evidencias_fase7/uclm_continuo_manifest.json), [configuración y huellas](evidencias_fase7/uclm_continuo_config.json).

### 22.3 Caídas: repetición y transferencia

Con el candidato de CAUCAFall V2 congelado a 0,90, se evalúan ventanas de 6 s, paso de 2 s, sobre los 20 clips test de CAUCAFall y 64 clips de GMDCSA ya consultados (corpus distinto no usado para ajustar este candidato). No son una nueva prueba ciega. Se comparan clip completo y ventanas; se registra cobertura y se conservan omisiones, incluida falta de cobertura. No hay etiquetado temporal exacto de caídas para calcular latencia. El servidor de UR Fall devolvió descargas incompletas durante los intentos; no se usaron datos parciales. Resultados en sección 23.

### 22.4 Correlación y revisión humana

Se implementó un correlador temporal de señales por cámara, con coincidencia en 5 s y supresión de repetición de 10 s. Arma visible, sonido compatible con disparo o agresión pueden originar una solicitud de revisión de posible incidente violento; caída + zona configurada puede originar revisión de posible caída en zona. No atribuye identidad, edad, delito, intención, diagnóstico ni lesión; ni fusiona scores de modelos como probabilidades. La ausencia de cobertura se reporta explícitamente. No se envían alertas reales ni se modifica el monitor actual.

Pasaron 12 pruebas del correlador y 10 del evaluador de cierre. La ejecución del escenario sintético guardó 9 eventos de revisión; es una prueba funcional, no desempeño del detector. [Entrada sintética](evidencias_fase7/correlacion_escenario_sintetico.jsonl), [salida](evidencias_fase7/correlacion_eventos_sinteticos.jsonl), [contrato de Fase 8](CONTRATO_INTEGRACION_FASE8.md).

### 22.5 Estado del cierre

Los pesos experimentales anteriores se conservan. El paquete de evaluación y las dos partes UCLM están en Drive privado. Ejecutar la última celda de [CONTINUAR_COLAB.md](CONTINUAR_COLAB.md); los resultados se guardan por ejecución en `resultados_cierre_fase7/`. El informe llegó y se verificó; véase la sección 23. El cierre académico del prototipo no acredita un producto de seguridad: faltan nuevos corpus autorizados, anotaciones específicas de asaltos y accidentes domésticos, cámaras objetivo y exposición normal prolongada. Las señales visibles no diagnostican infarto ni prueban robo, muerte o lesión.

## 23. Resultados finales y decisión de cierre (02/12/2026)

La última ejecución finalizó en GPU CUDA 0, con 105 clips de audio, 84 clips de caídas y 26 grabaciones de armas (215 archivos; todos procesados). Tiempo sumado de etapas: 238,04 s (audio 13,79; caídas 116,09; armas 108,15). El directorio privado de salida es `resultados_cierre_fase7/20261202_204841_363793/` (15:48:41 de Perú al inicio). Se recuperaron informe y tres exportaciones de predicciones, se resguardaron sus huellas SHA256 y se recalcularon las métricas, alarmas, cobertura e intervalos: coincidencia con el informe. No es una nueva inferencia independiente.

### 23.1 Audio por ventanas

Se reproducen exactamente los resultados locales: VP 19, FN 2, FP 5, VN 79; sensibilidad 90,48 %, precisión 79,17 %, especificidad 94,05 %, F1 84,44 %. Los cinco falsos positivos corresponden a cuatro clips casuales y una sirena (ninguna explosión). En la evaluación previa por clip, FP=1 y F1=92,68 %. Por ventanas se conserva sensibilidad pero empeora precisión. La exposición negativa fue de 660,50 s y cinco episodios falsos; extrapolación matemática de 27,25/h, no medición de una hora real. No activar automáticamente.

### 23.2 Caídas: prueba temporal y transferencia

| Corpus y método | VP | FP | VN | FN | Recall | Precisión | Especificidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CAUCAFall, clip | 8 | 0 | 10 | 2 | 80 % | 100 % | 100 % | 88,89 % |
| CAUCAFall, ventanas | 9 | 2 | 8 | 1 | 90 % | 81,82 % | 80 % | 85,71 % |
| GMDCSA, clip | 26 | 3 | 29 | 6 | 81,25 % | 89,66 % | 90,63 % | 85,25 % |
| GMDCSA, ventanas | 26 | 5 | 27 | 6 | 81,25 % | 83,87 % | 84,38 % | 82,54 % |

![Figura 29. Sensibilidad y especificidad de caída en dos corpus](figuras/29_caidas_cierre_metricas.svg)

La repetición del clip CAUCAFall coincide con el ensayo original. Se recuperó una de las dos caídas hacia delante con ventanas; los dos FP restantes son arrodillarse y recoger un objeto. La exactitud equilibrada cae del 90 al 85 %. En GMDCSA, las ventanas no mejoran sensibilidad y añaden dos FP; dos ventanas sin cobertura, ningún clip completo sin cobertura. La transferencia es diagnóstica, ya se consultó ese corpus.

![Figura 30. Actividades que provocan alarmas en CAUCAFall](figuras/30_caidas_cierre_actividad.svg)

Hubo 3 episodios falsos en 118,95 s negativos CAUCAFall y 5 en 298,48 s GMDCSA; extrapolaciones de 90,79/h y 60,31/h, respectivamente, con clips breves (no tasas operativas). No se dispone de instante exacto de caída. Resultados experimentales.

### 23.3 Armas: prueba sobre grabaciones completas

| Método | VP | FP | VN | FN | Recall | Especificidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Una muestra, por muestra | 370 | 172 | 276 | 123 | 75,05 % | 61,61 % | 71,50 % |
| Dos consecutivas, por muestra | 323 | 130 | 318 | 170 | 65,52 % | 70,98 % | 68,29 % |
| Una muestra, por grabación | 16 | 10 | 0 | 0 | 100 % | 0 % | 76,19 % |
| Dos consecutivas, por grabación | 16 | 9 | 1 | 0 | 100 % | 10 % | 78,05 % |

![Figura 31. Alarmas por grabación e intervalos](figuras/31_armas_cierre_grabaciones.svg)

![Figura 32. Desempeño por muestra](figuras/32_armas_cierre_muestras.svg)

Las 941 muestras elegibles comprenden 493 cuadros anotados con arma visible y 448 muestras de grabaciones negativas. Cuadros no anotados de grabaciones positivas no se consideran negativos. La coincidencia localizada es **temporal** con la visibilidad anotada; no demuestra superposición espacial de cajas (IoU). Las dos reglas alertan dentro de intervalos en todas las 16 grabaciones positivas, pero la primera también alerta en todas las 10 negativas y la persistencia en 9. La segunda reduce episodios falsos de 42 a 25 en apenas 89,06 s negativos y reduce intervalos visibles detectados de 24/24 a 21/24. El retraso mediano del primer muestreo con alarma en los intervalos detectados es 0,10/0,20 s, respectivamente; no equivale a latencia extremo a extremo. Umbral 0,05 congelado, sin recalibración en este test. No se acepta para integración real.

### 23.4 Conclusión final de Fase 7

Se cierra el trabajo académico de preparación, entrenamiento, diagnóstico y documentación. Se mantienen todos los pesos como candidatos experimentales; el monitor actual está intacto. El resultado evidencia que los ensayos por clip no bastan para una aplicación de seguridad: repetir ventanas aumenta falsos positivos y una tasa de detección alta con alarmas indiscriminadas no es un resultado aceptable. En Fase 8 puede probarse el contrato de revisión con datos simulados u observación controlada, no activar alertas reales ni fusionar automáticamente con main. Continúan pendientes de investigación los asaltos específicos, las emergencias médicas y los accidentes infantiles: no existe validación específica para tales eventos. Antes del despliegue se requieren corpus nuevos, autorización de datos, cámaras objetivo, actividad normal prolongada y criterios de aceptación fijados sin mirar test.

**Evidencias de cierre:** [informe](evidencias_fase7/cierre_colab_informe.json), [audio](evidencias_fase7/cierre_colab_predicciones_audio.json), [caídas](evidencias_fase7/cierre_colab_predicciones_caidas.json), [armas](evidencias_fase7/cierre_colab_predicciones_armas.json), [verificación](evidencias_fase7/cierre_colab_verificacion.json). Reproducir el recálculo sin GPU: `python fase7/backend/verificar_resultados_cierre.py`.
