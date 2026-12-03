# Evidencias técnicas — Fase 1

[Volver al informe](../INFORME_TECNICO_FASE1.md) · [Manifiesto SHA-256](../MANIFIESTO_SHA256.json)

**Fuente:** `Informe_Fase_1_Seguridad_con_Vision_CON_EVIDENCIAS.docx`, SCV-INF-F01 v1.1 (19/10/2026), entregado por el responsable de Fase 1. Incluye 119 figuras de pruebas originales. Esta carpeta contiene diez imágenes seleccionadas, no las 119; las demás se conservan en el documento original privado.

Las imágenes de esta carpeta se exportaron del Word sin modificar los resultados. Las figuras 073 y 114 tienen rectángulos opacos para ocultar direcciones o identificadores de red. Las figuras 021 y 070 se recortaron a la ventana de la aplicación y se cubrió el rostro con un rectángulo opaco. Los registros de consola y la estructura de carpetas se presentan como transcripciones en el informe; las capturas quedan como fuentes de respaldo. Se reexportaron a JPEG sin metadatos originales. No son capturas nuevas ni reconstrucciones de una prueba.

| Figura | Archivo de GitHub | Qué documenta | Límites |
|---|---|---|---|
| 008 | [Imagen verde](008-webcam-imagen-verde.jpg) | Incidencia inicial de webcam | No es una prueba satisfecha de visualización. |
| 021 | [Webcam operativa](021-webcam-operativa-rostro-oculto.jpg) | Visor con imagen real y controles Guardar/Salir | Recorte de la ventana y rostro oculto. |
| 022 | [Captura JPEG](022-webcam-jpeg.jpg) | Cuatro archivos JPEG y liberación de webcam | No incluye las fotos originales. |
| 064 | [Flutter analyze](064-flutter-analyze.jpg) | Análisis estático sin incidencias | No prueba el uso de hardware. |
| 065 | [Flutter test](065-flutter-test.jpg) | Una prueba automatizada aprobada | No garantiza todas las funciones de Android. |
| 070 | [Video Android](070-android-video-rostro-oculto.jpg) | Visor de video e indicador de grabación | Recorte de la ventana y rostro oculto. |
| 073 | [MP4 Android](073-android-mp4-ip-oculta.jpg) | Cuatro MP4 registrados como guardados, HTTP 200 | IP de origen oculta; no incluye los MP4. |
| 089 | [Webcam USB remota](089-usb-remota-archivos.jpg) | Fotografía y grabación iniciada | No muestra cierre/reproducción del MP4. |
| 114 | [EZVIZ TCP](114-ezviz-tcp-red-oculta.jpg) | Conexión al puerto 8771 por ZeroTier | Direcciones e ID de interfaz ocultos; no equivale a video. |
| 117 | [Archivos de fuentes externas](117-ezviz-archivos.jpg) | Estructura de carpetas y nombres de JPEG/MP4 | No contiene sus datos audiovisuales. |

## Trazabilidad del informe completo

| Figuras originales | Apartado | Contenido |
|---|---|---|
| 001–008 | 6.1.1 | Preparación Python, dependencias e imagen verde. |
| 009–019 | 6.1.2 | Correcciones de adquisición y guardado. |
| 020–023 | 6.1.3 | Validación de controles y JPEG local. |
| 024–031 | 6.2.1 | App Flutter, permisos y servidor. |
| 032–041 | 6.2.2 | Gradle/Kotlin, correcciones y compilación. |
| 042–055 | 6.2.3 | Imágenes móviles, conectividad y primeras pruebas de video. |
| 056–068 | 6.2.4 | Correcciones de grabación, formato y pruebas Flutter. |
| 069–074 | 6.2.5 | Verificación de video móvil. |
| 075–086 | 6.3.1 | ZeroTier, emisor USB, firewall y conectividad. |
| 087–091 | 6.3.2 | Recepción y almacenamiento de webcam remota. |
| 092–098 | 6.4.1 | Diagnóstico de RTSP EZVIZ no concluido. |
| 099–111 | 6.4.2 | EZVIZ Studio, OBS, identificación de fuente y puente. |
| 112–119 | 6.4.3 | Red privada, receptor y grabación EZVIZ. |

## Política de conservación

No subir a Git cámaras grabadas, fotografías de personas o viviendas, contraseñas, claves temporales, identificadores privados, URLs con tokens o capturas de conversaciones. Antes de una ampliación del informe, revisar las evidencias individualmente y conservar el original privado. Los videos MP4 y JPEG de las pruebas no forman parte del DOCX como archivos reproducibles: conservarlos localmente de manera autorizada si están disponibles para una futura demostración.

Las huellas SHA-256 del manifiesto permiten comprobar que los derivados de esta carpeta no han cambiado. No validan por sí solas la autenticidad de los ensayos.
