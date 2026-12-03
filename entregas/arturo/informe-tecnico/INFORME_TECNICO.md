# SeguridadConVision
## Informe técnico consolidado
Entrega de Arturo · Fases 1 a 3 y transición a Fase 4 · 2 de diciembre de 2026

## Estado de la entrega
La base abre fuentes de video y guarda capturas. La Fase 2 combina detección, seguimiento local y evidencias en CUDA. La Fase 3 analiza archivos para detectar indicios de armas visibles, peleas y disparos y genera un informe para revisión humana. La Fase 4 se definió como historial de eventos, permisos y revisión compartida. Supabase es la opción elegida para la comparación técnica, con la integración todavía pendiente.

| Fase | Resultado documentado |
|---|---|
| 1. Captura | Webcam, video local y entrada por red. Captura de fotos. |
| 2. Detección y seguimiento | Demo local verificada con CUDA, fotos, MP4 e IDs temporales. Cámara Android probada por Wi-Fi local. |
| 3. Revisión de riesgos | Demo por archivos. Clasificador de peleas entrenado y evaluado. Ensayos exploratorios de objetos visibles y audio. |
| 4. Gestión de los eventos | Alcance propuesto. Falta implementar persistencia en nube, autenticación y panel compartido. |

## Entorno empleado
Windows, Ryzen 7 8845HS, RTX 3050 Laptop de 6 GB de VRAM y aproximadamente 16 GB de RAM. Python 3.11, PyTorch con CUDA 12.8, Ultralytics, OpenCV y NumPy para video. ByteTrack para asociación temporal. Transformers para Grounding DINO y AST.

## 1. Captura y evidencias
La base recibe cuadros desde webcam, archivo y fuentes de red compatibles. El monitor mantiene un solo cuadro reciente, descarta imágenes antiguas y reintenta la conexión. El operador puede guardar el cuadro original y el anotado.

IP Webcam en Android mostró pantalla negra inicialmente. Se verificó primero que la cámara nativa funcionaba y luego se comprobó el flujo HTTP con la aplicación abierta. Al cerrarse IP Webcam, el receptor dejó de recibir cuadros. El ensayo válido registró 537 cuadros en 60,31 segundos a 8,90 FPS, con foto y MP4 de 150 cuadros verificados. La calidad depende de la captura y la transmisión del teléfono.



## 2. Mejora de detección
Se compararon YOLO11s, YOLO11m y variantes YOLOE. Algunas configuraciones ampliaron las categorías, pero también confundieron audífonos, celulares, mouse y muebles. Subir la resolución o cambiar a un modelo más grande no aportó una mejora consistente.

Se entrenó YOLO11n con 403 imágenes y 928 cajas de Open Images. Se usaron siete clases, dos etapas de 20 épocas, entrada de 512 píxeles, batch 2 y caché desactivada. La validación pública tuvo 144 imágenes y 239 cajas. Otras 26 capturas privadas quedaron fuera del entrenamiento.

Se conservó YOLOE11s PF para personas y la mayoría de categorías. El especialista reemplaza las predicciones de celular y audífonos. Reemplazar otras clases empeoraba su detección. En pruebas con capturas privadas, las imágenes con falso celular bajaron de cuatro a cero y los audífonos pasaron de 0/25 a 16/25 en presencia.

![Gráfica de deteccion](deteccion.svg)

Sobre las 144 imágenes y con confianza 0,40 e IoU mínimo 0,50, los celulares tenían 12 aciertos de 30 y pasaron a 26 de 30. Sus falsos positivos pasaron de 5 a 7. Los audífonos pasaron de 0 a 7 aciertos de 26, con 4 falsos positivos tras el cambio. Personas se mantuvo en 65/98.

La AP50 media de siete clases fue 0,3931 antes y 0,4988 después. Las anotaciones son parciales y la validación sirvió para seleccionar el perfil. Estas cifras describen esa muestra. El mouse de perfil, el ventilador tapado y el peine siguen siendo casos difíciles.



## 3. Seguimiento y rendimiento
ByteTrack asocia detecciones por clase y asigna IDs temporales. Se dibujan trayectorias de hasta 30 puntos y se escribe seguimiento.jsonl. Se reinicia la asociación ante cortes o saltos largos. La regla de intrusión existente usa ocupación de una zona rectangular.

En un replay de una foto con desplazamiento simulado, ByteTrack mantuvo el ID principal tras tres cuadros negros. Hubo un ID inicial que cambió al arrancar y un ID adicional por una caja incorrecta. Falta probar cruces, oclusiones y escenas con varias personas. El conteo de IDs puede incluir falsos positivos y cambios de asociación.

![Gráfica de rendimiento](rendimiento.svg)

Las sesiones tienen distintos modelos, fuentes y duraciones. Los FPS son mediciones de cada sesión y el monitor tiene un límite configurado. La prueba combinada con seguimiento del 30/11 procesó 1.084 cuadros en 120,52 s a 8,99 FPS. La mediana de procesamiento fue 55,81 ms y p95 fue 60,77 ms. Pico muestreado de RAM del proceso 1.532,2 MB y de VRAM asignada por PyTorch 186,6 MB. Se verificaron nueve pares de fotos y el MP4 completo de 15 segundos.

## Grabación y conexión
Se corrigió el desfase de MP4 escribiendo a frecuencia fija con el reloj de la sesión. Se repiten cuadros en huecos breves y se corta el segmento en interrupciones largas. La verificación posterior reabre las fotos y decodifica todos los cuadros del MP4.

ZeroTier quedó preparado. La última consulta documentada en octubre mostró ACCESS_DENIED. Falta autorizar el nodo, confirmar su IP y probar los transmisores USB y EZVIZ de los compañeros. El ensayo con Android comprueba Wi-Fi local.



## 4. Fase 3 y análisis de riesgos
El análisis integrado procesa un MP4 y acepta una pista WAV PCM16 opcional de 16 kHz. Vincula los informes de objetos visibles, peleas y audio. Las salidas quedan pendientes de revisión humana. El monitor también permite marcar incidentes manualmente y guardar evidencias.

## Objetos visibles
YOLOE y Grounding DINO con la consulta inicial fallaron en las dos imágenes públicas de referencia. Grounding DINO confundió la pistola con un control remoto o mouse y omitió el cuchillo. Consultas separadas recuperaron las etiquetas esperadas, pero mezclaron categorías y marcaron indicios en 17 de 26 imágenes negativas. Mediana de 747,27 ms por imagen en ese ensayo. Se mantuvo como herramienta experimental sobre archivos, con evidencia y tiempo del cuadro para revisión.

## Peleas
Se entrenó un clasificador lineal sobre flujo óptico. El conjunto de los autores tenía 300 clips. Se usaron 228 para entrenar, 42 para evaluar y se omitieron 30 sin fuente identificada. La partición agrupó por video original para evitar que recortes del mismo video aparecieran en ambos grupos.

![Gráfica de peleas](peleas.svg)

Detectó 17 de 25 peleas (68,0 %) y clasificó correctamente 12 de 17 clips normales (70,6 %). Un clip normal recibió una alerta en la prueba integrada. La versión posterior analiza todo el archivo en ventanas de seis segundos. El ensayo de 30 segundos produjo cinco ventanas y un clip de pelea del grupo de prueba fue marcado. Las cifras de 42 clips corresponden a la evaluación original.

## Audio
AST se ejecutó en CUDA. Dos ventanas de silencio quedaron bajo el umbral. Una grabación pública de disparo remuestreada a 16 kHz obtuvo 0,6014 frente a un umbral de 0,50. Falta medir robustez con más positivos, portazos, petardos y otros ruidos semejantes. La puntuación del modelo expresa una predicción y requiere revisión.



## 5. Registro de fallos y correcciones
| Fallo observado | Corrección aplicada o estado |
|---|---|
| Acumulación de cuadros o señal interrumpida | Buffer de un cuadro, descarte de cuadros viejos y reconexión. |
| Duración incorrecta del MP4 | Grabación con reloj de sesión y verificación por decodificación completa. |
| Diferencias en la API de OpenCV 5 | Comprobación de la función opcional de registro. El clasificador de peleas usa NumPy al comprobar que cv2.ml faltaba. |
| RAM elevada durante entrenamiento | Batch 2, cuatro hilos, sin caché y comprobación de memoria. |
| Confusiones entre celular, mouse y audífonos | Especialista para dos clases. Pendientes las confusiones restantes. |
| Falsos positivos inflados por etiquetas parciales | Evaluación condicionada a categorías con cajas o ausencia verificada. |
| Caja sin continuidad entre cuadros | ByteTrack por clase y reinicio ante cortes. |
| Detector de riesgos confunde objetos cotidianos | Se probaron consultas separadas. Persisten falsos positivos, con revisión humana. |
| Peleas limitadas a los primeros seis segundos | Inferencia por ventanas a lo largo del archivo. |
| ZeroTier sin autorización | Procedimiento de consulta y conexión listo. Pendiente el acceso de los compañeros. |

## 6. Entrega y próximos pasos
La batería documentada pasó 65 pruebas para captura, reconexión, seguimiento, evaluación y archivos. La webcam del 01/12 procesó 157 cuadros a 7,0 FPS en CUDA con el modo de revisión activo. Se verificó una foto y un MP4 de 40 cuadros, cuatro segundos. El ensayo verifica captura y evidencias. Falta probar las tres categorías de riesgo en condiciones reales de cámara.

Para la Fase 4 se propone guardar los eventos y estados de revisión en PostgreSQL, gestionar las cuentas del equipo y conservar fotos en almacenamiento privado. Supabase fue recomendado. La implementación en nube y sus permisos siguen pendientes.

## Referencias y anexos
Los informes de Fase 2 y 3, el perfil entrenado y los resultados JSON están en entregas/arturo/fase2 de la rama codex/arturo-fase2. Los archivos personales de cámara se conservan en la laptop.
Open Images: https://storage.googleapis.com/openimages/web/download_v7.html
Seguimiento: https://docs.ultralytics.com/modes/track/
Clips de peleas: https://github.com/seymanurakti/fight-detection-surv-dataset
Audio AST: https://huggingface.co/MIT/ast-finetuned-audioset-14-14-0.443
Audio de referencia: https://github.com/Stonewall-Defense/C3GD
