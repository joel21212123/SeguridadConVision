# Seguridad con Visión — informe técnico consolidado

**Proyecto de Ingeniería de Sistemas, Piura, Perú.**  
**Fecha de corte:** 5 de diciembre de 2026.  
**Versión:** Fases 1–8 integradas en `main`, edición ampliada: contexto temporal, visor móvil, detección rápida y verificación facial voluntaria.

## Resumen ejecutivo

Seguridad con Visión (SCV) es un prototipo de videovigilancia asistida por inteligencia artificial que integra adquisición de video, detección de objetos, rastreo mediante identificadores temporales, análisis de señales de riesgo, revisión humana de registros y gestión segura de evidencias. Está dirigido a usuarios autorizados de viviendas y lugares de trabajo que necesitan revisar la actividad de sus cámaras sin depender exclusivamente de la observación manual.

El aporte de ingeniería es una arquitectura modular que aprovecha cámaras existentes, combina información visual y acústica, distingue el estado de cobertura de la inferencia y conserva trazabilidad de los experimentos. No sustituye una alarma certificada, no identifica delincuentes ni diagnostica enfermedades. Los candidatos de riesgos complejos se mantienen experimentales.

La rama principal reúne las ocho fases, informes originales y código de cada integrante. El backend obtuvo 7/7 comprobaciones funcionales con Supabase real. Las suites seleccionadas de integración suman 195/195 pruebas acumuladas de lógica y contrato (100 de Fase 8 repetidas el 5 de diciembre y 95 de suites históricas); esta cifra no mide precisión de IA. Los resultados de las cámaras y modelos integrados, la compilación Android, la evaluación contextual ampliada y la verificación facial requieren validación física. Esta edición conserva las entregas originales en anexos completos, con enlaces a las evidencias y gráficas.

## 1. Problema, objetivos y alcance

La videovigilancia convencional exige revisar continuamente grabaciones y depende de las condiciones de la escena. SCV busca apoyar esa revisión mediante tecnologías de visión por computador, detección de actividad y almacenamiento de evidencias autorizado.

- Adquirir video desde webcam, Android, USB y sistemas IP autorizados.
- Detectar objetos y seguir trayectorias mediante IDs temporales, sin identificación biométrica en el monitor general.
- Evaluar señales compatibles con agresiones, caídas, armas y sonidos ambientales.
- Observar cruces de zonas configuradas; agrupar indicios en episodios y distinguir ausencia de cobertura de un resultado negativo.
- Gestionar cámaras, evidencias, estados y auditoría con permisos; preparar un visor móvil de solo lectura.
- Medir falsos positivos, omisiones, latencia y cobertura antes de considerar operación real.

La unidad de análisis de la investigación de IA es la secuencia de video o audio anotada; las unidades de evaluación cambian según la tarea (clip, cuadro, ventana o grabación). Las pruebas técnicas y las métricas de clasificación responden a preguntas distintas.

## 2. Arquitectura de la solución

La adquisición entrega el último fotograma de cada fuente, sin acumular un retraso indefinido. El detector general YOLO26n y ByteTrack generan cajas, clases y recorridos temporales. Los candidatos R3D-18, pose, armas y SESA se ejecutan de forma experimental en trabajadores separados. YAMNet añade categorías acústicas cuando se instala su entorno opcional. El monitor correlaciona señales recientes, registra episodios y actualiza una interfaz de escritorio. El visor móvil recibe una representación del monitor por HTTPS privado.

**Flujo:** Cámara autorizada → captura reciente → YOLO26/ByteTrack y candidatos temporales → contexto y revisión local → puente de cruces autorizado → FastAPI y Supabase → revisión y auditoría.

El canal móvil de solo lectura es independiente de la escritura de eventos del backend. No transmite automáticamente predicciones de los candidatos a Supabase. Los pesos privados, datos de entrenamiento y credenciales no forman parte del repositorio.

| Capa | Tecnologías | Responsabilidad |
|---|---|---|
| Captura | OpenCV, cámara USB, Android, RTSP/HTTP, OBS | Video reciente, conexión y evidencias |
| Percepción | YOLO26n, ByteTrack, PyTorch, torchvision | Objetos, IDs y candidatos temporales |
| Audio | FFmpeg, SESA, MediaPipe YAMNet | Audio autorizado, señales y categorías |
| Contexto | Reglas de cruces, episodios, actividad en ROI | Agrupación temporal y revisión humana |
| Backend | FastAPI, PostgreSQL, Supabase Auth/Storage | Roles, evidencias privadas y auditoría |
| Visualización | OpenCV, Flutter, HTTPS local | Monitor PC y Android de solo lectura |

## 3. Fase 1 — captura y conectividad

Se implementaron webcam local, grabación y fotografías, receptor de imágenes desde Android, fuentes externas USB y cámara EZVIZ indirecta. La prueba EZVIZ utilizó EZVIZ Studio y OBS Virtual Camera; no se acreditó RTSP directo. La conexión remota se ensayó mediante una red privada ZeroTier autorizada.

| Caso histórico | Resultado |
|---|---|
| Webcam local | Vista y JPEG guardado |
| Android hacia Python | Fotografía y MP4 al detener sesión |
| USB remota | Video, foto y MP4 verificados |
| EZVIZ mediante OBS | Cámara virtual reconocida |
| EZVIZ hacia receptor remoto | Conexión TCP, video y evidencias verificados |
| Rendimiento y estabilidad global | Pendiente medición sistemática |
| MP4 de webcam local | No demostrado en la entrega original |

El informe original contiene ocho casos funcionales validados de diez previstos. Se documentaron pantalla verde, problemas de ruta, Gradle/Kotlin, conexión TCP y restricciones del flujo RTSP. Los casos históricos no se presentan como pruebas nuevas de la Fase 8. Las evidencias originales están custodiadas y las seleccionadas incorporadas a Git con datos sensibles ocultos.

Fuente: [informe técnico Fase 1](fase1/INFORME_TECNICO_FASE1.md) y [índice de evidencias](fase1/evidencias/INDICE.md).

## 4. Fase 2 — detección y seguimiento de objetos

La entrega de Arturo utilizó históricamente YOLOE11s con un especialista YOLO11n para teléfonos y audífonos. Empleó 403 imágenes de entrenamiento de Open Images (928 cajas) y 144 imágenes públicas de evaluación (239 cajas). Se descartó sustituir indiscriminadamente al detector general porque algunas clases empeoraban. El proyecto integrado utiliza YOLO26n como detector general; los valores históricos del especialista no deben atribuirse a YOLO26.

| Indicador histórico del 28/10/2026 | Resultado |
|---|---|
| Celular, precisión | 70,6 % → 78,8 % |
| Celular, recall | 40,0 % → 86,7 % |
| Audífonos, precisión / recall | 63,6 % / 26,9 % |
| AP50 media (7 clases) | 0,3931 → 0,4988 |
| Webcam CUDA, ensayo 30/11 | 1084 cuadros / 120,52 s = 8,99 FPS |
| Pruebas automatizadas | 65/65 |

Las principales limitaciones fueron confusiones de objetos similares, anotaciones parciales y baja sensibilidad de clases específicas. El test se consultó para seleccionar el perfil; no es una prueba externa ciega. ByteTrack asigna ID por sesión y clase; puede cambiarlo por oclusión, pérdida de detección o cruce de personas. No establece identidad personal.

Fuente: [informe técnico Fase 2](entregas/arturo/fase2/INFORME_FASE_2.md) e [informe ampliado](entregas/arturo/informe-tecnico/INFORME_TECNICO.md).

## 5. Fase 3 — zonas, revisión y análisis de riesgos

Se implementaron alertas locales por entrada a zona, captura y registros JSONL. La entrega ampliada de Arturo incluyó experimentos de clasificación de peleas en ventanas, AST acústico y Grounding DINO para armas. Se comprobaron procesamiento de archivos y evidencias de una sesión webcam CUDA (157 cuadros a 7 FPS). El resultado no valida sensibilidad en cámaras reales. Los errores de armas y ruido acústico motivaron la evaluación separada de Fase 7.

La regla de zona actual exige haber observado un mismo ID temporal fuera y después dentro, con confirmaciones consecutivas. Una persona ya dentro al iniciar o una pérdida de señal no genera automáticamente una entrada. La zona es configurable y el cruce no determina intrusión delictiva. El puente de Fase 8 permite prevalidar, autorizar y registrar cruces observados, sin enviar candidatos experimentales.

Fuente: [informe Fase 3](entregas/arturo/fase2/INFORME_FASE_3.md).

## 6. Fases 4 y 5 — seguimiento y gestión de eventos

La entrega preliminar de Gabriel evaluó registros ficticios de IDs y la revisión de eventos mediante SQLite. Se comprobaron consistencia, duplicados, persistencia, conflictos y registros de revisión, sin ejecutar inferencia de imágenes. La integridad de la entrega fue 149/149 archivos; la suite ampliada obtuvo 25/25 pruebas propias y 17/17 pruebas originales seleccionadas, total 42/42.

Esta entrega preserva una simulación local útil para verificar lógica. No se confunde con el seguimiento visual de ByteTrack de Arturo, que el monitor integrado reutiliza. El evento ficticio y sus metadatos no se importan a la base real. La Fase 5 requería un contrato autenticado; el backend de Fase 6 y el puente posterior cubren el registro real controlado de zonas, no la detección certificada de riesgos complejos.

Fuente: [informe Fases 4–5](entregas/gabriel/INFORME_TECNICO.md).

## 7. Fase 6 — backend y Supabase

El backend FastAPI se ejecuta en Windows mediante Uvicorn local. Integra Supabase Auth, PostgreSQL, Data API y Storage privado, con roles por sede, políticas Row Level Security, validación de acceso, actualización versionada e historial de auditoría. Se verificaron seis tablas y veinte políticas. El contrato distingue registros técnicos de datos de entrenamiento.

En la Dell del responsable se ejecutó un flujo real 7/7 el 2 de diciembre de 2026. La evidencia se conserva en los registros del proyecto.

| Comprobación real | Resultado |
|---|---|
| Cámara técnica en la base | OK |
| Evento técnico | OK |
| Reintento idempotente | Un solo evento |
| Imagen privada y SHA-256 | Subida y descarga verificadas |
| Acceso sin autenticación | Bloqueado |
| Revisión humana y versión | Descartado, versión 2 |
| Auditoría | Cuatro acciones verificadas |

Las pruebas demuestran el backend dentro del alcance definido, no un despliegue público ni reconocimiento de incidentes. Los usuarios requieren cuentas individuales y roles mínimos; nunca compartir claves secretas. La prueba de Fase 6 permanece separada de la evaluación de IA.

Fuente: [informe técnico Fase 6](fase6/INFORME_TECNICO_FASE6.md), [evidencia Windows](fase6/evidencias/flujo_windows_real.json).

## 8. Fase 7 — entrenamiento, experimentos y resultados

### 8.1. Datos y particiones

Se utilizaron fuentes públicas documentadas y ejemplos de varias tareas. De 300 clips del conjunto inicial de peleas, 31 sin procedencia fiable se excluyeron. AIRTLab añadió 230 clips seleccionados de 115 escenas y dos cámaras; las vistas de una misma escena no cruzaron las particiones. En total se utilizaron 731 videos válidos como clips de aprendizaje/evaluación o fuentes de fotogramas.

| Dataset | Tarea | Videos válidos | Fuentes en train |
|---|---|---:|---:|
| Surveillance Camera Fight | Peleas/no peleas | 269 | 212 |
| AIRTLab | Agresión/no violencia | 230 | 130 |
| GMDCSA24 | Caída/actividad cotidiana | 64 | 32 |
| CAUCAFall v5 | Caída/actividad cotidiana | 100 | 60 |
| UCLM | Armas/no armas | 68 | 30 |
| Total | | 731 | 464 |

El conjunto de UCLM aportó 272 cuadros (120 train) procedentes de 68 grabaciones. Adicionalmente, SESA aportó 585 clips acústicos (384 train, 96 val y 105 test), y Simuletic, 60 imágenes sintéticas de armas (36 train). No se cuentan los 272 cuadros como videos adicionales. Las imágenes históricas de detección general de Fase 2 se reportan aparte. Los 215 archivos procesados en la evaluación final son repetición diagnóstica de conjuntos ya consultados y no se suman al corpus.

La preparación incluyó hashes, particiones por grabación/participante, verificación de decodificación y compresión H.264 con control SSIM. Los dos corpus iniciales se conservaron en Supabase privado; otros lotes y pesos, en Drive privado. La infraestructura se probó con Colab CPU y GPU, sin incluir credenciales ni datasets en Git.

### 8.2. Selección de modelos

R3D-18 preentrenado Kinetics400 V1 extrae rasgos espacio-temporales y ajusta una pequeña cabeza binaria para agresión. Se comparó con un flujo óptico de referencia y un segundo entrenamiento con AIRTLab. Las caídas usan YOLO26n-pose, rasgos geométricos y regresión logística; el candidato CAUCAFall incorpora respaldo por caja. El candidato de arma UCLM utiliza YOLO26n ajustado. SESA extrae características temporales y espectrales y ajusta regresión logística.

| Modelo / prueba | Resultado | Decisión |
|---|---|---|
| Flujo óptico de referencia | 25/25 peleas detectadas; 15/17 negativos con falsa alarma | Rechazado |
| R3D-18 V1, 42 clips test | 21 VP, 7 FP, 10 VN, 4 FN; precisión 75 %, recall 84 % | Experimental |
| R3D-18 V2 + AIRTLab | Recall histórico 44 % frente a 84 % de V1 | No sustituir V1 |
| SESA, test por clip | 19/21 positivos; 1/84 negativos con falsa alarma | Experimental |
| GMDCSA24, test | 6/8 caídas; 1/8 actividades normales con alarma | Experimental |
| CAUCAFall V2, test | 8/10 caídas; 0/10 negativos con alarma; F1 88,89 % | Experimental |
| UCLM, prueba por cuadro | mAP50 23,19 %; recall 57,81 % | No habilitar operación |

VP = verdadero positivo; FP = falso positivo; VN = verdadero negativo; FN = falso negativo. Precisión = VP/(VP+FP); recall = VP/(VP+FN); F1 combina precisión y recall. La AP50 del detector usa coincidencia de caja a IoU 0,50; no es la misma unidad que un clip.

### 8.3. Cierre diagnóstico de Fase 7

Se procesaron 215 archivos en GPU, en 238,04 segundos de etapas sumadas: 13,79 s audio, 116,09 s caídas y 108,15 s armas. Los umbrales fueron congelados antes de repetir los ensayos temporales. Esta repetición sobre conjuntos consultados no es una evaluación independiente.

| Evaluación por ventanas / grabación | Resultado |
|---|---|
| SESA (105 clips) | 19 VP, 5 FP, 79 VN, 2 FN; F1 84,44 % |
| CAUCAFall (20 clips) | 9 VP, 2 FP, 8 VN, 1 FN |
| GMDCSA (64 clips) | 26 VP, 5 FP, 27 VN, 6 FN |
| UCLM (26 grabaciones) | 16/16 positivas alertadas; 10/10 negativas alertadas |
| UCLM con persistencia | 9/10 grabaciones negativas alertadas |

El candidato de armas produce demasiadas falsas alarmas, incluso con persistencia. Por ello se admite únicamente en prueba experimental con revisión humana, no como alarma operativa. La sensibilidad por clip no garantiza latencia, especificidad o seguridad en video prolongado. Las caídas son simuladas; no diagnostican infartos o lesiones. Las 32 figuras y predicciones de Fase 7 se conservan en sus carpetas.

Fuente: [informe técnico Fase 7](fase7/INFORME_TECNICO_FASE7.md), [evidencias](fase7/evidencias_fase7/), [figuras](fase7/figuras/).

## 9. Fase 8 — integración, fluidez y contexto

### 9.1. Integración

Se consolidaron las entregas e historiales de los integrantes en main, manteniendo ramas originales. El monitor integrado usa la señal directa, mantiene tareas pendientes acotadas y distingue video de último resultado de IA. Las cajas se dibujan sobre su propio fotograma, con una miniatura analizada cuando no coincide con el cuadro actual. La vista no sustituye continuamente el video vivo por un fotograma atrasado.

| Perfil | Detector general | Visor objetivo | Armas objetivo |
|---|---|---|---|
| Ligero | 320 px / hasta 1,5 FPS | 14 FPS | 1 FPS |
| Equilibrado | 416 px / hasta 3 FPS | 20 FPS | 2 FPS |
| Potente | 640 px / hasta 5 FPS | 24 FPS | 3 FPS |

Los FPS son límites/objetivos, no resultados medidos. La versión nueva reduce el tamaño de la imagen anotada y dibuja cajas directamente; evita renderizar a resolución completa. El modo ligero rota caída y agresión, pudiendo omitir eventos breves. La velocidad efectiva depende de cámara, red, CPU, GPU y cobertura.

### 9.2. Situaciones observables y seguimiento temporal

El monitor informa personas, vehículos y otros objetos detectados; cuando existen IDs con desplazamiento reciente muestra tránsito observado. No considera la falta de indicios prueba de seguridad. Se incorpora seguimiento de episodios con la primera y última observación positiva, persistencia, dos observaciones negativas distintas para cierre y tiempo aproximado entre indicios.

| Situación | Indicación del monitor |
|---|---|
| Tránsito observado | Recuento y movimiento de personas/vehículos |
| Primera señal de pelea | Indicio aislado para revisión |
| Señales positivas repetidas | Indicio persistente y duración entre observaciones |
| Dos observaciones posteriores sin indicio | Cierre observado y registro de fecha; no confirma seguridad |
| Cámara perdida o resultados obsoletos | Fin no determinado |
| Persona cruza zona y se detiene cerca de otra | Interacción posterior a cruce, sin asignar roles |
| Movimiento localizado con persona en acceso configurado | Actividad persistente en acceso, no fuerza comprobada |
| Arma, agresión y sonido compatibles | Coincidencia experimental de posible asalto, revisión humana |

El cierre temporal estima la separación entre evidencias positivas; no afirma duración exacta de una pelea. Las marcas UTC se derivan del reloj de recepción del equipo. El acceso requiere ROI configurable, cámara estable y cobertura; se descartan cambios globales de iluminación o movimiento de cámara. Una puerta abriéndose normalmente también puede producir actividad. No se determina si una persona es policía o delincuente.

### 9.3. Audio y riesgos armados

FFmpeg permite recibir la pista de audio autorizada de un flujo de red con audio. SESA conserva su umbral 0,60; YAMNet es opcional y clasifica 521 categorías definidas, entre ellas gritos, alarmas y sirenas, no todos los sonidos posibles. El clasificador general se ejecuta en un proceso aislado. La cámara y audio se sincronizan aproximadamente por recepción; no se atribuye un sonido a una persona concreta. El micrófono independiente no se fusiona con las señales visuales.

El detector de arma procesa cuadros recientes independientemente de la ventana de agresión/caída. Una coincidencia reciente de arma persistente con agresión o sonido compatible permite una indicación de riesgo armado, no una confirmación de delito. Los resultados experimentales se registran localmente si el operador activa esa opción. No hay envío de emergencias.

### 9.4. Entrenamiento contextual adicional (V3)

Se añadió un entrenador R3D-18 multiclase y un cuaderno Colab. Las clases previstas incluyen tránsito normal, ingreso normal, interacción física, agresión, acceso forzado anotado, asalto anotado y otra actividad. Se exige un manifiesto de intervalos anotados de 2–8 s, sin fuentes ni archivos duplicados entre particiones, y un mínimo de ejemplos por clase. Este mínimo es solo técnico.

El candidato puede reutilizar los rasgos de 512 dimensiones de agresión en el visor; se carga únicamente con un peso y SHA-256 verificables. La selección usa validación macro-F1 y se evalúa test después. No existe aún un nuevo peso contextual entrenado. UCF-Crime es una fuente potencial que incluye categorías relevantes; sus etiquetas a nivel de video no sustituyen la anotación de segmentos. Se requieren datos autorizados, nuevos negativos difíciles y prueba independiente.

Fuente: [entrenamiento contextual V3](fase7/CONTEXTO_V3.md) y [cuaderno Colab](fase7/ENTRENAR_CONTEXTO_COLAB.ipynb).

## 9.5. Ampliación de rendimiento y verificación facial voluntaria

La extensión se detalla íntegramente en la sección 15; se conservan los modelos y umbrales existentes. La detección general continúa sin identificación facial. La verificación 1:1 se ofrece exclusivamente en sesión voluntaria y aislada, no en videovigilancia pública.

## 10. Aplicación móvil — visualización del monitor

Se extendió Flutter para conservar la función de cámara móvil y ofrecer un nuevo modo de visualización. El usuario empareja PC y teléfono mediante IPv4 privada, puerto, código aleatorio efímero y huella SHA-256 del certificado HTTPS. El cliente acepta únicamente la huella introducida directamente desde la PC. Se muestra la misma representación del monitor, recuentos, riesgos, estados de episodios, audio clasificado y últimos registros. El video se actualiza hasta 2 FPS; el teléfono no graba ni controla el monitor.

El servidor es local de solo lectura y está deshabilitado por defecto. No expone la API de Fase 6 ni guarda video recibido, no utiliza autenticación de Supabase y no reemplaza roles multiusuario. Una sesión corresponde a una cámara; otras instancias autorizadas pueden tener puertos distintos. La prueba HTTPS local verificó certificado, bloqueo sin token, imagen y estado autorizados y rechazo de datos obsoletos. Falta compilar Flutter y probar Android–Windows físicamente; no se declara un APK listo.

Fuente: [guía de visor móvil](movil/MONITOR_EN_VIVO.md), [código Flutter](movil/lib/monitor_remoto.dart).

### Interfaz renovada

El tablero PC permite ampliar el fotograma analizado, volver al directo, comparar las dos imágenes y consultar historial paginado. Cada aviso incluye título, hora, detalle y severidad experimental; se muestran avisos nuevos en cola, sin duplicar por fotograma. El móvil recibe las dos vistas separadamente, permite ampliarlas con zoom y presenta la bandeja de notificaciones mientras está abierto. La actualización conserva los pesos y umbrales. El rendimiento físico, la interacción HighGUI y el APK requieren pruebas en los dispositivos.

## 11. Pruebas, alcance y criterios de aceptación

Las pruebas de software se conservan con sus resultados. Solo se totalizan grupos seleccionados sin sumarles la prueba 7/7 real ni los resultados históricos de clasificadores.

| Grupo seleccionado | Pruebas aprobadas |
|---|---:|
| Fase 6, backend | 58/58 |
| Fase 7, correlación | 12/12 |
| Gabriel, pruebas propias Fases 4–5 | 25/25 |
| Fase 8, integración inicial | 33/33 |
| Rendimiento | 12/12 |
| Riesgo armado y audio | 21/21 |
| Contexto, episodios y visor móvil | 15/15 |
| Interfaz moderna y avisos | 7/7 |
| Facial y perfil rápido | 12/12 |
| Total seleccionado acumulado | 195/195 |

La suite actual de Fase 8 se volvió a ejecutar y pasó 100/100. Las 95 pruebas de los grupos Fases 4–7 son resultados históricos, no repetidos en esta actualización. Se incluyen reglas, colas, fotogramas únicos, límites de persistencia, cierres y pérdida de fuente, validación de manifiestos de entrenamiento y servidor HTTPS real en loopback. La prueba de FFmpeg reconstruyó 128000 bytes PCM de cuatro segundos mediante transporte HTTP local. No se ejecutó una nueva inferencia de ML ni se midieron FPS físicos en el entorno actual sin OpenCV/PyTorch/MediaPipe/cámara.

Para validar en campo deben ensayarse fuentes autorizadas, cambios de iluminación, tránsito normal, escenas seguras y controladas, interrupciones y oclusiones. Medir por categoría recall, precisión, alarmas falsas por hora, latencia extremo a extremo, cobertura, FPS efectivo, carga CPU/GPU y reconexión. Presentar las métricas con tamaño de muestra y partición. No actuar peleas, caídas peligrosas, disparos o delitos reales para probar el sistema.

## 12. Reproducción y operación responsable

La guía de cámaras reales contiene comandos completos para instalar en D:, extraer los cuatro pesos privados y ejecutar el monitor en Windows. No se necesita volver a entrenar los candidatos congelados. Usar main, instalar el entorno y probar primero solo la cámara; luego habilitar los modelos.

Para configurar el acceso, usar la zona normalizada de la puerta en el cuadro real y fijar la cámara. La opción de visor móvil se habilita con la IPv4 privada de la PC; el puerto elegido debe estar libre y restringido a la red privada. El APK se obtiene con Flutter y requiere pruebas en un dispositivo autorizado. Se recomienda mantener el modo ligero en hardware limitado y no elevar simultáneamente todos los límites.

Guías: [README principal](README.md), [cámaras reales](fase8/GUIA_CAMARAS_REALES.md), [entrenamiento V3](fase7/CONTEXTO_V3.md), [visor móvil](movil/MONITOR_EN_VIVO.md). No se conservan contraseñas en Git, no publicar URLs privadas, no abrir puertos de router ni desactivar firewall. Usar consentimiento y permisos aplicables, minimización de evidencias, control de acceso y retención limitada.

## 13. Conclusiones

Se logró integrar los aportes de las ocho fases en una arquitectura ejecutable preparada para pruebas con cámaras autorizadas. Se dispone de captura histórica verificada, backend funcional real, corpus de entrenamiento documentados, candidatos congelados, visor con separación de video e inferencia y un mecanismo de revisión trazable.

La extensión contextual mejora la organización de señales y episodios; no demuestra un aumento cuantitativo de precisión de los modelos. Reconocer con fiabilidad un acceso forzado, una intervención física o un asalto requiere anotaciones específicas, un entrenamiento nuevo y evaluación externa. La solución móvil está implementada como código y servidor comprobado localmente, con compilación y prueba física pendientes.

El valor de la propuesta radica en reunir visión, señales acústicas, contexto temporal y gestión de evidencias en un mismo sistema modular; el objetivo siguiente es una evaluación reproducible de extremo a extremo, no afirmar detección absoluta.

## 14. Equipo y documentación de origen

| Integrante | Responsabilidad |
|---|---|
| Aponte Porras, Jordan Jose | Exposición y sustentación |
| Castro Palacios, Daniel Jair | Cámaras de seguridad y pruebas de fuentes |
| Cordova Rios, Gabriel de Jesus | Fases 4 y 5 |
| Flores Riofrio, Arturo Joseloy | Fases 2 y 3 y avances de seguimiento |
| Saldaña Peralta, Cristopher Joel | Fases 1, 6, 7 y 8; consolidación |

Los documentos originales se preservan; este informe único consolida sus resultados y actualiza el estado de la solución. Las cifras se atribuyen a la entrega y fecha correspondientes.

- [Fase 1: captura y evidencias](fase1/INFORME_TECNICO_FASE1.md).
- [Fase 2: detección y seguimiento](entregas/arturo/fase2/INFORME_FASE_2.md).
- [Fase 3: revisión de riesgos](entregas/arturo/fase2/INFORME_FASE_3.md).
- [Fases 4 y 5: informe técnico](entregas/gabriel/INFORME_TECNICO.md).
- [Fase 6: backend y verificación real](fase6/INFORME_TECNICO_FASE6.md).
- [Fase 7: entrenamiento y resultados](fase7/INFORME_TECNICO_FASE7.md).
- [Fase 8: integración general](fase8/INFORME_FASE8_INTEGRACION_GENERAL.md).
- [Registro de pruebas de contexto y móvil](fase8/pruebas_contexto_movil.txt).
- [Google AI Edge: Audio Classifier YAMNet](https://developers.google.com/edge/mediapipe/solutions/audio/audio_classifier).
- [UCF CRCV: Real-world anomaly detection](https://www.crcv.ucf.edu/projects/real-world/).



## 15. Ampliación: detección rápida y verificación facial voluntaria


**Actualización:** 5 de diciembre de 2026. **Estado:** implementación y pruebas de lógica; validación física y calibración biométrica pendientes.

### Propósito y alcance

El monitor general sigue detectando personas y vehículos con YOLO26 y asigna IDs temporales sin vínculo con identidad. Se agrega un perfil de baja latencia y una sesión opcional de detección de rostros anónima. La verificación facial (reconocimiento uno a uno) se ejecuta aparte: una persona adulta voluntaria elige su propio alias y presenta una foto o utiliza una webcam local, sin comparación con otras identidades. No se perfila a transeúntes, no se busca a personas por rostro, no se atribuye culpabilidad, ni se automatizan decisiones de acceso o actuación policial.

### Perfil rápido y medición

| Perfil y dispositivo | Tamaño YOLO | Límite objetos (FPS) | Objetivo visor (FPS) | Intervalo temporal (s) |
|---|---:|---:|---:|---:|
| Ligero CPU | 320 | 1,5 | 14 | 8 |
| Rápido CPU | 320 | 4 | 20 | 8 |
| Equilibrado | 416 | 3 | 20 | 6 |
| Rápido CUDA | 416 | 8 | 26 | 6 |
| Potente | 640 | 5 | 24 | 6 |

Son **objetivos y límites**, no FPS medidos. El video en directo usa el último cuadro disponible; los trabajadores de YOLO, candidatos temporales y armas reciben colas de un elemento. El modo rápido descarta objetos si al iniciar o finalizar el cálculo su cuadro tiene más de 1,5 s desde recepción; los otros perfiles usan 3 s. Se conserva el tamaño, la frecuencia temporal y el umbral del candidato; la respuesta temporal exige una ventana de varios segundos. No es correcto convertir el FPS del visor en FPS de IA ni deducir la latencia total de cámara a alerta a partir del tiempo de inferencia.

El encabezado de PC y el visor móvil muestran FPS de video e IA, tiempo de inferencia YOLO (ms) y recepción a resultado (s). Si el análisis vence, desaparece la medición asociada. La última medida es local desde recepción, no desde exposición del sensor.

### Arranque en Windows

Desde la raíz de la copia de `main` en D:, con `$py` apuntando al entorno de visión preparado:

~~~powershell
git pull --ff-only
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil rapido --duracion 180
~~~

Para cámara IP, conservar el mecanismo `--source-env SCV_CAMARA_URL` de la guía general. Tras verificar fluidez, ejecutar con etapas `caidas agresion armas` y revisar por separado señales de audio. Si la Dell no alcanza, elegir `--perfil ligero`. El modo rápido sacrifica cobertura cuando el equipo no termina la inferencia a tiempo; no promete mayor exactitud ni una alerta inmediata. En escenas distantes comparar tamaño 320, 416 y 640 sin alterar umbrales a ciegas.

### Subsistema facial

Se utilizan pesos preentrenados YuNet (localización) y SFace (vector de 128 dimensiones) del repositorio OpenCV Zoo, ejecutados por OpenCV DNN. Referencia técnica: [tutorial oficial de detección y reconocimiento facial](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html), [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) y [SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface). Las versiones se congelan por SHA-256 en `facial.py`; es necesario descargar y verificar los ONNX antes de ejecutar. No se han reentrenado ni evaluado sobre poblaciones o cámaras del proyecto. Las licencias y requisitos de las fuentes deben respetarse.

1. Para contar rostros, se recorta la región de interés (ROI) de una cámara privada autorizada, se reduce el lado mayor a 640 y se evalúa YuNet con confianza mínima 0,85. Solo se devuelve la cantidad (o falta de cobertura). No se calculan embeddings durante ese conteo.
2. Para verificar, se exige exactamente un rostro, caja completa de al menos 80 píxeles por lado en la imagen de trabajo y nitidez mínima (varianza Laplaciana 35). Se alinean puntos faciales, extrae y normaliza el vector. Los criterios de calidad son provisionales.
3. Se registran de 3 a 8 fotos distintas de una persona que consiente. Se exige similitud coseno entre referencias de al menos 0,50. Se rechazan duplicados exactos, referencias incompatibles o alias ya existentes.
4. El usuario elige un alias antes de presentar la muestra. Se calcula la mediana de similitud coseno respecto a las referencias de ese alias. El umbral provisional es 0,50. No se computa similitud contra otros perfiles. El resultado es solo "coincidencia candidata" o "sin coincidencia suficiente"; no verifica identidad legal o presencia real, y no cuenta con detección anti-suplantación.
5. Los perfiles permanecen cifrados mediante AES-256-GCM con clave derivada por scrypt (N=32768, r=8, p=1), sal de 16 bytes y nonce de 12 bytes nuevos en cada guardado. Se usa reemplazo atómico y autenticación del cifrado. La frase secreta se solicita sin eco; el mínimo es 12 caracteres. Debe usarse una frase única y fuerte. La bóveda no se incluye en Git, Supabase, alertas, registros, ni móvil. Las imágenes originales de enrolamiento permanecen donde el participante las proporcionó: gestionar su eliminación y acceso por separado. Revocar borra la referencia activa, no garantiza destrucción forense de copias o respaldos.
6. El modo de conteo se ejecuta en trabajador independiente, máximo una solicitud por segundo, y descarta resultados de fuente distinta o con antigüedad mayor de 2,5 s. Está desactivado de fábrica; se bloquean clips de archivo, registro API, evidencias, resultados a disco y visor móvil cuando se habilita. Confirmar consentimiento de todas las personas y no usar cámaras públicas.

### Instalación del subsistema

~~~powershell
& $py -m pip install -r .\fase8\requirements-facial.txt
& $py -m fase8.facial descargar
~~~

### Conteo facial anónimo en vivo

Solo en una zona privada de prueba con adultos que hayan consentido; no ejecutar en la cámara de calle o una cámara compartida con personas no informadas. No se muestran nombres ni se guardan recortes.

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil rapido --facial --zona-facial "0.20,0.10,0.80,0.90" --consentimiento-facial --duracion 180
~~~

### Registro y verificación voluntarios

Preparar tres fotografías diferentes tomadas por el propio colaborador, con autorización, buena iluminación, sin terceros; mantenerlas fuera del repositorio. Cambiar la ruta de ejemplo por la ubicación real y usar un alias seudónimo.

~~~powershell
& $py -m fase8.facial registrar voluntario_1 D:\SCV-privado\foto1.jpg D:\SCV-privado\foto2.jpg D:\SCV-privado\foto3.jpg
& $py -m fase8.facial verificar-camara voluntario_1 --source 0
& $py -m fase8.facial verificar voluntario_1 D:\SCV-privado\prueba.jpg
& $py -m fase8.facial listar
& $py -m fase8.facial revocar voluntario_1
~~~

La webcam de verificación se abre durante un máximo de 30 s; la persona decide el momento con Espacio, o cancela con Q/Esc. No se almacena el cuadro capturado. La verificación no es simultánea con otra sesión que ya utiliza el mismo dispositivo. No compartir bóveda ni frase, y limitar el acceso al equipo mediante la cuenta del operador.

### Protocolo de validación

Los 12 tests nuevos cubren normalización, mediana, referencias inconsistentes, alias, integridad de pesos, cifrado, error de clave, revocación, autorización explícita, caducidad, recorte y perfiles. La suite de Fase 8 consta de 100 pruebas aprobadas. Las 95 pruebas restantes pertenecen a suites previamente ejecutadas y no se han vuelto a ejecutar en esta ampliación. [Registro de pruebas](fase8/pruebas_facial_rapido.txt).

No hay OpenCV, PyTorch, Flutter, GPU ni cámara física disponibles en el entorno de integración, por lo que no se han ejecutado los ONNX ni compilado el APK. Los hashes se validan al descargar; no se considera verificado el funcionamiento del modelo hasta que se descarguen los pesos y se realice el ensayo.

Para validar el rendimiento, ejecutar 3 sesiones de 120 s por perfil y resolución, con el mismo flujo y objetos conocidos, primero solo YOLO y después todos los candidatos. Registrar por separado FPS reales, edad del cuadro, inferencia, recepción a resultado, consumo CPU/GPU/RAM, pérdidas de señal, objetos omitidos y recuperación. Calcular mediana y percentil 95 de los tiempos; repetir a distinta iluminación. El límite de 1,5 s permite descartar cuadros atrasados, no asegura que habrá análisis disponible. No aumentar el ritmo si hay pérdida sostenida de cobertura.

Para verificar de forma controlada, usar únicamente adultos que consienten y aceptan retirar sus datos; separar referencias y muestras de prueba por sesión. Para cada perfil elegido, incluir ensayos genuinos y no coincidentes de voluntarios informados, con registro mínimo anónimo de acierto/error. Medir tasas de coincidencia falsa y rechazo falso, intervalos de confianza, resultados por iluminación, distancia y oclusiones, y ataques de presentación con consentimiento. No presentar el resultado como mecanismo de seguridad ni exigirlo para acceder. El umbral debe elegirse considerando ambos errores sobre un conjunto de calibración separado; no se reportan tasas inventadas. Retirar referencias al terminar.


## 16. Anexos técnicos íntegros por fase

Los capítulos A–L reproducen el contenido técnico de las entregas originales, incluida la metodología, las incidencias, resultados y comandos. Son registros históricos correspondientes a la fecha de cada ensayo, no instrucciones de arranque vigentes ni afirmaciones de compatibilidad actual. Las capturas de terminal, archivos y pantallas se conservan como vínculos a la evidencia original; no se pegan como código o texto. Los gráficos analíticos SVG se conservan en el documento de GitHub. Ante diferencias, rige la versión, tabla de estado e instrucciones de la primera parte. Las cifras históricas no se vuelven a sumar como pruebas nuevas.

### Índice de anexos
- Anexo A. Fase 1 — adquisición, transmisión y almacenamiento ([fuente original](fase1/INFORME_TECNICO_FASE1.md)).
- Anexo B. Fase 2 — detección y seguimiento ([fuente original](entregas/arturo/fase2/INFORME_FASE_2.md)).
- Anexo C. Fase 2 — conjunto de evaluación y comparación ([fuente original](entregas/arturo/fase2/DATASET_Y_COMPARACION.md)).
- Anexo D. Fase 2 — precisión de celulares y audífonos ([fuente original](entregas/arturo/fase2/MEJORA_PRECISION_2026-10-28.md)).
- Anexo E. Fase 2 — validación local ([fuente original](entregas/arturo/fase2/VALIDACION_FASE_2.md)).
- Anexo F. Fase 2 — preparación de conexión remota ([fuente original](entregas/arturo/fase2/CONEXION_REMOTA_FASE_2.md)).
- Anexo G. Fase 3 — revisión de riesgos y resultados ([fuente original](entregas/arturo/fase2/INFORME_FASE_3.md)).
- Anexo H. Fases 4 y 5 — informe técnico ([fuente original](entregas/gabriel/INFORME_TECNICO.md)).
- Anexo I. Fases 4 y 5 — aciertos y errores ([fuente original](entregas/gabriel/ACIERTOS_Y_ERRORES.md)).
- Anexo J. Fase 6 — backend y verificación ([fuente original](fase6/INFORME_TECNICO_FASE6.md)).
- Anexo K. Fase 7 — entrenamiento, metodología y métricas ([fuente original](fase7/INFORME_TECNICO_FASE7.md)).
- Anexo L. Fase 8 — evolución de integración ([fuente original](fase8/INFORME_FASE8_INTEGRACION_GENERAL.md)).


## Anexo A. Fase 1 — adquisición, transmisión y almacenamiento

**Fuente:** [informe o evidencia original](fase1/INFORME_TECNICO_FASE1.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Informe técnico — Fase 1: adquisición, transmisión y almacenamiento de video

**Proyecto:** Seguridad con Visión (SCV)  
**Código documental:** SCV-INF-F01 · **Versión:** 1.3 (edición técnica para GitHub)  
**Informe original:** 19 de octubre de 2026, versión 1.1, con 119 figuras.  
**Responsable de la implementación y del informe original:** [@joel21212123](https://github.com/joel21212123), integrante del equipo.  
**Actualización documental:** 2 de diciembre de 2026 (Perú).  
**Estado:** implementación concluida para el alcance funcional de Fase 1; pruebas de rendimiento y una evidencia local de MP4 pendientes.

[README principal](README.md) · [Índice de evidencias](fase1/evidencias/INDICE.md) · [Manifiesto de integridad](fase1/MANIFIESTO_SHA256.json)

#### 1. Resumen ejecutivo

La primera fase estableció la infraestructura de captura sobre la que se desarrollan las funciones de visión artificial de Seguridad con Visión. Se integraron cuatro fuentes: webcam local, teléfono Android, webcam USB en otra vivienda y cámara de vigilancia EZVIZ H8c Pro 2K en otra vivienda. Se utilizó Python/OpenCV como receptor común, Flutter para el teléfono y ZeroTier para comunicar equipos remotos autorizados.

El informe original registra ocho casos funcionales validados, un caso de medición de rendimiento pendiente y un caso de grabación local sin evidencia adjunta. La cámara EZVIZ se pudo recibir mediante **EZVIZ Studio → OBS Virtual Camera → emisor Python HTTP/MJPEG → ZeroTier → receptor OpenCV**; no se demostró acceso RTSP directo para ese equipo. Se obtuvieron fotografías y videos en las pruebas de Android y fuentes remotas, y fotografías de la webcam local.

Esta edición conserva lo comprobado en octubre, contrasta los comandos con la base disponible en `main` y selecciona evidencias originales aptas para compartir con el equipo. No es una nueva ejecución de los ensayos ni una certificación de producción.

#### 2. Objetivos y alcance

**Objetivo general:** construir un subsistema de adquisición, recepción, visualización y almacenamiento de video de fuentes heterogéneas que pueda alimentar después modelos de IA.

Objetivos específicos:

- Acceder a cámaras locales y producir fotografías JPEG.
- Transmitir fotogramas de Android al receptor Python, mostrar la señal y finalizar grabaciones MP4.
- Recibir video de una webcam USB en otra vivienda usando una red privada autorizada.
- Incorporar una cámara de seguridad EZVIZ mediante una ruta de captura alternativa cuando RTSP directo no entrega video.
- Verificar la creación de evidencias y registrar los errores, las soluciones y los límites.

La fase no incluye inferencia YOLO26, seguimiento individual, clasificación de comportamientos de riesgo, autenticación de usuarios de la aplicación final, auditoría ni avisos push. Esas funcionalidades corresponden a otras fases.

#### 3. Arquitectura implementada

```mermaid
flowchart TD
    W["Webcam integrada"] --> U["OpenCV en equipo receptor"]
    A["Android / Flutter"] -->|"HTTP privado :8765"| P["Servidor Python de celular"]
    USB["Webcam USB remota"] --> E["Emisor Python MJPEG"]
    Z["EZVIZ H8c Pro 2K"] --> EZ["EZVIZ Studio"]
    EZ --> O["OBS Virtual Camera"]
    O --> E2["Emisor Python MJPEG"]
    E -->|"ZeroTier :8770"| U
    E2 -->|"ZeroTier :8771"| U
    P --> D["JPEG / MP4 locales"]
    U --> D
    D -.-> N["Fases posteriores: análisis y evidencias"]
```

Los puertos 8770 y 8771 corresponden a emisores históricos del entorno de pruebas; no son servicios desplegados automáticamente por el receptor actual. La red privada debe estar autorizada y disponible en ambos equipos. La línea discontinua representa la evolución prevista del proyecto, no una integración operativa atribuible a Fase 1.

##### 3.1 Componentes y entorno

| Componente | Tecnología o recurso | Función |
|---|---|---|
| Equipo de desarrollo | Windows, VS Code, Python 3.11.9 (histórico), entorno `.venv` | Entorno local y depuración. |
| Captura y procesamiento | OpenCV, NumPy | Apertura de fuentes, fotogramas, visualización, fotografías y video. |
| Aplicación | Flutter, Dart, paquetes `camera` y `http`; dispositivo Android 16 (histórico) | Permiso de cámara, vista previa, envío y control de transmisión. |
| Servidor móvil | Python HTTP, puerto 8765, clave temporal | Recepción y conversión de fotogramas, captura y grabación. |
| Red remota | ZeroTier | Conectividad privada entre viviendas. |
| Puente EZVIZ | EZVIZ Studio + OBS Studio (cámara virtual) | Captura indirecta de la vista autorizada de la cámara. |
| Persistencia | JPEG, MP4 | Evidencias locales para posterior análisis; aún sin base de datos central. |

##### 3.2 Correspondencia con el código del repositorio

La referencia de código comprobada es [la base de main del 2 de diciembre de 2026](https://github.com/joel21212123/SeguridadConVision/tree/1b9a4ccf777ccd8314ade5b359b2d05e0d18a64a). Los scripts del emisor remoto experimental no se presentan como parte del receptor ni como código confirmado disponible en esta rama.

| Archivo | Responsabilidad |
|---|---|
| [backend/etapa_01_camara.py](backend/etapa_01_camara.py) y [backend/camara.py](backend/camara.py) | Cámara local y captura JPEG; controles de teclado y ratón. |
| [backend/etapa_01_fuentes_externas.py](backend/etapa_01_fuentes_externas.py) | USB por índice, URL de video compatible o archivo; fotograma, foto, grabación y reintento de conexión. |
| [backend/servidor_celular.py](backend/servidor_celular.py) | Servidor local, recepción y gestión de grabación móvil (puerto 8765). |
| [movil/lib/main.dart](movil/lib/main.dart) | App de cámara Android; envía desde la cámara seleccionada y detiene la sesión. |
| [movil/pubspec.yaml](movil/pubspec.yaml) y [movil/test/widget_test.dart](movil/test/widget_test.dart) | Dependencias Flutter y prueba básica de creación de la app. |

El servidor móvil crea una clave al arrancar y exige el encabezado `X-Camera-Key` en solicitudes POST; `GET /health` comprueba disponibilidad. Las rutas `/start`, `/frame`, `/stop`, `/snapshot` y `/captura` permiten iniciar, recibir, finalizar y obtener imágenes. Se convierten formatos de cámara YUV a BGR para OpenCV. La app no transmite audio; limita los intentos de envío de fotogramas a intervalos de 200 ms. El servidor configura 5 FPS y límite de 120 s de grabación. Son parámetros de diseño, **no mediciones de FPS efectivo o latencia**. El receptor externo utiliza 640 × 480 como dimensiones solicitadas, 10 FPS de escritura y 120 s por defecto; admite modificar esos parámetros. No se garantiza la resolución nativa de la EZVIZ.

#### 4. Implementación y evidencias

> **Criterio de presentación.** Los comandos se muestran en bloques PowerShell; las salidas históricas se transcriben en bloques de terminal, y la estructura de archivos en formato de árbol. Las transcripciones abrevían rutas absolutas y omiten líneas repetidas o datos privados cuando corresponde. No son ejecuciones nuevas. Solo se muestran imágenes cuando aportan evidencia visual que no puede sustituirse por texto. Las capturas originales seleccionadas se conservan mediante enlaces.

##### 4.1 Webcam local

Se preparó Python y se instalaron las dependencias de captura. Durante la primera prueba, el visor de OpenCV mostraba una imagen verde pese a haber abierto la cámara. Se revisaron la inicialización, el dispositivo y el backend de captura. Tras corregir el problema de visualización y el guardado de fotografías, se verificaron los controles del visor.

**Incidencia — imagen verde (figura 008)**

[Evidencia: Ventana de cámara con imagen verde de 640 por 480](fase1/evidencias/008-webcam-imagen-verde.jpg)

La figura demuestra el fallo visual de la adquisición inicial, no un resultado satisfactorio.

**Corrección — visualización operativa (figura 021)**

[Evidencia: Visor de webcam con imagen, resolución 640 por 480 y botones Guardar y Salir; rostro oculto](fase1/evidencias/021-webcam-operativa-rostro-oculto.jpg)

El visor muestra una imagen de la webcam y los controles Guardar y Salir. La captura se recortó a la ventana de la aplicación y se cubrió el rostro por privacidad; el resto de la prueba no se alteró.

**Ejecución de referencia**

~~~powershell
.\.venv\Scripts\python.exe .\backend\etapa_01_camara.py --source 0
~~~

**Salida histórica — captura de fotografías y liberación de la cámara (figura 022)**

~~~text
=== SEGURIDAD CON VISION ===

S = Guardar fotografia
Q = Cerrar camara

Tambien puedes usar los botones de la ventana.

[OK] Fotografia guardada: backend/datos/capturas/foto_20261018_175716_539316.jpg
[OK] Fotografia guardada: backend/datos/capturas/foto_20261018_175717_163965.jpg
[OK] Fotografia guardada: backend/datos/capturas/foto_20261018_175728_058336.jpg
[OK] Fotografia guardada: backend/datos/capturas/foto_20261018_175728_458784.jpg
[OK] Cerrando camara...
[OK] Camara liberada correctamente.
~~~

**Resultado:** visualización y cuatro fotografías JPEG registradas, con cierre correcto del dispositivo (P01). Se abreviaron las rutas de almacenamiento. La grabación MP4 desde esta webcam no quedó demostrada en el informe original (P10).

Evidencias de respaldo: [figura 008](fase1/evidencias/008-webcam-imagen-verde.jpg) · [figura 021](fase1/evidencias/021-webcam-operativa-rostro-oculto.jpg) · [figura 022](fase1/evidencias/022-webcam-jpeg.jpg).

##### 4.2 Teléfono Android y receptor Python

Se creó la aplicación Flutter, se declararon permisos de cámara y red y se verificó el servidor desde Windows y el teléfono. El desarrollo avanzó del envío de imágenes al envío de fotogramas y grabación MP4, con cierre del archivo al detener la transmisión.

Se corrigió una incidencia de compilación Gradle/Kotlin y la referencia de una prueba obsoleta del proyecto Flutter.

###### 4.2.1 Verificación del código Flutter

**Comandos**

~~~powershell
cd .\movil

dart format lib/main.dart test/widget_test.dart
flutter analyze
flutter test
~~~

**Salida histórica — formato y análisis estático (figura 064)**

~~~text
Formatted 2 files (1 changed) in 0.03 seconds.
Analyzing movil...
No issues found! (ran in 12.5s)
~~~

**Salida histórica — pruebas automatizadas (figura 065)**

~~~text
00:15 +1: All tests passed!
~~~

**Resultado:** análisis estático sin incidencias y una prueba aprobada. La prueba básica no reemplaza el ensayo en un dispositivo físico.

###### 4.2.2 Recepción de video y grabación MP4

**Evidencia visual — receptor Android (figura 070)**

[Evidencia: Visor de video Android con controles de foto, salida e indicador REC de 35 fotogramas; rostro oculto](fase1/evidencias/070-android-video-rostro-oculto.jpg)

La ventana del receptor muestra fotogramas del teléfono y el indicador original de grabación REC - 35 frames. Se recortó la imagen a la ventana de video y se cubrió el rostro; el contador es histórico, no una medición de FPS.

**Salida histórica — ciclo de grabación (figura 073)**

~~~text
El video se guardara al detener desde Android.

"GET /health HTTP/1.1" 200 -
[VIDEO] Grabacion iniciada desde Android
"POST /start HTTP/1.1" 200 -
[VIDEO] Grabando: backend/datos/videos_celular/video_20261018_200622_350456.mp4
[VIDEO] MP4 GUARDADO: backend/datos/videos_celular/video_20261018_200622_350456.mp4
"POST /stop HTTP/1.1" 200 -
~~~

**Archivos registrados como guardados**

~~~text
backend/datos/videos_celular/
├── video_20261018_200622_350456.mp4
├── video_20261018_200641_384221.mp4
├── video_20261018_200650_549361.mp4
└── video_20261018_200728_557633.mp4
~~~

El árbol se elaboró a partir de las cuatro rutas MP4 registradas por el servidor, no de una ejecución del comando de listado. Se omitieron las IP, las fechas HTTP y los ciclos repetidos.

**Resultado:** recepción de fotografías y video, cuatro ciclos de grabación registrados y respuestas HTTP 200 (P02–P03). Los archivos MP4 no están incrustados en esta documentación.

Evidencias de respaldo: [figura 064](fase1/evidencias/064-flutter-analyze.jpg) · [figura 065](fase1/evidencias/065-flutter-test.jpg) · [figura 070](fase1/evidencias/070-android-video-rostro-oculto.jpg) · [figura 073](fase1/evidencias/073-android-mp4-ip-oculta.jpg).

##### 4.3 Webcam USB remota

En la PC colaboradora se ejecutó un emisor Python HTTP/MJPEG conectado a una webcam USB. Se utilizó ZeroTier y el puerto TCP 8770 para recibir su señal desde otra vivienda. Se diagnosticó un conflicto de reglas de Firewall de Windows que impedía el acceso remoto. Se consiguió conectividad y se probó captura y almacenamiento. La configuración permanente de firewall debe mantener solo la excepción mínima necesaria y no desactivar la protección general.

**Salida histórica — recepción de fuente externa (figura 089)**

~~~text
[FUENTE] red | Nombre: webcam_amigo
[INFO] Las credenciales y URL no se muestran.
[FOTO] backend/datos/fuentes_externas/capturas/foto_20261018_221806_628692.jpg
[VIDEO] Grabando: backend/datos/fuentes_externas/videos/video_20261018_221810_604354.mp4
~~~

**Resultado:** el receptor registra una fotografía y el inicio de grabación desde una fuente de red. La finalización MP4 se reporta en el informe original (P04–P05); la salida por sí sola no certifica la reproducción del archivo.

Evidencia de respaldo: [figura 089](fase1/evidencias/089-usb-remota-archivos.jpg).

##### 4.4 Cámara EZVIZ H8c Pro 2K remota

No se consiguió un flujo RTSP nativo utilizable durante los intentos: se observaron problemas de autenticación y conectividad al puerto 554. La disponibilidad de otro puerto no demuestra compatibilidad con RTSP u ONVIF. Se adoptó la alternativa verificable: visualizar la cámara en EZVIZ Studio, capturar su ventana con OBS Studio y activar OBS Virtual Camera. Se identificó la cámara virtual como índice 1 en el equipo emisor de la prueba; el índice puede variar.

Un emisor Python llevó ese flujo por la red privada hasta el receptor, utilizando el puerto 8771. Se comprobó conectividad TCP, visualización y producción de JPEG/MP4. Se necesita mantener activos los programas del puente; la sesión de navegador simultánea podía bloquear el emisor de prueba. No es una integración nativa ni autónoma con la cámara.

###### 4.4.1 Conectividad de la red privada

**Comando de verificación** (introducir la dirección privada del emisor autorizado; no publicar la IP)

~~~powershell
$emisor = Read-Host "IP privada del emisor EZVIZ"
Test-NetConnection $emisor -Port 8771
~~~

**Salida histórica — conectividad TCP (figura 114)**

~~~text
ComputerName     : [oculto]
RemoteAddress    : [oculto]
RemotePort       : 8771
InterfaceAlias   : ZeroTier One [oculto]
SourceAddress    : [oculto]
TcpTestSucceeded : True
~~~

El comando histórico utilizó la IP del emisor directamente; el ejemplo anterior evita fijarla en el código. La prueba TCP demuestra conectividad entre los equipos, no sustituye una prueba de recepción de video (P06–P07).

###### 4.4.2 Almacenamiento de evidencias

**Estructura observada en el Explorador de VS Code (figura 117)**

~~~text
SeguridadConVision/
└── backend/
    └── datos/
        ├── capturas/
        ├── capturas_celular/
        ├── evidencias/
        ├── fuentes_externas/
        │   ├── capturas/
        │   │   ├── foto_20261018_221806_628692.jpg
        │   │   └── foto_20261018_235550_534408.jpg
        │   └── videos/
        │       ├── video_20261018_221810_604354...
        │       ├── video_20261018_221942_547782...
        │       └── video_20261018_235553_858936...
        └── videos_celular/
~~~

Se transcribió únicamente la estructura de datos visible de la captura. Los nombres de algunos videos aparecen truncados en el Explorador; los puntos suspensivos representan la truncación original, no nombres completos inferidos.

**Resultado:** se registraron archivos de captura y grabación (P08). La visualización remota está respaldada por las figuras 118–119 del informe original privado; no se publican escenas de viviendas, teléfonos u otras personas.

Evidencias de respaldo: [figura 114](fase1/evidencias/114-ezviz-tcp-red-oculta.jpg) · [figura 117](fase1/evidencias/117-ezviz-archivos.jpg).

#### 5. Matriz de pruebas históricas

| ID | Caso | Resultado observado en el informe original | Estado | Trazabilidad (figura original) |
|---|---|---|---|---|
| P01 | Webcam local | Visualización OpenCV y JPEG guardado. | Validado | 013, 020–023 |
| P02 | Android → Python (foto) | HTTP y fotografía almacenada. | Validado | 042–048 |
| P03 | Android → Python (video) | Fotogramas visibles y MP4 al detener la sesión. | Validado | 056–074 |
| P04 | USB remota → ZeroTier | Conexión y video desde otra vivienda. | Validado | 075–087 |
| P05 | USB remota → almacenamiento | Foto y video MP4 generados. | Validado | 088–091 |
| P06 | EZVIZ → OBS Virtual Camera | La vista virtual se reconoció en el índice 1. | Validado | 099–109 |
| P07 | EZVIZ → ZeroTier → receptor | TCP 8771 positivo y video en OpenCV. | Validado | 112–119 |
| P08 | EZVIZ → almacenamiento | Fotos y videos MP4 generados. | Validado | 117–119 |
| P09 | Rendimiento/estabilidad | Sin registro consolidado de FPS, pérdidas ni latencia. | Pendiente | Sin medición sistemática |
| P10 | Webcam local → MP4 | Falta evidencia de grabación local. | Evidencia pendiente | No adjunta |

**Balance:** 8 casos validados según pruebas reportadas, 1 pendiente y 1 pendiente de evidencia. Este conteo describe la cobertura de la matriz, no la precisión de un modelo de IA ni un porcentaje de fiabilidad operativa. Los resultados de la edición original no fueron repetidos durante esta actualización documental. Las 119 figuras se agrupan en el [índice de evidencias](fase1/evidencias/INDICE.md).

#### 6. Reproducción con el código disponible

Seguir la [instalación de main](README.md#instalación-y-ejecución-en-windows), usando Windows, Python 3.11 y `D:\Proyectos\SeguridadConVision-Base` (o la carpeta existente). Los comandos siguientes se verificaron contra la interfaz de los scripts; no son una nueva prueba sobre hardware real.

##### 6.1 Cámara local y fuentes externas

```powershell
cd D:\Proyectos\SeguridadConVision-Base
.\.venv\Scripts\python.exe .\backend\etapa_01_camara.py --source 0

# Cámara secundaria; o usar la ruta de un MP4 existente
.\.venv\Scripts\python.exe .\backend\etapa_01_fuentes_externas.py --source 1 --nombre USB
.\.venv\Scripts\python.exe .\backend\etapa_01_fuentes_externas.py --source "D:\Videos\prueba.mp4"
```

Webcam local: S guarda fotografía y Q/Esc cierra. Fuente externa: S guarda una foto, R inicia/detiene la grabación y Q cierra. Utilizar `--help` para ajustes adicionales.

Para una fuente remota, el propietario de la cámara prepara su emisor autorizado y comprueba la conexión privada. Introducir la URL **sin compartirla en Git** y retirarla del entorno al terminar:

```powershell
try {
    $env:SCV_CAMARA_URL = Read-Host "URL privada autorizada del flujo"
    .\.venv\Scripts\python.exe .\backend\etapa_01_fuentes_externas.py --source-env SCV_CAMARA_URL --nombre CamaraRemota
} finally {
    Remove-Item Env:SCV_CAMARA_URL -ErrorAction SilentlyContinue
}
```

Este comando solo recibe una fuente que ya esté activa y sea compatible; no crea un emisor. Los procedimientos remotos de octubre dependen de los equipos colaboradores. En una prueba nueva registrar protocolo, resolución real, versión de herramientas y código de emisor autorizado.

##### 6.2 Android

```powershell
# Terminal 1: desde la raíz de main
.\.venv\Scripts\python.exe .\backend\servidor_celular.py
```

```powershell
# Terminal 2: aplicación Android
cd D:\Proyectos\SeguridadConVision-Base\movil
flutter doctor
flutter pub get
flutter devices
flutter analyze
flutter test
flutter run
```

Usar Flutter compatible con el SDK declarado en `movil/pubspec.yaml`. Autorizar el dispositivo, configurar la dirección privada y la clave temporal que muestra el servidor, iniciar la transmisión y detenerla para finalizar el MP4. HTTP solo dentro de una red privada confiable. El test de Flutter comprueba creación de la app; la compilación, permisos, conexión y almacenamiento deben ensayarse en el dispositivo real.

##### 6.3 Archivos de salida

| Prueba | Carpeta relativa |
|---|---|
| Webcam local | `backend/datos/capturas/` |
| Teléfono, imágenes | `backend/datos/capturas_celular/` |
| Teléfono, videos | `backend/datos/videos_celular/` |
| Fuentes externas, imágenes | `backend/datos/fuentes_externas/capturas/` |
| Fuentes externas, videos | `backend/datos/fuentes_externas/videos/` |

Los archivos de prueba quedan en el disco donde se clonó el proyecto (D: en el entorno original). Verificar que cada JPEG se abre y que cada MP4 se reproduce después de detener la sesión; guardar datos sensibles fuera del repositorio.

#### 7. Incidencias, soluciones y riesgos residuales

| Incidencia | Solución histórica | Riesgo residual / verificación |
|---|---|---|
| Webcam con pantalla verde | Ajustes en selección/inicialización del dispositivo y backend OpenCV. | Probar diferentes cámaras y controladores. |
| Fallo al guardar fotografía | Revisión de ruta, creación de carpeta y resultado de escritura. | Verificar permisos y espacio en disco. |
| Gradle/Kotlin y test Flutter obsoleto | Ajuste de configuración; corrección de la prueba. | Revalidar en Android y versión de herramientas actual. |
| MP4 móvil no finalizado | Finalización de sesión y liberación de escritor. | Comprobar reproducibilidad ante pérdida de red y cierre abrupto. |
| Firewall bloquea emisor USB | Diagnóstico TCP y corrección del conflicto durante el ensayo. | Reglas restringidas; comprobar estado final del firewall. |
| EZVIZ RTSP no entrega video | Puente EZVIZ Studio/OBS; no se fuerza el acceso RTSP. | Dependencia de aplicaciones y sesión activa, calidad y latencia variables. |
| Receptor sin argumentos de fuente | Uso de `--source` o `--source-env`. | Evitar registrar URL, clave o datos sensibles. |

#### 8. Seguridad, privacidad y limitaciones

- Capturar únicamente cámaras y espacios autorizados; informar a las personas, minimizar grabaciones y limitar acceso y retención.
- Usar redes privadas, no abrir puertos directamente a Internet ni desactivar firewall de forma general. HTTP/MJPEG y el receptor móvil no incorporan TLS propio.
- Mantener secretos, direcciones privadas, credenciales de cámara y claves de sesión fuera de Git. Rotar claves expuestas en capturas antiguas.
- Configurar OBS para la ventana autorizada, evitando ventanas privadas y contenido de terceros.
- No confundir la clave temporal de cámara (Fase 1) con Supabase Auth y los roles de Fase 6. Las sesiones de cámara y los eventos de la API todavía no se encuentran integrados operativamente.
- No se dispone de mediciones sistemáticas de latencia, pérdida de fotogramas, FPS efectivo, ancho de banda, uso de CPU o estabilidad prolongada. Los FPS configurados no equivalen a FPS medidos.

#### 9. Continuidad y mejoras previstas

| Entrega | Relación con Fase 1 |
|---|---|
| [Arturo — Fases 2 y 3](https://github.com/joel21212123/SeguridadConVision/blob/codex/arturo-fase2/entregas/arturo/README.md) | Continuación del trabajo de detección, seguimiento y análisis de riesgos; conservar las pruebas y modelos históricos como tales. El modelo principal del proyecto es **YOLO26**; la entrega histórica debe volver a evaluarse si se migra. |
| [Fase 6 — backend Supabase](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase6-backend/fase6/README.md) | Backend real, autenticación, roles, almacenamiento privado, revisión y auditoría; 7/7 verificaciones funcionales desde Windows. |
| [Fase 7 — entrenamiento IA](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/README.md) | Entrenamiento y evaluación académica de modelos candidatos, incluidos audio, caídas y armas. No aprobarlos automáticamente para vigilancia. |
| [Fase 8 — preintegración](https://github.com/joel21212123/SeguridadConVision/blob/Joel/integracion-fase6-fase7/fase8/README.md) | Unión de las ramas 6 y 7 y pruebas aisladas; todavía falta conectar captura, monitor, API y aplicación final. |

Próximas validaciones de captura:

- [ ] Repetir las pruebas P01–P08 sobre fuentes autorizadas y registrar versión de código y configuración.
- [ ] Obtener MP4 reproducible de la webcam local con el receptor externo (P10).
- [ ] Medir FPS efectivo, latencia extremo a extremo, porcentaje de fotogramas perdidos, CPU y RAM por cada fuente (P09).
- [ ] Ensayar una desconexión de red y recuperación controlada; registrar tiempo de reconexión y cierre del video.
- [ ] Comparar escenas diurnas/nocturnas y documentar limitaciones del puente EZVIZ.
- [ ] Acordar criterios de aceptación de integración con Arturo y enlace posterior con las Fases 6 y 7.

#### 10. Conclusiones

La Fase 1 demostró viabilidad funcional de captura local y remota, transmisión móvil y almacenamiento de evidencias audiovisuales en el entorno de pruebas. La integración indirecta de EZVIZ resolvió una necesidad concreta sin presentar como resuelto el RTSP nativo. Esta base permite incorporar visión artificial con YOLO26 en las siguientes fases y un backend de gestión; no corresponde afirmar que toda la solución de vigilancia integrada ya esté validada.

**Control documental:** la versión 1.3 es editable en Markdown. Se conserva el informe Word original de forma privada; las transcripciones de consola y estructuras de archivos están diferenciadas de las imágenes visuales. Las diez figuras seleccionadas se explican en el índice; dos presentan el rostro oculto y dos los datos de red ocultos. Se deben completar los datos de curso, docente, integrantes y firmas cuando el equipo confirme la portada definitiva.


## Anexo B. Fase 2 — detección y seguimiento

**Fuente:** [informe o evidencia original](entregas/arturo/fase2/INFORME_FASE_2.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Fase 2: detección y seguimiento

SeguridadConVision. Informe técnico de entrega local. Arturo y equipo de proyecto.
Fecha de preparación: 30 de noviembre de 2026, Lima.

#### 1. Resultado y alcance de la entrega

Se entrega el prototipo local de detección y seguimiento de objetos con aceleración CUDA, captura de evidencias, grabación MP4 y registro de rendimiento. El monitor combina YOLOE11s de vocabulario abierto con un especialista YOLO11n entrenado para celulares y audífonos. El seguimiento ByteTrack añade identificadores temporales y trayectorias a las detecciones finales.

La entrega cubre el trabajo local disponible. La Fase 2 original conserva un bloque externo pendiente: autorizar y probar por ZeroTier las cámaras USB y EZVIZ de los compañeros. El usuario pidió continuar sin esas cámaras el 30/11. Este documento no certifica su conexión ni declara completada esa validación.

El propósito de esta fase es reconocer personas y objetos básicos, evaluar los errores y preparar el procesamiento de video por red. La detección de armas de fuego, armas blancas, disparos o violencia no está validada en esta entrega. Un objeto detectado tampoco constituye por sí solo una intrusión o un incidente.

| Subfase | Resultado disponible |
|---|---|
| 2.1 Instalación de IA | Python, PyTorch, CUDA y YOLO funcionando en la RTX 3050. |
| 2.2 Mejora de detección | Comparación de modelos e integración selectiva del especialista. Se conservan las limitaciones medidas. |
| 2.3 Precisión personalizada | Entrenamiento con datos públicos y evaluación por clase; capturas privadas reservadas para diagnóstico. |
| 2.4 ZeroTier | Instalación y procedimientos preparados. Autorización y conectividad externa pendientes. |
| 2.5 Cámaras remotas | Android validado en Wi-Fi local. USB y EZVIZ de compañeros pendientes. |
| 2.6 Detección remota | Recepción, IA, fotos y MP4 comprobados con Android local; falta repetir con las fuentes externas. |
| 2.7 Optimización y seguimiento | Límite de 10 FPS, buffer reciente, mediciones y seguimiento por ID implementados y probados localmente. |
| 2.8 Documentación | Informe, errores, resultados, procedimiento de uso y evidencias de entrega consolidados. |

No se asigna un porcentaje de precisión global ni un 100 % de la fase: no existe un criterio de aceptación acordado que permita hacerlo. La funcionalidad local se entrega con resultados concretos y límites explícitos.

#### 2. Equipo, herramientas y arquitectura

Equipo utilizado: laptop con AMD Ryzen 7 8845HS, NVIDIA GeForce RTX 3050 Laptop de 6 GB de VRAM y aproximadamente 16 GB de RAM. La memoria libre depende de los programas abiertos. Se evitó cargar varios modelos grandes o entrenamientos en paralelo y no se cerraron aplicaciones del usuario.

El entorno del proyecto utiliza Python 3.11.9, PyTorch 2.11.0 con CUDA 12.8, Ultralytics 8.4.183, OpenCV 5.0.0.93 y NumPy 2.4.6. Se incorporó lap 0.5.14 para la asignación de asociaciones de ByteTrack. psutil registra memoria del proceso y memoria disponible del sistema. unittest ejecuta las comprobaciones automáticas.

Flujo de procesamiento: fuente de video → lectura en un hilo con un solo cuadro reciente → detector general → especialista de dos clases → combinación de cajas → seguimiento por clase → dibujo de cajas, IDs y trayectorias → visualización, fotos, MP4 e informes.

FuenteReciente admite webcam, HTTP/MJPEG, RTSP y archivos. Descarta cuadros antiguos en lugar de acumular una cola que retrase la imagen. El monitor procesa una secuencia nueva una sola vez, controla la antigüedad de la imagen y reintenta las fuentes de red cuando se interrumpen.

Se eligió conservar la combinación que sí había sido evaluada en la laptop. Cambiar a un modelo más grande no corrigió de manera consistente los errores. YOLO11s, YOLO11m y variantes YOLOE fueron comparados previamente; no se adoptó un reemplazo general que empeorase otras clases. RF-DETR y YOLO26s convencional no se presentan como candidatos ya probados en este equipo.

El seguimiento usa ByteTrack de la instalación existente de Ultralytics, con un rastreador separado por clase para evitar transferir un ID de persona a un teléfono. No añade otra red neuronal ni un modelo de reconocimiento facial. La documentación oficial describe ByteTrack como un método de asociación con movimiento y sin ReID: https://docs.ultralytics.com/modes/track/.

#### 3. Datos, entrenamiento y selección del modelo

Se utilizaron 403 imágenes de entrenamiento de Open Images con 928 cajas, y 144 imágenes de validación pública con 239 cajas. Las siete clases del conjunto son persona, celular, mouse, audífonos, ventilador, teclado y control remoto. Las 26 capturas privadas reservadas se mantuvieron fuera del entrenamiento.

El proceso conserva autoría, licencia, URL y cajas oficiales; excluye grupos y representaciones; unifica cajas de personas casi duplicadas y comprueba duplicados entre entrenamiento y validación. Se revisó visualmente una muestra, sin afirmar una revisión humana completa de las 547 imágenes. La selección de entrenamiento está limitada por el presupuesto de descarga y no es una muestra representativa de todo Open Images.

Se entrenó YOLO11n en dos etapas de 20 épocas: entrada de 512 píxeles, batch 2, cuatro hilos, workers 0 y caché de imágenes desactivada. El script exige CUDA y al menos 3 GB de RAM libre para iniciar, y vigila la disponibilidad durante el entrenamiento. En la segunda etapa el RSS pico muestreado fue aproximadamente 2505 MB y la RAM libre mínima muestreada fue 1493 MB.

El candidato completo empeoró personas, mouse y teclado. Por ello, el perfil delega únicamente celulares y audífonos al especialista y conserva las demás categorías del detector general. El código impide delegar personas. Un hash SHA-256 comprueba que los pesos cargados coincidan con el checkpoint evaluado.

Checkpoint: modelos/precision_fase2/20261028_174527/weights/best.pt. Perfil: modelos/precision_fase2/perfil_evaluado.json. SHA-256: a6199faa43cc3cbdb39ef9b8dccdafca97439c1ccd5336849b422205ab7d1bb1.

#### 4. Resultados de detección y sus límites

Evaluación histórica del 28/10/2026 sobre las mismas 144 imágenes públicas: confianza 0,40 y coincidencia de clase con IoU de al menos 0,50. TP significa aciertos localizados; FP significa predicciones incorrectas. Los resultados no se recalcularon con una nueva muestra el 30/11.

| Clase | TP / referencias antes | TP / referencias después | FP antes / después |
|---|---:|---:|---:|
| Persona | 65 / 98 | 65 / 98 | 10 / 10 |
| Celular | 12 / 30 | 26 / 30 | 5 / 7 |
| Audífonos | 0 / 26 | 7 / 26 | 0 / 4 |
| Mouse | 18 / 23 | 18 / 23 | 7 / 7 |
| Ventilador | 2 / 25 | 2 / 25 | 0 / 0 |

En este conjunto, la precisión de celular pasó de 70,6 % a 78,8 % y la recuperación de 40,0 % a 86,7 %. Para audífonos, la precisión fue 63,6 % y la recuperación 26,9 %: todavía se pierden muchos ejemplos. El incremento de recuperación introdujo falsos positivos y no constituye ausencia de errores.

La AP50 media de siete clases pasó de 0,3931 a 0,4988 en la evaluación propia. Esta cifra no equivale al porcentaje de aciertos de la aplicación ni al benchmark oficial de Open Images. El conjunto se usó para elegir clases y checkpoints, por lo que no es un test independiente de esa selección.

Open Images tiene anotaciones parciales. El evaluador ignora clases sin cajas ni ausencia verificada, en lugar de contar automáticamente todas sus predicciones como falsas. La conversión utilizada no reproduce íntegramente la evaluación oficial. Se requieren más escenas y anotaciones completas para estimar el rendimiento general.

En el diagnóstico privado de 26 capturas, los audífonos presentes y detectados pasaron de 0/25 a 16/25; las imágenes con falso celular pasaron de cuatro a cero. La presencia de persona permaneció en 26/26. Mouse y ventilador difíciles no mejoraron. Son comprobaciones de presencia hechas por el asistente sobre capturas correlacionadas, sin referencia humana certificada de todas las cajas.

#### 5. Seguimiento incorporado en esta entrega

El monitor ahora dibuja un ID temporal y una trayectoria de hasta 30 puntos para cada objeto confirmado. Registra por cuadro tiempo relativo, clase, confianza, coordenadas e ID en seguimiento.jsonl. El registro se escribe progresivamente y la memoria de trayectorias se limita a los objetos activos o retenidos.

Se conserva la detección original aunque el seguimiento todavía no confirme un objeto nuevo. El rastreador no borra una clasificación incorrecta ni la transforma en una correcta. Tampoco dibuja objetos perdidos como si siguieran presentes: las trayectorias visibles corresponden a detecciones actuales.

La retención nominal es de 1,5 segundos a la frecuencia objetivo; las pérdidas se gestionan por cuadros y el monitor reinicia ante saltos temporales mayores de 1,5 segundos o interrupciones de la fuente. Los IDs no se reutilizan dentro de una sesión después de esos reinicios. Cambiar de sesión genera un espacio de IDs nuevo.

Los IDs son asociaciones temporales, no identidades personales. No hay reconocimiento facial, ReID, seguimiento entre cámaras ni garantía de continuidad en cruces, ocultamientos largos, cambios de clase o movimientos bruscos. La continuidad bajo esas condiciones requiere pruebas nuevas con personas y videos diversos.

La comprobación controlada usó una fotografía privada antigua desplazada artificialmente y tres cuadros negros. Resultado: el ID principal 6 se mantuvo antes y despues de tres cuadros sin deteccion de persona; se emitieron tres IDs de persona en total: uno inicial reiniciado por el salto temporal del arranque, el principal y uno adicional sobre una caja pequeña. Esta caja adicional demuestra que el seguimiento tambien puede asociar un falso positivo del detector. Este ensayo comprueba integración y continuidad bajo movimiento artificial; no sustituye un video nuevo con varias personas.

#### 6. Errores encontrados y tratamiento aplicado

Celular confundido con mouse, control remoto o audífonos. Se guardaron casos, se compararon modelos y se entrenó el especialista. La mejora de celular quedó medida en datos públicos; algunas confusiones pueden persistir en otras escenas. Estado: mitigado, sin garantía universal.

Audífonos omitidos o etiquetados como otro objeto. El especialista recuperó parte de los ejemplos que el detector general omitía. La recuperación pública de 26,9 % sigue siendo baja. Estado: mejora parcial; requiere ampliar datos, poses y condiciones.

Ventilador detectado como silla y mouse sostenido por debajo o de perfil mal clasificado. Se probaron tamaños, vocabularios y candidatos; no se comprobó una corrección consistente. Se conservaron las predicciones del general y se registró el fallo en vez de ocultarlo. Estado: limitación abierta de precisión.

Modelos más grandes o configuraciones nuevas empeoraban otras clases. Se evaluaron sobre imágenes comunes y se rechazó el reemplazo completo. Solo se integraron las clases que superaron los criterios del perfil. Estado: regresiones del especialista contenidas mediante selección por clase.

Consumo de memoria durante entrenamiento. Se emplearon un modelo pequeño, batch 2, entrada 512, workers 0, caché desactivada y vigilancia de RAM. El usuario cerró voluntariamente programas que no utilizaba. Estado: entrenamiento completado con recursos acotados.

Pantalla negra o ausencia de video del teléfono. Tras revisar el funcionamiento de la cámara y mantener IP Webcam abierta se recibió video. Un intento sin cuadros se explicó porque la aplicación había sido cerrada. No se atribuye a una causa interna de Android que no se haya demostrado. Estado: recepción local comprobada; la aplicación emisora debe permanecer activa.

API de OpenCV diferente entre versiones. La llamada opcional a setLogLevel se protegió con comprobación de disponibilidad y se configuró el nivel de registro antes de importar OpenCV. Estado: compatibilidad cubierta en el entorno utilizado.

Acumulación de cuadros y visualización de video antiguo. Se usa un buffer de un cuadro, secuencia nueva y control de antigüedad; al perder la fuente se limpia la imagen y se detiene el segmento activo. Estado: recuperación y ausencia de cuadros antiguos cubiertas por pruebas.

MP4 con duración incorrecta o interrupciones simuladas como video continuo. Se usa un reloj real para escribir a frecuencia fija, con repetición breve cuando corresponde y corte ante pausas largas. Se comprueba la duración y se decodifica el archivo completo. Estado: flujo de grabación validado; los cuadros repetidos se declaran en metadatos.

Capturas de supuestos errores tratadas como etiquetas verdaderas. Cada ejemplo conserva la predicción original y queda pendiente de revisión humana. Se añadieron muestras periódicas para captar omisiones y errores estables que las heurísticas no detectan. Estado: separación entre candidato y referencia implementada.

Falsos positivos inflados por clases sin anotar. Se corrigió el evaluador para distinguir ausencia verificada de categoría desconocida y se recalcularon los resultados. Estado: corrección aplicada; permanece el límite de anotaciones parciales.

Detección sin continuidad entre cuadros. Se integró ByteTrack después de combinar los modelos, con separación por clase, trayectorias acotadas y reinicio ante cortes. Estado: funcionalidad local probada; no garantiza identidad persistente.

ZeroTier sin autorización y fuentes externas inaccesibles. Se prepararon consulta de estado, procedimientos y un transmisor alternativo con firewall limitado por IP. La última consulta histórica disponible fue ACCESS_DENIED; no se afirma una consulta nueva el 30/11. Estado: pendiente externo, no solucionado ni validado en esta entrega.

#### 7. Verificación y rendimiento

El 30/11 se ejecutó la batería completa: 65 pruebas correctas. Incluye asociación y expiración de IDs, continuidad con movimiento, preservación de cajas, combinación de modelos, evaluación por IoU, captura, reconexión HTTP, grabación y verificación de evidencias. El mensaje de fin prematuro del emisor HTTP pertenece al ensayo deliberado de interrupción; la batería terminó con código cero.

Sesión nueva de webcam: 20261130_184820_fa682b34. Duración: 120.52 s; cuadros procesados: 1084; promedio: 8.99 FPS con límite configurado de 10. Dispositivo: cuda:0; resolución: 640 × 480; errores: ninguno; reconexiones: 0.

Procesamiento mediano: 55.81 ms; percentil 95: 60.77 ms. RAM del proceso máxima muestreada: 1532.2 MB; RAM libre mínima muestreada del sistema: 1662.0 MB. VRAM PyTorch máxima asignada: 186.6 MB. La cifra de PyTorch no incluye todo el contexto CUDA y no representa la VRAM total de la aplicación.

El seguimiento emitió 91 IDs temporales y produjo IDs en 1084 cuadros. Un ID emitido no equivale a un objeto real único: cambios de clase, cortes y falsas detecciones pueden originar nuevos IDs. El ensayo de webcam valida operación y archivos, no precisión de una escena etiquetada. En esta escena sin una persona delante de la cámara se observaron categorías incorrectas, como un televisor etiquetado como espejo. No se consideran errores corregidos por el seguimiento.

La verificación posterior confirmó fotos originales y anotadas y decodificó el MP4 completo. El video principal tiene 150 cuadros a 10 FPS y 15 segundos. Los informes y metadatos se incluyen como evidencias; las imágenes y videos privados se conservan localmente y se excluyen del ZIP de entrega.

Como antecedentes, el 26/10 el general completó 900,65 segundos y 8891 cuadros a 9,87 FPS, sin errores ni reconexiones. El 28/10 el combinado completó 90,38 segundos y 846 cuadros a 9,36 FPS. El Android local completó 60,31 segundos y 537 cuadros a 8,9 FPS el 25/10, con foto y video verificados.

Estas pruebas no certifican varias horas de uso, capacidad simultánea de múltiples cámaras, latencia entre domicilios ni continuidad de identidad en multitudes. La latencia local medida excluye el tiempo previo en la cámara y la red. Los FPS limitados no representan el rendimiento máximo de la GPU.

#### 8. Uso y reproducción

En la laptop ya configurada, ejecutar PROBAR_SEGUIMIENTO.cmd o PROBAR_PRECISION_MEJORADA.cmd desde la carpeta extraída del proyecto que tenga el entorno instalado. Ambos usan la webcam, el perfil combinado, seguimiento y límite de 10 FPS. Q o Esc cierra; S guarda foto; V inicia o detiene MP4; F guarda un posible error; A activa o pausa la captura automática.

Para teléfono, usar INICIAR_CAMARA_TELEFONO.cmd con la URL vigente de IP Webcam terminada en /video y mantener la app abierta. Para una fuente de red autorizada, usar INICIAR_CAMARA_REMOTA.cmd con la URL completa del transmisor. Las IP históricas no garantizan que una fuente siga activa.

Para desactivar los IDs en una prueba comparativa, agregar --sin-seguimiento al comando de monitor_fase2.py. El seguimiento no cambia los pesos ni requiere volver a entrenar. Las fotos, clips y seguimiento.jsonl se guardan en backend/datos/fase_02/evaluaciones, dentro de la carpeta de cada sesión.

Pruebas: desde backend, ejecutar ..\.venv\Scripts\python.exe -m unittest discover -s tests -v, con YOLO_CONFIG_DIR apuntando a .config-yolo dentro del proyecto. Verificación de una sesión: ejecutar .venv\Scripts\python.exe backend/verificar_sesion_fase2.py RUTA_DEL_INFORME_JSON desde la raíz. Esta herramienta comprueba CUDA, foto y MP4; no calcula precisión ni calidad del seguimiento por sí sola.

El ZIP no incluye .venv, datasets completos ni imágenes y videos personales. Para otra PC Windows se incluye INSTALAR_DEMO.cmd, que crea un entorno Python 3.11 y permite elegir CPU o CUDA 12.8. Requiere Internet; la variante CUDA requiere GPU y controlador compatibles. El instalador no se ha ejecutado en una segunda PC.

#### 9. Trabajo externo pendiente y continuidad del proyecto

Para cerrar el bloque de cámaras previsto en el plan, el administrador debe autorizar el nodo de Arturo en ZeroTier y confirmar su IP. Cada compañero debe facilitar el protocolo, puerto y URL de su transmisor y permitir esa IP en su regla de firewall. Después corresponde repetir recepción, detección, seguimiento, fotografía, MP4 y mediciones sobre cada fuente real.

Las direcciones históricas 10.250.35.49 y 10.250.35.170 pertenecen a computadoras de compañeros; no bastan para deducir la URL de video. El transmisor EZVIZ existente admite un receptor a la vez según la información del equipo. El puerto 8766 corresponde únicamente al puente alternativo preparado por este proyecto, no a un puerto confirmado del transmisor existente.

La continuación de precisión requiere imágenes nuevas y variadas, especialmente de mouse en ángulos difíciles, ventiladores parcialmente tapados y audífonos. Debe reservarse un test independiente, con anotaciones completas, y acordar objetivos por clase antes de declarar una aceptación global. El seguimiento deberá evaluarse con videos nuevos de movimiento, cruces y ocultamientos.

#### 10. Evidencias y fuentes

El paquete incorpora el código, los dos pesos usados, el perfil con hash, el registro de las 65 pruebas y un resumen de la nueva sesión con su verificación. También incluye las evaluaciones públicas de antes y después y el diagnóstico privado en JSON, sin fotografías personales.

Informes históricos ampliados: MEJORA_PRECISION_2026-10-28.md, REVISION_IA_2026-10-26.md y CONEXION_REMOTA_FASE_2.md. Los resultados de otras fechas se identifican como antecedentes y no como pruebas nuevas del 30/11.

Fuentes técnicas: documentación oficial de seguimiento de Ultralytics, https://docs.ultralytics.com/modes/track/; documentación de YOLOE, https://docs.ultralytics.com/models/yoloe/; formato y descarga de Open Images, https://storage.googleapis.com/openimages/web/download_v7.html. Los resultados propios proceden de los archivos del proyecto, no de los benchmarks de esas fuentes.


## Anexo C. Fase 2 — conjunto de evaluación y comparación

**Fuente:** [informe o evidencia original](entregas/arturo/fase2/DATASET_Y_COMPARACION.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Conjunto de evaluacion y siguientes pasos

#### Recoleccion nueva disponible

`RECOLECTAR_ENTRENAMIENTO.cmd` abre webcam sin cargar modelos ni usar CUDA.
Teclas: 1 mouse, 2 peine, 3 ventilador, 4 audifonos, 5 celular, 6 control remoto.
S guarda una foto y B activa/pausa captura cada tres segundos. Q o ESC termina.
La captura automatica comienza apagada para que puedas colocar primero el objeto.

Muestra el objeto desde diferentes lados y distancias, con distintos fondos y luz.
No mantengas el objeto inmovil durante la rafaga. Se descartan vistas globalmente
muy similares (diferencia media < 3 en una miniatura gris 64 x 48); es una heuristica,
no garantiza diversidad y puede omitir cambios pequenos. Maximo 60 fotos por sesion
y 20 por clase, intervalo minimo de dos segundos. Esto es un primer lote, no una
cantidad que garantice precision. Captura varias sesiones y ejemplares de cada tipo.

Fotos y manifiesto: `backend/datos/fase_02/recoleccion/<sesion>/`.
Cada foto registra clase objetivo, hash y grupo, pero no se inventan cajas ni se
confirma su contenido automaticamente. Si se olvida cambiar la clase, puede
corregirse durante el etiquetado: la indicacion no se usa como etiqueta real.

`ETIQUETAR_RECOLECCION.cmd` abre la ultima sesion que tenga fotos. Marca TODOS los
objetos visibles de las seis categorias, incluidos los del fondo. Enter confirma
la imagen; E exporta solo las revisadas, conservando su particion y grupo.
Para abrir una sesion concreta usa `backend/etiquetar_objetos.py --manifest RUTA`.

Para validacion, cambia de fondo/condiciones y abre `RECOLECTAR_VALIDACION.cmd`:
crea otra sesion explicitamente separada. No repartas fotos casi iguales de una
misma rafaga entre entrenamiento y validacion. Las primeras 21 fotos de errores
siguen reservadas para evaluacion final.

El ultimo recuento antes de abrir el recolector seguia mostrando 21 referencias
reservadas pendientes de revision. El entrenamiento aun no ha comenzado. Un futuro
ajuste a seis categorias seria un detector especializado: no se asumira que conserva
las 4585 categorias del modelo actual. Mantener ese modelo como referencia y evaluar
como conservar personas y otras clases antes de integrarlo en el sistema general.

Se copiaron las 21 capturas de la sesion 20261023_230525_026c92ba, conservando
las originales, en `backend/datos/fase_02/dataset_objetos/images`.
El manifiesto guarda su sesion, hash SHA-256, estado de revision y cajas.
Las cuatro clases de esta evaluacion son mouse, peine, ventilador y audifonos de
diadema. No pretende medir el resto de las 4585 categorias.

#### Borradores y revision

Hay 11 cajas provisionales en cuatro imagenes, trazadas por inspeccion del
asistente de los originales. No se consideran referencias verificadas por el
usuario ni etiquetas de entrenamiento. Las otras imagenes necesitan anotacion.

Abre `ETIQUETAR_OBJETOS.cmd`:

- 1: mouse; 2: peine; 3: ventilador; 4: audifonos de diadema.
- Arrastra con el boton izquierdo para dibujar una caja alrededor del objeto
  completo visible. Click derecho dentro de una caja la elimina; U quita la ultima.
- Antes de confirmar, revisa todos los objetos visibles de estas cuatro clases,
  incluidos los que no tenian una caja del detector. Una imagen sin cajas solo
  es negativa si ninguno de esos cuatro objetos aparece.
- Enter confirma esa imagen y pasa a la siguiente. N/P navega sin confirmar.
- E exporta solo las imagenes confirmadas con cajas YOLO normalizadas y su lista
  de clases. Q sale guardando borradores y estados.

El editor abre fotografias locales: no carga el modelo, no usa webcam ni GPU.
Las exportaciones se versionan para no mezclar etiquetas antiguas con correcciones.
Todas pertenecen a evaluacion reservada; no se crea un comando de entrenamiento
con estas mismas fotografias.

#### Comparacion ejecutada

Ambos modelos preentrenados procesaron las mismas 21 imagenes, uno despues del
otro en CUDA, conf 0.40, entrada 640 y tres llamadas de calentamiento.
Informe: `backend/datos/fase_02/comparacion_etiquetada/20261023_231715/comparacion.json`.
La carpeta incluye las predicciones dibujadas sobre las cuatro imagenes de referencia.

| Referencia parcial | YOLOE-11s | YOLOE-11m |
|---|---|---|
| Mouse, vista superior | swim cap | iphone |
| Mouse, parte inferior | iphone | iphone |
| Peine | sun hat | sword, con cajas duplicadas |
| Ventilador, primera imagen | Sin caja coincidente | floor fan correcto |
| Ventilador, tres imagenes restantes | Una omision y dos chair | Dos omisiones y un feeding chair |
| Audifonos, cuatro imagenes | Sin caja coincidente | Tres omisiones y una caja wig |

El criterio comprueba IoU >= 0.5 y la clase esperada, acepta sinonimos explicitos
de ventilador y conserva cajas incompatibles aunque exista una caja correcta.
No se contaron cajas de personas o lentes como aciertos de las clases evaluadas.
Mediana de llamada: 19.20 ms para el pequeno y 33.72 ms para el mediano. No son FPS
completos de video. Conteos provisionales de 11 referencias: pequeno, 0 con clase
correcta presente; mediano, 1. No extrapolar esos conteos a la precision general:
se escogieron casos dificiles y las cajas de referencia requieren revision humana.

Para repetir despues de corregir etiquetas, con el entorno del proyecto:

```powershell
$env:YOLO_CONFIG_DIR = Join-Path (Get-Location).Path '.config-yolo'
.\.venv\Scripts\python.exe backend\comparar_capturas.py
```

#### Preparacion del entrenamiento

Esta unica sesion queda entera reservada para evaluacion. Recoger otras sesiones
para entrenamiento y validacion, con fondos, objetos, luces y distancias distintos.
No repartir al azar cuadros casi identicos entre entrenamiento y prueba.
Usar ejemplos de distintos celulares, controles, mouse, peines y audifonos, e
incluir las otras categorias que se quieran conservar; no ajustar un detector
general a solo cuatro clases y suponer que preservara las demas automaticamente.

La captura de candidatos actual no produce etiquetas reales ni detecta todas las
omisiones. La recoleccion dirigida de objetos y la revision humana siguen siendo
necesarias. No se lanzo entrenamiento con las 21 capturas ni se sustituyo el modelo.


## Anexo D. Fase 2 — precisión de celulares y audífonos

**Fuente:** [informe o evidencia original](entregas/arturo/fase2/MEJORA_PRECISION_2026-10-28.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Mejora medida de precision: celulares y audifonos

Se entreno un candidato YOLO11n en dos etapas de 20 epocas. No se sustituyo todo
YOLOE: el monitor combina ambos y delega solo celulares y audifonos al especialista.
Las personas, mouse, ventilador, teclado, muebles y demas categorias conservan
el detector general. El codigo impide delegar personas mediante este perfil.

#### Datos y entrenamiento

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

#### Resultados sobre las mismas 144 imagenes publicas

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

#### Comprobacion con las 26 capturas privadas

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

#### Uso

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

#### Lo que todavia requiere trabajo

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


## Anexo E. Fase 2 — validación local

**Fuente:** [informe o evidencia original](entregas/arturo/fase2/VALIDACION_FASE_2.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Validacion local de la Fase 2

#### Captura automatica de candidatos

Los accesos `PROBAR_YOLOE_MEDIANO.cmd` y `PROBAR_YOLOE_AMPLIO.cmd` activan la
captura automatica. A la pausa o reactiva; Q/ESC termina. S y F siguen disponibles.
La pantalla muestra ON/OFF/LIMITE y la cantidad de capturas automaticas.

- Se analizan las cajas cada 0.5 segundos, sin ejecutar un segundo modelo.
- Se propone revision si cambia la clase de dos cajas muy solapadas (IoU >= 0.65)
  o si la confianza queda por debajo de 0.55 en dos observaciones consecutivas.
- Esa asociacion espacial no identifica personas u objetos de forma fiable: dos
  objetos que se cruzan pueden generar un candidato. Un cambio de etiqueta no
  demuestra por si solo una equivocacion.
- Maximo una captura automatica cada 15 segundos y 20 por sesion.
- El mismo motivo y clase no se vuelven a guardar antes de 120 segundos.
- Cada caso incluye JPG original, JPG anotado y JSON con predicciones y razones.
  Tipo `candidato_automatico`, estado `pendiente_revision_humana`, sin correccion
  inventada. Las carpetas permanecen en datos/fase_02/evaluaciones/<sesion>/.
- Un error estable con confianza alta puede no ser seleccionado; usa F para
  marcarlo. Un objeto completamente omitido no se descubre con estos criterios.
- Una falla al escribir pausa la captura automatica y avisa; las predicciones
  siguen funcionando. Las capturas ya guardadas no se borran automaticamente.

Para iniciar desde consola: `python backend/probar_yoloe.py --captura-automatica`.
Sin ese argumento comienza en OFF y se puede activar con A.

#### Candidato mediano disponible para comparar

`PROBAR_YOLOE_MEDIANO.cmd` abre `yoloe-11m-seg-pf.pt` en la webcam, con 4585
categorias, confianza 0.40, entrada 640 y limite de 15 FPS. Q/ESC termina,
S guarda un ejemplo y F una confusion. El acceso habitual sigue usando el modelo
pequeno; el mediano no lo sustituye hasta evaluar su precision.

Comparacion del 23 de octubre de 2026: 16 imagenes identicas en memoria,
modelos ejecutados uno despues del otro y tres inferencias de calentamiento.
YOLOE-11s: mediana 19.48 ms, p95 22.43 ms, VRAM reservada por PyTorch 266 MB.
YOLOE-11m: mediana 32.83 ms, p95 34.40 ms, VRAM reservada por PyTorch 338 MB.
Ambos en cuda:0. No se guardaron fotos ni se midio precision. Las llamadas no
incluyen captura, dibujo ni espera de FPS. RAM disponible del sistema muy baja:
57.2 MB en una muestra y 330.9 MB en otra; cerrar apps pesadas antes de sesiones
largas. El RSS del proceso secuencial no es una comparacion aislada de RAM entre
modelos, porque el gestor de memoria y Windows pueden retener o paginar memoria.
Informe: backend/datos/fase_02/comparacion_s_m_20261023_225812.json.

Modelo candidato: `yoloe-11s-seg-pf.pt`, vocabulario incorporado de 4585 nombres.
Seleccionado para continuar tras la mejora observada por Arturo. No es una
certificacion de precision ni una implementacion de deteccion de delitos.

#### Prueba reproducible

Abre `VALIDAR_DETECCION.cmd` para una sesion de tres minutos. El programa termina
al alcanzar ese tiempo, con Q/ESC o al cerrar la ventana. Para uso sin limite de
tiempo, abre `PROBAR_YOLOE_AMPLIO.cmd`.

- Webcam 0, captura 640 x 480, entrada de IA 640, confianza 0.40.
- Limite de procesamiento: 15 ciclos por segundo. El FPS mostrado es el promedio
  efectivo desde el inicio, incluyendo lectura, inferencia, dibujo y espera.
- S: guarda ejemplo; F: guarda error observado. Ambas teclas guardan original,
  imagen anotada y JSON con cajas, categorias y confianza predichas.
- Las capturas requieren revision humana. Una prediccion no es una etiqueta real.
- No se graba video ni se envian imagenes a un servicio remoto.

Informes por sesion: `backend/datos/fase_02/evaluaciones/<sesion>.json`.
Capturas: `backend/datos/fase_02/evaluaciones/<sesion>/`.

#### Protocolo de precision pendiente de ejecutar y revisar

Muestra primero un objeto por vez y luego varios juntos. Para cada caso registra
la etiqueta que realmente corresponde, las predicciones y si falta algun objeto.
No cuentes como acierto una caja situada sobre el objeto con una clase equivocada.
No uses exclusivamente los ejemplos que salieron bien.

| Objeto real | Buena luz, cerca | Buena luz, lejos | Luz tenue | Parcialmente tapado |
|---|---|---|---|---|
| Persona | Pendiente | Pendiente | Pendiente | Pendiente |
| Celular | Pendiente | Pendiente | Pendiente | Pendiente |
| Audifonos | Pendiente | Pendiente | Pendiente | Pendiente |
| Mouse de computadora | Pendiente | Pendiente | Pendiente | Pendiente |
| Control remoto | Pendiente | Pendiente | Pendiente | Pendiente |
| Ventilador | Pendiente | Pendiente | Pendiente | Pendiente |
| Silla | Pendiente | Pendiente | Pendiente | Pendiente |

Incluye escenas sin objetos de interes para contar falsas alarmas y cambia de
fondo. Anota distancia e iluminacion aproximadas para poder repetir la comparacion.
Si despues entrenamos un modelo, reserva sesiones diferentes para evaluarlo.

Las tasas de aciertos, falsas detecciones y omisiones se calcularan solo cuando
existan referencias revisadas. No se deriva precision del porcentaje de confianza.

#### Interpretacion del rendimiento

El informe diferencia fin por tiempo, cierre del usuario, interrupcion o error.
Una sesion interrumpida no demuestra estabilidad durante todo el tiempo solicitado.
La mediana y p95 de latencia excluyen los primeros tres cuadros de calentamiento.
La RAM es el RSS del proceso, muestreado cada segundo; tambien se informa el minimo
de RAM disponible del sistema. La VRAM contabilizada por PyTorch no representa todo
el consumo de la GPU. No se mide latencia de red ni precision en esta prueba local.

Una sesion de 90 segundos verifica funcionamiento breve. Antes de dar por cerrada
la estabilidad, repetir una sesion de 15 a 30 minutos y revisar los informes.

#### Trabajo que falta para las camaras remotas

Conocer la URL, puerto y protocolo de cada transmisor, instalar y autorizar
ZeroTier, y permitir la IP nueva en las reglas existentes del emisor. No se
modifican firewall ni equipos remotos como parte de esta validacion local.


## Anexo F. Fase 2 — preparación de conexión remota

**Fuente:** [informe o evidencia original](entregas/arturo/fase2/CONEXION_REMOTA_FASE_2.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Preparacion de conexion remota — Fase 2

Actualizacion 27/10/2026: nueva consulta confirma ACCESS_DENIED y ninguna IP para
Arturo. El companero indica que su EZVIZ ya funciono con otro receptor. Reutilizar
primero ese transmisor y solicitar su protocolo/puerto/URL. Se preparo
`PAQUETE_COMPANERO_EZVIZ.zip` con instrucciones y puente MJPEG alternativo; no se
ha enviado a nadie ni probado en el equipo remoto. `VALIDAR_EZVIZ.cmd` queda listo
para una prueba de tres minutos cuando el acceso y el transmisor esten disponibles.

Fecha: 23 de octubre de 2026.

#### Instalacion y solicitud realizadas

- ZeroTier One 1.16.2 instalado con winget desde el instalador oficial de ZeroTier;
  el gestor verifico su hash antes de instalar. El servicio esta en ejecucion.
- Nodo de esta laptop: **f5ef2ac278**.
- Red solicitada: **b103a835d2dd2f76**.
- El nodo puede comunicarse con ZeroTier (online), pero eso no demuestra acceso
  a la red privada ni a las camaras.
- La consulta inicial dio REQUESTING_CONFIGURATION y ninguna IP asignada.
- La ultima consulta confirmo **ACCESS_DENIED**, sin IP: falta autorizar el nodo
  en el controlador de la red. El script de consulta termino correctamente.
- Se conservaron allowDefault=false, allowGlobal=false, allowDNS=false y
  allowManaged=true para esta red en esta laptop. No se ajustaron IP de otros nodos.

Ultimo resultado de la consulta: backend/datos/fase_02/red/estado_zerotier.json.
El fichero solo contiene estado, nodo, IP y preferencias; no guarda tokens secretos.

#### Accion pendiente del administrador

Cuando este disponible, abrir la red en ZeroTier Central y autorizar el miembro
**f5ef2ac278**, identificado como la laptop de Arturo. Comprobar despues la IP
administrada que le asigna el controlador; no inventar ni reutilizar la de otro equipo.

Texto para compartir manualmente:

> Ya instale ZeroTier. El nodo de mi laptop es f5ef2ac278 y solicite acceso a la
> red b103a835d2dd2f76. Autoriza ese miembro y confirmame la IP asignada. Despues
> habra que permitir esa IP en los transmisores y sus reglas de firewall existentes.

No se envio este mensaje a nadie desde Codex.

#### Al volver los companeros

| Fuente | Equipo indicado por el companero | Datos todavia necesarios |
|---|---|---|
| Webcam USB | 10.250.35.49 | URL completa, puerto y protocolo del transmisor; autenticacion si corresponde |
| EZVIZ H8c Pro 2K | 10.250.35.170 | URL/puerto del puente Python; coordinar su receptor unico |

Estas IP son de equipos remotos segun el mensaje del companero, no rutas RTSP
verificadas de las camaras. No se conocen los puertos ni se hicieron escaneos.
Arturo indico que las personas con las camaras no estan disponibles actualmente.

1. Ejecutar VER_ESTADO_ZEROTIER.cmd y comprobar estado OK e IP propia asignada.
2. Confirmar que los equipos remotos estan encendidos y unidos a la misma red.
3. Los responsables permiten la nueva IP de Arturo en sus reglas actuales.
4. Probar conectividad con el puerto concreto del transmisor, sin desactivar firewall.
5. Abrir una fuente a la vez y comprobar imagen antes de activar IA y grabacion.
6. Medir FPS y latencia, verificar las fotos/MP4 y documentar la sesion remota.

Acceso preparado: `INICIAR_CAMARA_REMOTA.cmd`. Solicita la URL completa y abre
YOLOE en CUDA, con S para foto, V para MP4 y Q para salir. Primero verificar
el acceso a ZeroTier y coordinar el receptor unico de EZVIZ. Tras cerrar la
sesion, `backend/verificar_sesion_fase2.py` comprueba el informe y decodifica
todos los cuadros de los MP4. La disponibilidad de este acceso no prueba
conectividad con los dos transmisores pendientes.

#### Consultas posteriores

VER_ESTADO_ZEROTIER.cmd solicita elevacion de Windows y solo consulta el estado;
no vuelve a unir redes ni cambia preferencias. CONFIGURAR_ZEROTIER.ps1 conserva
la configuracion explicita para esta red; el parametro -SoloEstado la convierte
en consulta. Ninguno lee ni muestra identidad secreta ni authtoken.

La ejecucion elevada es necesaria por los permisos del cliente CLI local. No se
cambia la politica de ejecucion de PowerShell del sistema; el indicador Bypass
solo se aplica al proceso que ejecuta estos scripts locales.

Documentacion oficial: https://docs.zerotier.com/cli/ y
https://www.zerotier.com/download/.

#### Estado honesto de la Fase 2

2.4 avanzo con instalacion y solicitud de ingreso; no esta cerrada sin estado OK
e IP propia. 2.5 y 2.6 siguen pendientes de autorizacion, transmisores disponibles
y pruebas de video. No se ha demostrado conectividad remota ni deteccion remota.


## Anexo G. Fase 3 — revisión de riesgos y resultados

**Fuente:** [informe o evidencia original](entregas/arturo/fase2/INFORME_FASE_3.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Fase 3 — Revisión de riesgos y resultados

#### Uso

- Ejecutar PROBAR_FASE3.cmd en Windows para abrir la webcam con deteccion combinada y ByteTrack.
- R guarda un incidente marcado por el operador. S guarda una foto, V inicia o detiene un clip y Q cierra.
- Para un archivo, ejecutar desde la raiz del proyecto:

```powershell
.\.venv\Scripts\python.exe backend/monitor_fase2.py --source "video.mp4" --nombre prueba_fase3 --revision-riesgos --perfil-especialista modelos/precision_fase2/perfil_evaluado.json
```

Los ejemplos quedan en backend/datos/fase_02/evaluaciones. Cada candidato guarda una imagen original, una anotada y un JSON con fecha, fuente, clase, confianza, caja, ID temporal y estado pendiente de revision humana. Las marcas del operador registran el origen manual. V guarda los clips de forma independiente.

#### Validacion del 01/12/2026

- Pasaron las 65 pruebas de regresion existentes. Una prueba directa adicional comprobo tres observaciones consecutivas, interrupcion de la racha, ausencia de duplicados mientras el indicio siga visible y rechazo de una etiqueta cotidiana.
- Sesion 20261201_222637_53700e3f: 87 cuadros sobre un video local ya disponible, CUDA y captura inicial. El video no contiene armas y no valida deteccion positiva ni la tecla R.
- YOLOE con el especialista: cero de dos positivos reconocidos como indicios en las dos fotos publicas disponibles. La pistola dio stop light y el cuchillo manatee. Resultados en fase3_positivos_yoloe.json bajo backend/datos/fase_02.
- Grounding DINO experimental: otros cero de dos positivos reconocidos y cero indicios en 26 capturas negativas. Mediana 382,03 ms por imagen. Confundio la pistola con mouse o control y omitio el cuchillo. Informe en backend/datos/fase_02/grounding_dino/20261201_222717/informe.json. La procedencia y licencias de las dos referencias se registran en PRUEBA_GROUNDING_DINO_ARMAS.md.

#### Estado

El flujo de revision local implementa persistencia por ID, evidencia y marcas manuales. La prueba de dos fotos es diagnostica. Su resultado impide promover cualquiera de los dos detectores a una alerta operativa. La persistencia de una etiqueta incorrecta tampoco la corrige.

Quedan pendientes datos anotados y un conjunto de prueba independiente, un detector que supere esa prueba, y la evaluacion por separado de agresiones en video y sonidos de disparos con audio. Las pruebas de las camaras remotas siguen pendientes de coordinacion.

#### Ensayo adicional con consultas separadas

Se añadió el perfil separado y la opción --imagen para evaluar imágenes propias.
En las dos referencias aparecieron las clases esperadas, pero también clases
incorrectas cruzadas. Hubo indicios en 17 de 26 imágenes negativas y el tiempo
mediano fue 747,27 ms por imagen. Estas capturas no constituyen una muestra
independiente. El perfil queda disponible para análisis de archivos.

Comando de reproducción desde la raíz de SeguridadConVision:
`.\.venv\Scripts\python.exe backend/probar_dino_archivos.py --perfil separado --imagen "foto.jpg"`

Informe del ensayo: backend/datos/fase_02/grounding_dino/20261201_223037/informe.json.

#### Análisis local de video

El analizador experimental lee archivos de video, toma una muestra por segundo
por defecto y guarda las marcas de tiempo, cajas y fotos de los candidatos.
Para ejecutarlo desde la raiz:

```powershell
.\.venv\Scripts\python.exe backend/analizar_video_fase3.py "video.mp4" --intervalo 1
```

Requiere CUDA y los pesos locales de Grounding DINO. Los resultados quedan en
backend/datos/fase_02/fase3_video. El muestreo puede omitir objetos visibles
durante un intervalo breve. Los candidatos requieren revision humana.

Para entrenar y medir deteccion de peleas con etiquetas temporales, la fuente
documentada es NTU CCTV-Fights (https://rose1.ntu.edu.sg/dataset/cctvFights/).
El acceso requiere aprobacion academica. La evidencia actual corresponde a
objetos visibles. El clasificador de agresiones y el detector acustico siguen
pendientes de entrenamiento y validacion con datos etiquetados.

#### Clasificadores adicionales y demo integrada

El comando siguiente analiza el clip para posibles armas visibles y peleas,
y procesa opcionalmente su pista WAV PCM16 a 16 kHz. La pista se entrega como
archivo separado. Los tres resultados quedan enlazados en un informe local.

```powershell
.\.venv\Scripts\python.exe backend/analizar_incidente_fase3.py "video.mp4" --wav "audio.wav" --salida "resultado_fase3"
```

- Peleas: modelo lineal sobre flujo óptico para los primeros seis segundos.
  Se entrenó con 228 clips del repositorio de los autores (revisión
  ff83b7c521e5ca4eb67a212cc42dbc54f39d6290). Evaluación sobre 42 clips de
  fuentes distintas: 17 VP, 12 VN, 5 FP y 8 FN. Se omitieron 30 clips sin
  fuente identificada. Pesos y métricas en modelos/peleas-fase3/informe.json.
  Fuente: https://github.com/seymanurakti/fight-detection-surv-dataset
- Audio: AST del MIT con pesos locales en modelos/ast-fase3 y ventanas de
  cinco segundos. Se verificó inferencia CUDA sobre seis segundos de silencio,
  sin candidatos en dos ventanas. Pendiente medir positivos y ruidos parecidos.
  Fuente: https://huggingface.co/MIT/ast-finetuned-audioset-14-14-0.443
- Armas visibles: se conserva Grounding DINO experimental, con los falsos
  positivos descritos arriba.

El flujo integrado trabaja sobre archivos. Los puntajes son indicios para revisión
humana. La validación en cámaras y la calibración con datos independientes de
armas y audio siguen abiertas.

#### Últimas comprobaciones de cierre

- El clasificador de peleas ahora recorre todo el archivo en ventanas de seis
  segundos. Un video de 30 segundos produjo cinco ventanas y ningún indicio;
  fi016.mp4, positivo del grupo de prueba, obtuvo 0,777.
- AST detectó un positivo público C3GD de un segundo con puntuación 0,6014
  sobre el umbral 0,5. Se remuestreó de 48 a 16 kHz para el análisis.
  Informe: backend/datos/fase_02/fase3_audio_positivo_informe.json.
  Fuente: https://github.com/Stonewall-Defense/C3GD
- Webcam con el monitor y la revisión habilitada: 157 cuadros, 7 FPS, CUDA.
  Sesión 20261201_224031_a7c4973e. El verificador comprobó la foto y
  decodificó el MP4. Esta prueba valida el monitor y las evidencias, no la
  clasificación positiva en vivo de los tres riesgos.

La demo de archivos se puede usar como entrada de la fase siguiente. El cierre
de detección fiable en vivo sigue abierto: quedan falsos positivos de armas,
evaluación acústica con grabaciones variadas y una prueba con positivos y
negativos en las cámaras objetivo.


## Anexo H. Fases 4 y 5 — informe técnico

**Fuente:** [informe o evidencia original](entregas/gabriel/INFORME_TECNICO.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Informe técnico preliminar — Fases 4 y 5

**Fecha:** 3 de diciembre de 2026.
**Repositorio previsto:** `joel21212123/SeguridadConVision`.
**Rama local prevista:** `codex/gabriel-fase4-fase5`, base comunicada `fcc18c7`.

#### Objetivo y arquitectura

El aporte comprueba dos aspectos acotados antes de una integración: el análisis de consistencia de registros ficticios de IDs y el ciclo de vida local de eventos de demostración. La solución usa Python, unittest y SQLite de la biblioteca estándar. El evaluador recibe etiquetas ya asignadas; no procesa imágenes. La demo pasa eventos ficticios a un validador parcial y un almacén local, con revisión y registro histórico. No hay llamadas de red ni acciones automáticas.

#### Resultados verificados

Se ejecutaron 19 pruebas automatizadas en Linux con Python 3.13.5: 19 aprobadas, 0 fallidas. Véase `resultados/pruebas_cloud.txt`. La demo produjo siete observaciones de dos objetos ficticios, una observación sin ID y un cambio de ID entre observaciones asignadas. No hubo IDs compartidos en esa muestra. Se verificó un alta, rechazo de un reintento idéntico tras reabrir SQLite y descarte con historial de dos estados. Estos resultados son pruebas de lógica y no miden precisión, FPS ni desempeño de detectores.

#### Decisiones y límites

Se eligió SQLite y un contrato de ejemplo sin dependencias externas para evitar instalaciones y permitir pruebas inmediatas. La evidencia se limita a metadatos declarados (MIME y tamaño); no se valida ni almacena contenido de archivos. El historial no tiene firma criptográfica ni autenticación. El formato es una aproximación local de campos descritos por el equipo, no una certificación de compatibilidad con el backend. El tipo ficticio no se debe importar en el sistema real. No se ejecutaron las 65 pruebas históricas de Arturo ni se verificaron sus pesos. No hubo acceso al disco D durante la preparación.

#### Criterios pendientes

Ejecutar estas pruebas en Windows con Python 3.12, revisar SHA-256 de la entrega original en D, reproducir la base de Arturo con su entorno compatible, acordar el contrato real con Joel y revisar los resultados con el equipo antes de declarar cerradas las fases. El paquete no es una implementación completa de las fases 4 y 5.

#### Cierre de la entrega preliminar

- Validacion en Windows: 19 de 19 pruebas aprobadas.
- Validacion en Linux: 19 de 19 pruebas aprobadas.
- Integridad SHA-256: 149 de 149 archivos correctos.
- Archivos faltantes: 0.
- Diferencias de integridad: 0.
- Panel HTML de resultados generado localmente.
- Sin dependencias adicionales para el prototipo.
- Sin modificaciones en las entregas originales.

El aporte permite evaluar registros sinteticos y gestionar
eventos simulados con persistencia y revision humana.

La reproduccion de ByteTrack, la deteccion operativa de
riesgos y la integracion real con el backend siguen pendientes.

#### Validacion ampliada de Fase 5

Se incorporaron seis pruebas adicionales sobre revision
humana de eventos ficticios, duplicados, conflictos,
independencia de registros y persistencia.

Resultados acumulados:

- Pruebas propias: 25/25.
- Pruebas originales reproducidas: 17/17.
- Total seleccionado: 42/42.
- Pruebas fallidas: 0.
- Integridad original: 149/149 archivos.

El panel HTML fue actualizado con los nuevos resultados.
El alcance permanece limitado a validaciones controladas
y gestion de eventos simulados.


## Anexo I. Fases 4 y 5 — aciertos y errores

**Fuente:** [informe o evidencia original](entregas/gabriel/ACIERTOS_Y_ERRORES.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

﻿# Informe de aciertos y errores - Fases 4 y 5

#### 1. Desarrollo realizado

Se desarrollo un prototipo para evaluar registros sinteticos
de seguimiento y gestionar eventos simulados mediante Python
y SQLite. Asimismo, se reprodujeron pruebas originales de
ByteTrack, procesamiento de video y verificacion de evidencias.

#### 2. Aciertos

- Reproduccion satisfactoria de las nueve pruebas de ByteTrack.
- Validacion de la consistencia de identificadores sinteticos.
- Persistencia de eventos mediante SQLite.
- Control de registros duplicados y conflictos.
- Registro del historial de revision humana.
- Validacion de fechas, identificadores y estados.
- Reproduccion de cuatro pruebas originales de video.
- Reproduccion de cuatro pruebas originales de evidencias.
- Verificacion SHA-256 de los 149 archivos originales.
- Implementacion de un panel HTML de resultados.
- Validacion del prototipo en Windows y Linux.
- Trabajo independiente sin modificar archivos del equipo.

#### 3. Errores y dificultades encontradas

| Dificultad | Solucion aplicada | Estado |
|---|---|---|
| Entorno remoto sin acceso al disco D | Ejecucion y validacion mediante PowerShell local | Resuelto |
| Dependencias de IA no instaladas | Creacion de entorno virtual independiente | Resuelto |
| Diferencias respecto al entorno original | Validacion con Python 3.12 y PyTorch CPU | Resuelto para las pruebas seleccionadas |
| PowerShell interpretaba la salida de unittest como error | Redireccion mediante cmd.exe | Resuelto |
| Espacios sobrantes detectados por Git | Correccion del formato de los archivos | Resuelto |
| Panel con resultados desactualizados | Actualizacion del generador HTML | Resuelto |
| Diferencias entre el contrato local y el backend | Comparacion documental de ambos contratos | Integracion pendiente |

#### 4. Resultados obtenidos

| Pruebas | Aprobadas | Fallidas |
|---|---:|---:|
| Prototipo inicial | 19 | 0 |
| Revision simulada adicional | 6 | 0 |
| ByteTrack original | 9 | 0 |
| Video original | 4 | 0 |
| Evidencias originales | 4 | 0 |
| Total | 42 | 0 |

Integridad de archivos originales: 149 de 149.
Archivos faltantes: 0.
Diferencias SHA-256: 0.

#### 5. Tecnologias utilizadas

Python 3.12, PyTorch 2.11.0 CPU, Ultralytics 8.4.183,
ByteTrack, OpenCV, NumPy, SQLite, unittest, HTML,
CSS, PowerShell, Git y GitHub.

#### 6. Limitaciones y pendientes

Las pruebas corresponden a escenarios controlados y datos
sinteticos. No certifican precision operativa con camaras reales.

La deteccion operativa de riesgos, la integracion con el backend
y la validacion integral del sistema permanecen pendientes.

#### 7. Conclusion

Los componentes evaluados superaron las 42 pruebas seleccionadas.
El aporte se encuentra documentado y publicado en una rama
independiente, disponible para revision y consolidacion
con las entregas de los demas integrantes.


## Anexo J. Fase 6 — backend y verificación

**Fuente:** [informe o evidencia original](fase6/INFORME_TECNICO_FASE6.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Seguridad con Visión — Informe técnico Fase 6

**Fecha:** 2 de diciembre de 2026 (Perú).  
**Rama:** Joel/fase6-backend; base main, commit 54becb951985bd2114412f012db0ee587de07b69.  
**Estado:** backend funcional con PostgreSQL y Storage reales instalados en Supabase. **Cierre funcional en la Dell:** Auth/REST/Storage real y flujo de escritura/revisión verificados (7/7).

#### Alcance

API FastAPI con Auth real, cámaras, eventos, revisiones, evidencias y auditoría. Roles admin, operator, viewer; aislamiento por sede, actor obtenido de la identidad autenticada. No necesita cómputo IA. El backend conserva indicios y revisión humana; no altera Fase 7 ni activa modelos experimentales. Compatible con el registro JSONL de etapa 03 mediante importación explícita. El arranque normal no tiene SQLite ni modo demo.

#### Arquitectura

```mermaid
flowchart LR
 A[Monitor o cliente autorizado] --> B[FastAPI local /api/v1]
 B --> C[Supabase Auth: login y JWT]
 B --> D[Data API / PostgreSQL con RLS]
 B --> E[Storage privado]
 D --> F[Auditoría inmutable para clientes]
 D --> G[Metadatos de archivos]
```

- Postgres: seis tablas scv6_*, 20 políticas RLS, claves compuestas que impiden referencias entre sedes, índices por sede/fecha, grants por columna y funciones privadas de integridad y auditoría.
- Autenticación: login, renovación y cierre de sesión mediante Supabase Auth, JWT del usuario en las peticiones de la API. No service_role ni credenciales de administrador de base en clientes. La cuenta del responsable se confirmó y asignó al rol admin de la sede SeguridadConVision.
- Integridad: idempotencia por cámara + origen, revisión versionada terminal, SHA256, límite de imagen, no sobrescritura. Se informa conflicto si un origen se reutiliza con contenido distinto.
- Evidencias: bucket scv6-evidence privado con 2 MiB por objeto JPEG/PNG; límite de 10 reservas por evento. La reserva puede quedar pendiente si la subida falla; la reanudación verifica SHA256. Auditoría de reserva, no de carga completada.
- Privacidad: no guardar URL RTSP ni credenciales ni datos identificadores de personas; API en loopback por defecto. La clave publicable de Supabase está en config_public.json; no es clave privada y el acceso depende de JWT y RLS.

#### Pruebas ejecutadas

| Grupo | Cantidad | Método | Resultado |
|---|---:|---|---|
| API (código) | 34 | FastAPI TestClient con repositorio de pruebas aislado | 34 aprobadas |
| Adaptador Supabase | 19 | httpx MockTransport | 19 aprobadas |
| Importador monitor | 3 | Validación de eventos y rutas | 3 aprobadas |
| HTTP extremo a extremo local | 16 | Uvicorn loopback, repositorio de pruebas inyectado | 16 aprobadas |
| Supabase PostgreSQL real | 6 tablas / 20 políticas | Aplicación de migración, inspección de esquema | Confirmadas |
| RLS real | conjunto de asertos | Roles y JWT claims de prueba transaccionales con rollback | Aprobado |
| Admin real | 1 cuenta | Membresía y visibilidad bajo rol authenticated simulado | Aprobado |

La ejecución de migración agregó objetos aislados, no modificó el almacenamiento ni datos del entrenamiento. El test real de RLS no prueba autenticación HTTP ni transferencia binaria; desde este entorno la URL pública de Supabase no respondió y no se tiene la contraseña del usuario. Se requiere comprobación de extremo a extremo desde Windows, con script de inicio de sesión y lectura que no imprime tokens. La cuenta y la infraestructura remota ya están preparadas. En las pruebas de código no se compartieron credenciales reales.

#### Incidencias y decisiones

- Primera consulta Supabase interrumpida; se retomó y completó migración real tras aclarar el requisito del responsable. Solo el código de pruebas usa SQLite inyectado, no el arranque operativo.
- HTTP local heredaba proxy SOCKS sin dependencia; los clientes de prueba y el adaptador usan conexión explícita sin proxy ambiental. Las 16 comprobaciones locales concluyeron.
- El entorno de desarrollo no tiene acceso HTTP directo al dominio del proyecto (timeout); la verificación real se completó por SQL y posteriormente se completó el flujo Auth/REST/Storage desde la Dell.
- Asesor Auth: protección contra contraseñas filtradas deshabilitada. No modificar ajustes globales sin revisar disponibilidad/plan; no equivale a auditoría de seguridad completa.
- Starlette informó advertencia por deprecación del transporte TestClient; pruebas y servidor local concluyeron sin fallos.

#### Entrega y siguiente verificación

Código, pruebas, Swagger, SQL aplicado, adaptador Auth/REST/Storage, inicio PowerShell y script de verificación. La API se ejecuta en Dell, sin GPU ni Docker, con datos reales en Supabase. El archivo `evidencias/supabase_real.json` documenta comprobaciones remotas. La escritura de cámara técnica/evento/evidencia y la descarga se completaron desde la Dell; la consulta SQL independiente corroboró la existencia del objeto y metadatos. El despliegue público queda fuera de este cierre: HTTPS, rate limiting, retención, autorización de imágenes, evaluación con usuarios de distintas sedes y pruebas de carga.

#### Arranque verificado en la Dell (02/12/2026, hora de Perú)

El responsable compartió la salida de PowerShell 5.1: clonación de `Joel/fase6-backend` terminada, instalación de dependencias exitosa dentro de `D:\Proyectos\SeguridadConVision-Fase6\fase6\.venv`, y Uvicorn con `Application startup complete` y escucha local `127.0.0.1:8086`. El aviso de actualización de pip no es un fallo. El entorno virtual está en D:; caché o temporales gestionados por Windows/pip pueden residir en C:. No se registraron credenciales. Esta evidencia confirma arranque del proceso en Windows; la sesión autenticada se confirmó posteriormente (véase el nuevo apartado). Siguiente: ejecutar `scripts/verificar_conexion.py` en otra terminal sin cerrar Uvicorn y registrar el resumen sin tokens. Evidencia: `evidencias/arranque_windows.json`.

#### Integración posterior de las fases

Se preparó `PLAN_INTEGRACION.md` para unir Fase 6 y Fase 7 en una rama separada, preservar el historial de ambos trabajos y planificar adaptadores y pruebas de extremo a extremo. La unión depende de validar el flujo Auth/REST/Storage, de no activar detectores experimentales como alertas reales, y de coordinar las demás ramas con sus responsables. No se ha ejecutado ninguna fusión.

#### Conexión Auth/REST real verificada (02/12/2026, Perú)

El responsable ejecutó `scripts/verificar_conexion.py` desde la Dell en D:. La salida confirma `Sede: SeguridadConVision | Rol: admin | Cámaras consultadas: 0 | Eventos consultados: 0 | Auditoría consultada: 0` y `CONEXIÓN REAL VERIFICADA. No se crearon registros.` Por tanto se verificaron login, identificación de membresía y consultas autorizadas por HTTP con la cuenta real. No se guardaron correo, contraseña ni JWT en esta evidencia. Véase `evidencias/conexion_windows_real.json`. No prueba creación ni Storage binario todavía.

Se añadió `scripts/verificar_flujo_real.py`, con consentimiento explícito para escribir una cámara técnica, evento de cobertura no operativa identificado como prueba, PNG sintético sin personas, revisión descartada y auditoría. 2 pruebas aisladas nuevas aprobaron flujo, reanudación sin duplicar y rechazo de cámara incompatible. Este test de software no reemplaza el flujo real en la Dell. La prueba real se completó posteriormente (véase cierre).

#### Cierre: 7/7 en Windows y Supabase real (02/12/2026, Perú)

El usuario ejecutó el verificador y canceló inicialmente porque escribió `confirmar` en minúsculas; no hubo escrituras. Al introducir `CONFIRMAR` y sus credenciales, pasaron los siete pasos de la prueba. La comprobación adicional SQL del registro identificado por el responsable confirma un evento único, un metadato de imagen PNG de 3.567 bytes con objeto existente en el bucket privado, estado descartado, versión 2 y auditoría `camera_created`, `event_created`, `event_reviewed` y `evidence_reserved`. SHA256: `104bba11fd99485e991847297fcedbd5e9723811ebcb010ad89b877e97653a78`. La descarga de bytes y hash se verificó en el cliente Dell, no solo mediante SQL.

| Comprobación | Resultado |
|---|---|
| Cámara técnica real en DB | OK |
| Evento técnico | OK |
| Idempotencia | OK, un solo evento |
| Storage, subida y descarga | OK, SHA256 coincide |
| Acceso sin autenticación | OK, bloqueado |
| Revisión y control de versión | OK, descartado v2 |
| Auditoría | OK, cuatro acciones |

Evidencias conservadas en `evidencias/flujo_windows_real.json`. La prueba no representa uso de IA ni vigilancia real. Se verificó el backend en entorno local con la base remota real; todavía no es despliegue público ni prueba de carga o de todos los roles vía HTTP. Los dos datasets de entrenamiento permanecen en el proyecto y las ramas de colaboradores no se alteraron. Estado: cierre funcional Fase 6 dentro del alcance aprobado; integración posterior de Fase 7 en rama propia, sin activar modelos no validados.


## Anexo K. Fase 7 — entrenamiento, metodología y métricas

**Fuente:** [informe o evidencia original](fase7/INFORME_TECNICO_FASE7.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Seguridad con Visión
#### Informe técnico — Fase 7: entrenamiento y evaluación de IA

**Responsable:** Cristopher Saldaña  
**Rama:** `Joel/fase7-entrenamiento`  
**Última actualización:** 2 de diciembre de 2026 (hora de Perú)  
**Estado:** cierre técnico académico completado; candidatos experimentales no autorizados para producción.

Este documento reúne las decisiones, implementaciones, pruebas, errores, correcciones y evidencias de la Fase 7. Las secciones 1–22 conservan la secuencia histórica de trabajo; sus pendientes de ejecución quedan resueltos en la sección 23 cuando corresponde. Se mantiene el modelo actual sin cambios: la evaluación final no autoriza activar los candidatos en producción.

#### 1. Objetivo y alcance

Mejorar la capacidad del sistema para reconocer objetos y posibles situaciones de riesgo en video, reduciendo falsas alarmas y omisiones mediante datos etiquetados y evaluación reproducible. Se busca aprovechar recursos gratuitos, limitar el tamaño de almacenamiento y evitar interferir con el trabajo de las demás fases del equipo.

**YOLO26** es la familia de detección de objetos adoptada para el proyecto. La clasificación temporal de peleas se aborda como una tarea complementaria: reconocer un objeto en un cuadro aislado no basta para determinar si existe una agresión. Por eso se preparó un clasificador de secuencias R3D-18. No se ha entrenado YOLO26 con el lote de peleas; sus etiquetas son de clip completo, no cajas de objetos.

El alcance principal, aclarado por el responsable el 02/12/2026, comprende **asaltos y robos, hechos de violencia potencialmente letal asociados al robo, emergencias cardíacas y accidentes infantiles en el hogar**. Son objetivos de asistencia y alerta, no diagnósticos médicos ni determinaciones jurídicas. La matriz de requisitos y plan de datos se detalla en la sección 15.

Los dos primeros lotes cubren solamente **agresión física/no agresión** y constituyen un subexperimento complementario del módulo de seguridad. No sirven para confirmar robos, homicidios, infartos ni accidentes infantiles. No se continuará optimizando ese subexperimento en detrimento de los objetivos principales. Los detectores de objetos, las secuencias de desplome/caída, zonas de peligro y audio se prepararán y evaluarán por separado.

#### 2. Arquitectura y herramientas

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

#### 3. Adquisición y control del dataset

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

![Figura 1. Distribución del dataset por partición.](fase7/figuras/01_particiones_dataset.svg)

*Figura 1. Distribución de los 300 clips, incluyendo los excluidos.*

#### 4. Optimización de almacenamiento sin degradación excesiva

Se implementó [`backend/preparar_videos_nube.py`](fase7/backend/preparar_videos_nube.py) para generar copias H.264 sin reemplazar los originales. Se empleó CRF 20 y se estableció SSIM mínimo de 0,97. La conversión conserva resolución, número de cuadros, FPS y duración, y copia las pistas de audio sin recodificarlas cuando existen. Si el candidato comprimido no ahorra espacio o incumple el control de calidad, se conserva una copia del archivo original.

##### 4.1 Procedimiento de compresión y empaquetado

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

##### 4.2 Resultados de compresión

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

![Figura 2. Tamaño original y optimizado.](fase7/figuras/02_compresion.svg)

*Figura 2. Comparación de almacenamiento con la misma resolución y FPS.*

El ahorro fue moderado porque los archivos ya utilizaban compresión H.264. Se priorizó conservar los detalles visuales y temporales relevantes. En una muestra ordenada de 24 clips, 12 positivos y 12 negativos, el clasificador histórico mantuvo su decisión antes y después de comprimir (24/24). Esta comprobación no demuestra equivalencia en todos los clips ni en los futuros detectores de objetos pequeños.

Se superaron seis pruebas automatizadas relacionadas con la compresión, decodificación, preservación de originales y audio, hashes y separación de fuentes. Evidencias: [resumen de compresión](fase7/evidencias_fase7/compresion_resumen.json), [comparación de 24 clips](fase7/evidencias_fase7/comparacion_clasificador_24_clips.json) y [procedimiento completo](fase7/VIDEOS_NUBE_FASE7.md).

#### 5. Almacenamiento seguro y descarga reproducible

Se creó el proyecto gratuito de Supabase `SeguridadConVision-Entrenamiento`, con el bucket privado `training-private` y el dataset versionado `peleas-v1`. Para respetar el límite por archivo del plan gratuito, el ZIP fue dividido en tres partes binarias de hasta 32 MiB. Se almacenó también el manifiesto. La ocupación total verificada de los cuatro objetos fue 86.657.062 bytes.

El catálogo PostgreSQL registra versión, etiquetas, fuente, partición, tamaño y SHA256, y distingue los resultados experimentales de los candidatos aceptables. Las tablas tienen RLS, sin acceso directo para usuarios anónimos o autenticados externos a la función. Los tokens aleatorios se limitan al dataset, operación y tiempo de validez; sólo el hash del token se almacena en la base de datos. Las URLs firmadas de descarga caducan a los diez minutos. La clave de servicio no se publica ni se incorpora al notebook o a GitHub; la autorización de subida inicial fue revocada.

##### 5.1 Esquema diseñado en PostgreSQL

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

##### 5.2 Carga inicial y consumo de almacenamiento

El paquete se dividió en partes de 32 MiB: 33.554.432, 33.554.432 y 19.229.631 bytes, más el manifiesto de 318.567 bytes. La función `training-access` verifica el hash SHA256 de un token temporal y sólo autoriza una subida de objetos previamente registrados mientras el dataset está en `staging`. Después de subir, se comprobó catálogo, tamaños y existencia de objetos; se marcó el dataset como `ready` y se desactivó la autorización de subida. A continuación se probó la descarga completa y su integridad. El resultado es un lote versionado, de lectura privada.

##### 5.3 Descarga, integridad y almacenamiento temporal

El cliente [`backend/dataset_supabase.py`](fase7/backend/dataset_supabase.py) reconstruye el ZIP tras comprobar las partes, valida el SHA256 del paquete, extrae de forma controlada y comprueba el manifiesto y los 300 hashes. Si los datos locales son íntegros, reutiliza la caché sin conexión; esto evita transferencias repetidas y duplicación innecesaria de archivos temporales.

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

El asesor y los códigos HTTP describen las comprobaciones realizadas, no una certificación de seguridad. Véase [configuración de Supabase](fase7/SUPABASE_FASE7.md), [esquema SQL](fase7/supabase/training_schema.sql) y [registro de verificación](fase7/evidencias_fase7/supabase_verificacion.json).

#### 6. Primer modelo de referencia: flujo óptico

Se preparó y entrenó un modelo lineal sobre rasgos de movimiento para comprobar que el proceso completo de datos y métricas era reproducible. Se ajustó con 212 clips y se seleccionó el umbral 0,25 por F1 en los 15 clips de validación. El modelo no se incorporó al monitor.

| Evaluación | VP | VN | FP | FN | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train (212) | 114 | 17 | 81 | 0 | 58,46 % | 100 % | 73,79 % |
| Val (15) | 11 | 0 | 4 | 0 | 73,33 % | 100 % | 84,62 % |
| Test (42) | 25 | 2 | 15 | 0 | 62,50 % | 100 % | 76,92 % |

**Interpretación:** en test detectó los 25 clips etiquetados como pelea, pero clasificó erróneamente 15 de 17 clips normales (88,24 % de falsos positivos entre los negativos). Su exactitud equilibrada fue 55,88 %. La recuperación elevada aislada no significa que el modelo sea útil para vigilancia. La función F1 escogió un umbral que favorecía detectar positivos; se rechazó el candidato por exceso de falsas alarmas.

![Figura 3. Matriz de confusión de la referencia.](fase7/figuras/03_matriz_confusion_referencia.svg)

*Figura 3. La referencia tiene 15 falsas alarmas de los 17 negativos evaluados.*

Evidencia: [informe reproducible de la referencia](fase7/evidencias_fase7/referencia_entrenamiento_no_integrar.json).

#### 7. Nuevo candidato temporal R3D-18

Se adoptó [`backend/entrenar_peleas_r3d.py`](fase7/backend/entrenar_peleas_r3d.py). R3D-18 realiza convoluciones tridimensionales sobre cuadros consecutivos para extraer características espaciales y temporales. Se inicia con pesos oficiales preentrenados Kinetics-400; el extractor permanece congelado y se entrena una cabeza binaria ligera de 512 rasgos para el problema pelea/no pelea. No se entrena desde cero ni se ajustan todos los parámetros de la red.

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

La normalización de rasgos se calcula sólo con train. La cabeza ligera trabaja en CPU incluso si la GPU está disponible para extraer rasgos. Se comprobó la carga de pesos del modelo, salida de inferencia `(1, 512)` y una ejecución completa de seis clips y tres épocas en CPU. Se trata de una **prueba de funcionamiento**, no de precisión representativa. Evidencia: [preparación del candidato](fase7/evidencias_fase7/colab_preparacion.json).

#### 8. Incidencias, correcciones y resultados durante la implementación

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

#### 9. Registro de avance del entrenamiento en Colab

El 2 de diciembre de 2026 se inició el cuaderno del responsable en Google Colab. La salida guardada confirma el montaje de Drive, la autorización, descarga de las tres partes, reconstrucción y verificación del dataset. El entorno asignado es CPU. Se procesan 269 clips utilizables (incluye extracción de rasgos para train, val y test; únicamente train ajusta la cabeza).

| Hora local (Perú) | Hito observado |
|---|---|
| 01:08 aprox. | Descarga íntegra confirmada, ejecución en CPU y 70/269 clips procesados (26,02 %). |
| 01:11 | 150/269 clips procesados (55,76 %), según la salida persistida. Sin métricas finales guardadas aún. |
| 01:16 | 269/269 clips procesados (100 %). Pesos de la cabeza, informe e historial confirmados en Drive; métricas de train, val y test completas. |

La cifra representa el avance de extracción de características, no la exactitud del modelo ni el porcentaje total de la Fase 7. La evidencia sanitizada se encuentra en [registro de ejecución Colab](fase7/evidencias_fase7/colab_ejecucion_2026-12-02.json). No se adjuntan credenciales ni los datos privados del cuaderno.

##### 9.1 Resultados completos del candidato R3D-18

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

![Figura 4. Matriz de confusión del candidato en test.](fase7/figuras/04_matriz_confusion_r3d.svg)

*Figura 4. R3D-18 acierta en 21 peleas y 10 clips normales; todavía genera siete falsos positivos y cuatro falsos negativos.*

##### 9.2 Comparación y decisión técnica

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

![Figura 5. Comparación de métricas de ambos modelos.](fase7/figuras/05_comparacion_modelos.svg)

*Figura 5. Comparación directa en el test histórico. Los resultados no demuestran generalización a otras cámaras.*

![Figura 6. Curvas de entrenamiento y validación de R3D-18.](fase7/figuras/06_entrenamiento_r3d.svg)

*Figura 6. La pérdida de train continúa descendiendo, pero la exactitud equilibrada de validación empeora después de su máximo. Se conservó la época 6; seguir entrenando no garantizó mejorar.*

Evidencias: [informe completo](fase7/evidencias_fase7/r3d18_resultado_2026-12-02.json) y [historial por época](fase7/evidencias_fase7/r3d18_historial_2026-12-02.json). Las gráficas SVG son vectoriales, elaboradas a partir de estos JSON con [`backend/generar_figuras_informe.py`](fase7/backend/generar_figuras_informe.py), no capturas de pantalla. Se pueden regenerar con `python backend/generar_figuras_informe.py` (Matplotlib 3.10.8).

#### 10. Evaluación final y criterios de aceptación (pendientes)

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

##### 10.1 Siguientes pasos concretos

1. Congelar este ensayo (pesos, umbral y versión del dataset). No ajustar parámetros a partir de los 42 clips históricos de test.
2. Reunir un segundo lote de videos independientes, con positivos y suficientes negativos difíciles (personas jugando, corriendo, abrazándose, bailando o gesticulando; cámaras con cambios de luz, distancia y movimiento). Registrar procedencia y consentimiento cuando corresponda. Separar por fuente y revisar etiquetas y posibles duplicados.
3. Usar un subconjunto externo que no participe en ajustes para medir el candidato actual. Con los fallos observados en datos de entrenamiento/validación nuevos, enriquecer el dataset y entrenar la siguiente versión en Colab. Comparar sobre test externo fijo, con métricas de ambos tipos de errores.
4. Evaluar el candidato sobre video continuo y cámaras reales: falsas alarmas por hora, omisiones por evento, latencia, FPS y consumo. Acordar umbrales razonables con el equipo; si no se alcanzan, conservar el candidato como experimental.
5. Preparar lotes especializados para detección de armas visibles mediante YOLO26 (anotaciones de cajas), caídas y posibles asaltos (secuencias y etiquetas temporales), y sonidos de disparos (audio con negativos cotidianos). Evaluarlos de manera separada antes de combinar sus señales.
6. Entregar a Fase 8 las versiones aceptadas con pesos, parámetros, condiciones de uso, informes y una opción de volver al modelo anterior.

#### 11. Organización, reproducibilidad y evidencias

La Fase 7 se mantiene en la carpeta `fase7/` y en su rama independiente. Los cambios no se fusionan con `main` ni con las ramas de colaboradores hasta coordinar la integración. No se versionan videos, pesos binarios, tokens ni archivos `.env`. El manifiesto SHA256 permite comprobar la integridad de los archivos versionados.

- [Guía de ejecución en Colab](fase7/README.md) y [cuaderno](fase7/ENTRENAR_COLAB.ipynb).
- [Preparación de videos](fase7/VIDEOS_NUBE_FASE7.md) y [configuración de almacenamiento](fase7/SUPABASE_FASE7.md).
- [Carpeta de evidencias técnicas](fase7/evidencias_fase7): métricas, comprobaciones y registros sanitizados.
- [Manifiesto de integridad](fase7/MANIFIESTO_FASE7_SHA256.json).

**Fuentes técnicas de referencia:** [YOLO26 de Ultralytics](https://docs.ultralytics.com/models/yolo26/), [R3D-18 de Torchvision](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.video.r3d_18.html), [Supabase Storage](https://supabase.com/docs/guides/storage), [Google Colab FAQ](https://research.google.com/colaboratory/faq.html) y [FFmpeg](https://ffmpeg.org/documentation.html).

#### 12. Conclusión provisional

La infraestructura de datos y el procedimiento de preparación y descarga están verificados. El primer clasificador no logró reducir las falsas alarmas y fue descartado para integración. El entrenamiento completo del candidato R3D-18 en Colab CPU concluyó y mejoró la exactitud equilibrada histórica del 55,88 % al 71,41 %, con ocho falsas alarmas menos, a costa de cuatro omisiones. El candidato no cumple aún una validación operativa. El cierre de la fase depende de ampliar y evaluar con datos independientes, comprobar cámaras y cubrir los demás tipos de riesgo del proyecto.

#### 13. Segunda iteración — Ampliación de datos y candidato R3D-18 V2 (02/12/2026)

**Estado:** preparación, infraestructura, prueba funcional, cuaderno y entrenamiento V2 completo en Colab CPU; resultados en la sección 14. Se conserva el ensayo
V1 sin sobrescribir archivos. El modelo YOLO26 del monitor sigue separado;
la nueva cabeza aborda agresión física por secuencia, no detección de armas.

##### 13.1. Procedencia y estrategia de particionado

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

![Figura 7. Particiones por corpus.](fase7/figuras/07_airtlab_particiones.svg)

*Figura 7. Los dos conjuntos test se reportan por separado; las cámaras de una
misma escena no cruzan particiones.*

La selección exacta está en [airtlab_escenas.json](fase7/evidencias_fase7/airtlab_escenas.json);
el catálogo completo con archivos, procedencia, parámetros y hashes SHA256 se
conserva en el almacenamiento privado. El script de selección y compresión
es [preparar_airtlab_v2.py](fase7/backend/preparar_airtlab_v2.py).

##### 13.2. Compresión adaptada y pruebas de calidad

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

![Figura 8. Compresión AIRTLab.](fase7/figuras/08_airtlab_compresion.svg)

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

##### 13.3. Supabase y control de acceso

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

Evidencias: [preparación y almacenamiento](fase7/evidencias_fase7/airtlab_preparacion.json),
[control de compresión](fase7/evidencias_fase7/airtlab_comparacion_compresion.json),
[configuración fijada](fase7/supabase/dataset_config_airtlab.json).

##### 13.4. Diseño del segundo ensayo

El cuaderno [ENTRENAR_COLAB_V2.ipynb](fase7/ENTRENAR_COLAB_V2.ipynb) comprueba los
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

#### 14. Resultados reales de la segunda iteración (02/12/2026)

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

![Figura 9. Comparación de métricas por corpus y modelo.](fase7/figuras/09_r3d_v2_metricas.svg)

![Figura 10. Evolución de errores de ambos modelos.](fase7/figuras/10_r3d_v2_errores.svg)

![Figura 11. Historial de entrenamiento V2.](fase7/figuras/11_r3d_v2_historial.svg)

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
[informe](fase7/evidencias_fase7/r3d18_v2_resultado_2026-12-02.json),
[historial](fase7/evidencias_fase7/r3d18_v2_historial_2026-12-02.json) y
[predicciones](fase7/evidencias_fase7/r3d18_v2_predicciones_2026-12-02.json).

#### 15. Alcance principal corregido y plan de evaluación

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

##### 15.1. Adquisición de datos prioritaria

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

##### 15.2. Orden de trabajo y entregables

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

#### 16. Expansión a seguridad integral: primer lote de caídas y armas (02/12/2026)

Se mantiene la Fase 7 en la rama independiente; el objetivo no es sólo identificar peleas. El nuevo trabajo se divide en señales complementarias: presencia de arma de fuego, acciones de riesgo, caída/desplome, permanencia en zonas configuradas y sonidos de posible disparo. La cobertura de un asalto completo, una emergencia médica real o un accidente de un menor requiere evidencia específica adicional; no se atribuye a estos primeros pilotos.

##### 16.1. Caídas y actividades cotidianas: GMDCSA24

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

![Figura 12. Compresión de GMDCSA24](fase7/figuras/12_gmdcsa_compresion.svg)

El paquete íntegro mide 164 078 995 bytes. La primera carga falló con HTTP 413 (límite de transferencia de 100 MiB); se dividió en dos objetos de 85 000 000 y 79 078 995 bytes en Drive privado. Cada parte y el paquete reconstruido tienen SHA256 fijado. Se verificaron la reconstrucción local, extracción segura, manifiesto, hashes por clip y reutilización de caché. No se necesita otro proyecto Supabase ni exponer los datos; los 530 videos de agresión física anteriores permanecen en Supabase.

##### 16.2. Armas visibles: muestra sintética CCTV

Fuente: [Simuletic, Hegardt, 2026](https://doi.org/10.5281/zenodo.23484059), CC BY-NC 4.0, restringida a uso académico/no comercial sin permiso adicional. El archivo original (23 251 881 bytes) coincide con el MD5 publicado. Consta de 60 imágenes sintéticas con cajas YOLO y COCO, no de delitos reales. Se preservaron todos los JPEG sin reducir detalle. Se remapearon las cuatro categorías de arma larga/corta a una sola clase, `arma_de_fuego_visible`; las cajas de personas no son objetivos de ese detector. Quedan 45 cajas de arma y 15 negativos difíciles (objetos de apariencia similar). Se preserva la prueba oficial de 12 imágenes, se subdivide el train oficial por clase en 36 train y 12 val. Se verifican cajas normalizadas, etiquetas e imágenes duplicadas exactas; no hay garantía de independencia del generador sintético.

| Partición | Con arma | Sin arma | Total |
|---|---:|---:|---:|
| Entrenamiento | 28 | 8 | 36 |
| Validación | 8 | 4 | 12 |
| Prueba | 9 | 3 | 12 |

![Figura 13. Particiones de ambos pilotos](fase7/figuras/13_integral_particiones.svg)

Los datos de ambas tareas están en Drive privado, no en Git. Para la ampliación con videos reales anotados se identificó [Ruiz-Santaquiteria et al., dataset UCLM](https://doi.org/10.17632/bbzpxhd22j.2), con videos y cajas COCO. El archivo fuente de 2,25 GB no se incorporó en este paso; requiere selección y revisión de derechos (CC BY-NC 3.0) antes de subirlo o utilizarlo comercialmente.

##### 16.3. Metodología de los nuevos candidatos

- **Caída:** YOLO26n-pose preentrenado como extractor de 24 fotogramas por clip. Se registra continuidad espacial de una persona, orientación del torso, razón de aspecto de caja, descenso del centro, amplitud y visibilidad. Se entrenará una regresión logística sobre 30 rasgos temporales; normalización sólo con train. El umbral se elige en val priorizando recall mínimo de 87,5 % como objetivo experimental, no garantía clínica. Clips sin pose suficiente se contabilizan como ausencia de alarma, con cobertura explícita. Los pesos y rasgos se guardarán en Drive.
- **Arma:** ajuste fino de YOLO26n para cajas de arma de fuego visible. 15 épocas iniciales, tamaño de entrada 640, CPU o GPU. Se informará mAP50, mAP50-95 y matriz de alarmas por imagen a confianza prefijada 0,25. La métrica sobre 12 imágenes sintéticas no implica rendimiento operativo.
- **Riesgos domésticos:** prototipo aislado de zona poligonal normalizada con permanencia, confianza y supresión de repetición mediante identificador efímero. No estima edad, identidad ni peligro intrínseco del lugar. Requiere configuración por cámara y pruebas autorizadas.

Se aprobaron 11 pruebas unitarias nuevas sobre cálculo, omisiones, elección de umbral, geometría, persistencia y etiquetas inválidas. La preparación real de archivos y caché se probó por separado. El entorno local no tiene PyTorch/Ultralytics instalado; el entrenamiento neuronal completo aún debe ejecutarse en el Colab existente. No hay resultados inventados ni modelos nuevos habilitados en el monitor.

Evidencias: [manifiesto GMDCSA](fase7/evidencias_fase7/gmdcsa_manifest.json), [manifiesto armas](fase7/evidencias_fase7/armas_sinteticas_manifest.json) y [resumen](fase7/evidencias_fase7/seguridad_integral_preparacion.json). En Supabase se registró R3D-18 V2 con estado `rejected` debido al recall histórico de 44 %. Los dos candidatos de agresión física quedan conservados para comparación.

##### 16.4. Audio de vigilancia: SESA (primer resultado medido)

Fuente: [Tito Spadini, Sound Events for Surveillance Applications](https://doi.org/10.5281/zenodo.3519845), licencia declarada CC BY 4.0, sonidos obtenidos de Freesound. El archivo de 26 250 256 bytes coincide con MD5 publicado y se conserva intacto (sin recompresión con pérdida). No se dispone de atribuciones individualizadas ni identificadores de la grabación original; se conserva la atribución del dataset y los datos se destinan al piloto académico privado.

Los 585 clips PCM mono de 16 kHz se procesaron correctamente, sin duplicados exactos de PCM. Se mantuvo el test original (105); se subdividió el train de 480 por clase (384 train, 96 val). Se extrajeron rasgos STFT en 24 bandas, percentiles temporales de energía, y cruces por cero; se ajustó una regresión logística con escalado a partir de train. El umbral 0,60 se escogió exclusivamente en val. El entrenamiento local efectivo en CPU tardó 3,19 s; reproducción disponible en la misma ejecución Colab.

| Partición | VP | VN | FP | FN | Precisión | Recall | Exactitud equilibrada |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 64 | 317 | 3 | 0 | 95,52 % | 100,00 % | 99,53 % |
| Val | 14 | 79 | 1 | 2 | 93,33 % | 87,50 % | 93,13 % |
| Test | 19 | 83 | 1 | 2 | 95,00 % | 90,48 % | 94,64 % |

En test, 0/39 explosiones, 0/16 sirenas y 1/29 audios casuales activaron alarma. El F1 es 92,68 %. Estas cifras son por clip, no por hora; el corpus no separa por grabación original conocida. No se afirma sensibilidad en hogares o cámaras reales. La clasificación acústica indica sonido compatible con disparo, no prueba del evento. Se mantiene como candidato experimental y requiere evaluación nueva antes de una eventual integración.

![Figura 14. Matriz de confusión del piloto acústico](fase7/figuras/14_audio_matriz.svg)

[Informe medido](fase7/evidencias_fase7/sesa_resultado.json) y [predicciones](fase7/evidencias_fase7/sesa_predicciones.json). El mismo Colab puede ejecutar audio, caída y armas en orden, guardar cada resultado en carpeta nueva y conservar caché; no necesita repetir V1/V2.

#### 17. Resultados de la ejecución integral en Colab (02/12/2026)

Se comprobó la ejecución real de las tres etapas en el mismo cuaderno. Inicio a las 08:06:15 y cierre de estado a las 08:21:33 (hora peruana, UTC−05), aproximadamente 15 min 19 s de tiempo de pared. El archivo de estado confirma audio, caídas y armas terminadas. Los artefactos se preservaron en la carpeta privada de Drive `resultados_seguridad_integral/20261202_130615_126292`. Se extrajeron informes originales, predicciones y curva CSV y se recalcularon las matrices a partir de predicciones individuales, con coincidencia exacta.

| Prueba | N | VP | VN | FP | FN | Precisión | Sensibilidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Audio SESA | 105 | 19 | 83 | 1 | 2 | 95,00 % | 90,48 % | 92,68 % |
| Caída visible GMDCSA24 | 16 | 6 | 7 | 1 | 2 | 85,71 % | 75,00 % | 80,00 % |
| Armas visibles sintéticas | 12 | 2 | 3 | 0 | 7 | 100,00 % | 22,22 % | 36,36 % |

![Figura 15. Precisión y sensibilidad por piloto](fase7/figuras/15_integral_colab_metricas.svg)

![Figura 16. Positivos detectados y errores por módulo](fase7/figuras/16_integral_colab_errores.svg)

##### 17.1 Audio

La reproducción en Colab tardó 10,97 s (NumPy 2.4.6, SciPy 1.16.3, sklearn 1.6.1). Repitió las cuatro cifras del test local y el umbral 0,60. No es una segunda prueba independiente; persiste la necesidad de audio continuo, nueva procedencia, ruidos de contexto y evaluación por hora.

##### 17.2 Caídas

YOLO26n-pose más regresión logística se ejecutó en CPU (304,75 s). Torch 2.14.1+cpu, Ultralytics 8.4.225 y sklearn 1.6.1. Se eligió umbral 0,225 solo con validación. Recall de validación de 75 %: no alcanzó el objetivo preestablecido de 87,5 %. Resultado de test: exactitud equilibrada 81,25 %, especificidad 87,5 %. Cinco clips de 64 no tuvieron pose suficiente (dos train, dos val y uno test), contabilizados sin alarma. Los dos positivos sin pose suficiente de val limitan el recall máximo a 6/8 para ese extractor y regla de cobertura; bajar umbral no subsana datos de pose ausentes. Se necesita mejorar cobertura, añadir participantes y escenarios independientes; no ajustar sobre test ya inspeccionado ni inferir infarto, muerte o seguridad de menores.

##### 17.3 Armas

YOLO26n ajustado durante 15 épocas en CPU (567,07 s del programa), Ultralytics 8.4.225. Test de cajas mAP50 = 26,61 % y mAP50-95 = 11,74 %. La alarma por imagen evaluada a confianza 0,25 detectó 2/9 positivos y omitió siete. El 100 % de precisión resulta de únicamente dos alarmas y no compensa la baja sensibilidad. En las tres imágenes negativas del test no hubo alarmas, muestra insuficiente para medir falsos positivos en operación.

![Figura 17. Curva de validación de YOLO26](fase7/figuras/17_yolo26_armas_validacion.svg)

La escasez y el dominio sintético, las 15 épocas y objetos pequeños limitan la evidencia; no puede atribuirse cada fallo a una sola causa. El siguiente paso es ampliar con videos reales anotados, separar por origen/escena, conservar resolución de objetos pequeños y seleccionar umbral con validación antes de evaluar un test externo nuevo. La prueba sintética ya observada no será utilizada para ajuste.

##### 17.4 Decisión y trazabilidad

Los tres modelos quedan experimentales, sin activar en el monitor ni fusionar en Fase 8. El de armas sintético se descarta como candidato de integración; el de caídas tampoco supera su criterio de validación. El acústico es prometedor como clasificación de clips, no como sistema de alarma continua. El entrenamiento exitoso no equivale a detección fiable de asaltos, accidentes o emergencias clínicas.

Evidencias: [estado](fase7/evidencias_fase7/integral_colab_estado.json), [audio](fase7/evidencias_fase7/integral_colab_informe_audio.json), [caídas](fase7/evidencias_fase7/integral_colab_informe_caidas.json), [armas](fase7/evidencias_fase7/integral_colab_informe_armas.json), [curva YOLO26](fase7/evidencias_fase7/integral_colab_armas_results.csv) y predicciones individuales `integral_colab_predicciones_*.json`. Los pesos se conservan únicamente en Drive privado.

#### 18. Siguiente candidato de armas: grabaciones académicas anotadas UCLM

A raíz de la baja sensibilidad de 22,22 % del piloto sintético, se preparó un nuevo conjunto a partir de Ruiz-Santaquiteria et al. (2024), [artículo](https://doi.org/10.1016/j.dib.2024.110030) y [dataset v2](https://doi.org/10.17632/bbzpxhd22j.2). Las grabaciones son acciones actuadas de personas, no incidentes delictivos reales. El metadato de anotaciones indica CC BY-NC 3.0; uso académico no comercial. No se subieron las imágenes a GitHub.

Se leyó el directorio central del ZIP remoto de 2 248 654 752 bytes usando peticiones HTTP Range; no se descargó el ZIP completo. Se eligieron 68 grabaciones con diversidad de acciones mediante orden determinista y separación por persona (V1–V4 según el artículo). Se excluyó un video positivo sin anotación; las clases No_Gun no requieren fichero de cajas. En el primer intento, muchas redirecciones Mendeley devolvieron JSON de error en lugar de fragmentos binarios; se recuperó usando el destino S3 oficial de la redirección y se verificaron tamaño y CRC de cada miembro. Las 68 grabaciones finalmente estuvieron completas.

La muestra fuente (490 144 320 bytes de video y etiquetas sin comprimir como miembros ZIP) se convirtió en 272 cuadros JPEG de calidad alta, cuatro por grabación. Se preservaron las resoluciones fuente (212 cuadros 1920×1080 y 60 cuadros 640×480), se verificó correspondencia de ID de cuadro COCO con el número de cuadros del video y se eligieron únicamente cuadros anotados cuando la clase era positiva. Se transformaron las cajas xywh a coordenadas YOLO normalizadas, y las escenas sin arma recibieron etiquetas vacías. Se comprobaron hashes, cajas dentro del cuadro, ausencia de duplicados exactos y ausencia de sujetos/grabaciones compartidos entre particiones; revisión visual de una muestra. 168 cajas positivas. El paquete de imágenes y manifiesto mide 41 326 923 bytes y se depositó en Drive privado. Esto es muestreo de cuadros, no compresión conservando todo el contenido temporal.

| Partición | Sujetos | Videos | Pistola (cuadros) | Arma larga (cuadros) | Sin arma (cuadros) | Total |
|---|---|---:|---:|---:|---:|---:|
| train | V1 | 30 | 40 | 40 | 40 | 120 |
| val | V3 | 12 | 0 | 24 | 24 | 48 |
| test | V2 y V4 | 26 | 24 | 40 | 40 | 104 |
| Total | 4 | 68 | 64 | 104 | 104 | 272 |

![Figura 18. Particiones UCLM](fase7/figuras/18_uclm_particiones.svg)

Limitaciones importantes: no hay pistolas de V3/V4 en el corpus; reservar V2 para prueba deja validación sin pistolas y entrenamiento de una persona. El test no es totalmente independiente del lugar/cámara; todos los clips del lote tienen etiqueta de luminosidad HB. Se requiere más diversidad y negativos reales de trabajo y hogar antes de integrar.

Se preparó un entrenamiento independiente desde YOLO26n preentrenado, 15 épocas CPU o 20 GPU, tamaño de entrada 640, selección de pesos por validación y calibración de alarma exclusivamente en val (se maximiza especificidad sujeto a sensibilidad de 87,5 % si alcanzable). Se evaluarán mAP50 y mAP50-95 de cajas, matrices por cuadro y por grabación muestreada, y desglose por sujeto/categoría. El test sintético previo no se reutiliza para seleccionar parámetros. No existe todavía resultado medido de este candidato; se debe ejecutar en Colab. No se confunde presencia de arma con asalto ni se estima rendimiento en video continuo.

Evidencias: [selección fija](fase7/evidencias_fase7/uclm_seleccion.json), [manifiesto](fase7/evidencias_fase7/uclm_manifest_armas.json), [resumen de preparación](fase7/evidencias_fase7/uclm_preparacion.json). Código de descarga por rangos, preparación y entrenamiento en backend. Se verificaron funciones de transformación de cajas, métricas, calibración y la integridad de los 272 archivos; los pesos nuevos aún no existen.

#### 19. Resultados del candidato UCLM (02/12/2026)

El segundo piloto de armas terminó en Colab CPU (15 épocas, 1753,94 s, 29 min 14 s). Se recuperaron informes originales, calibración, predicciones y CSV de la carpeta privada `resultados_armas_reales/20261202_134124_307035`. Las métricas se recalcularon desde las predicciones y coincidieron exactamente. La calibración se hizo exclusivamente en val con umbral 0,05: el requisito de recall 87,5 % no se alcanzó (45,83 %).

| Partición/unidad | N | VP | VN | FP | FN | Precisión | Recall | Especificidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Val cuadros | 48 | 11 | 20 | 4 | 13 | 73,33 % | 45,83 % | 83,33 % | 56,41 % |
| Test cuadros | 104 | 37 | 32 | 8 | 27 | 82,22 % | 57,81 % | 80,00 % | 67,89 % |
| Test grabación muestreada | 26 | 15 | 3 | 7 | 1 | 68,18 % | 93,75 % | 30,00 % | 78,95 % |

![Figura 19. Detecciones y errores UCLM](fase7/figuras/19_uclm_colab_errores.svg)

La alarma agrupada por máximo de cuatro cuadros mejora sensibilidad, a costa de 7/10 grabaciones negativas con alarma; no mide video continuo. El test de cajas alcanzó mAP50 23,19 % y mAP50-95 7,73 %. No cabe interpretar el aumento de recall por cuadro (57,81 % frente a 22,22 % del piloto sintético) como una mejora controlada: difieren datos, sujetos, umbral y tamaños de prueba.

Por categoría: 14/24 cuadros positivos de pistola, 23/40 de arma larga, 8/40 negativos activados. Por sujeto: V2 33/48 positivos (68,75 %); V4 4/16 (25 %). No es posible separar el efecto del participante de las diferencias de escena/categoría con estas muestras.

![Figura 20. Sensibilidad por sujeto](fase7/figuras/20_uclm_colab_sujetos.svg)

![Figura 21. Curva de validación de cajas UCLM](fase7/figuras/21_uclm_colab_validacion.svg)

**Decisión:** candidato experimental no integrar; no satisface criterio de validación. Se preserva en Drive y no se reajusta con el test consultado. Se prioriza mejorar cobertura temporal de caídas con nuevos participantes y escenarios. Las métricas no prueban detección fiable de delitos, lesiones ni emergencias médicas.

Evidencias: [informe](fase7/evidencias_fase7/uclm_colab_informe.json), [calibración](fase7/evidencias_fase7/uclm_colab_calibracion.json), [predicciones](fase7/evidencias_fase7/uclm_colab_predicciones.json), [CSV](fase7/evidencias_fase7/uclm_colab_results.csv).

#### 20. Segundo candidato de caídas: CAUCAFall v5 y respaldo geométrico

Fuente: Eraso, Muñoz, Muñoz y Pinto (2025), [CAUCAFall v5](https://doi.org/10.17632/7w7fccy7ky.5), licencia CC BY 4.0 declarada en los metadatos oficiales. Son caídas simuladas y actividades cotidianas, no emergencias clínicas. Incluye variación de iluminación, oclusiones, escenarios y participantes; no demuestra rendimiento ante accidentes infantiles.

Se consultaron las carpetas públicas de Mendeley y se seleccionaron únicamente los 100 videos AVI, evitando descargar las imágenes PNG y sus etiquetas redundantes para esta tarea por clip. Las diez carpetas de actividad por sujeto incluyen cinco caídas (hacia delante, atrás, izquierda, derecha y desde sentado) y cinco actividades normales (caminar, saltar, recoger un objeto, sentarse y arrodillarse). Cada video se descargó con tamaño y SHA256 declarado; tres descargas lentas se recuperaron por el destino oficial de su redirección. Se verificaron los cien archivos finales y no hay duplicados exactos.

| Partición | Participantes | Caída | Actividad normal | Total |
|---|---|---:|---:|---:|
| Train | S01–S06 | 30 | 30 | 60 |
| Val | S07–S08 | 10 | 10 | 20 |
| Test | S09–S10 | 10 | 10 | 20 |

![Figura 22. Particiones por participante CAUCAFall](fase7/figuras/22_cauca_particiones.svg)

La compresión H.264 CRF 20 se aceptó para los 100 archivos: resolución 720×480, 20 FPS, número de cuadros y duración preservados; se verificaron decodificación y SSIM a resolución original (mínimo 0,993674). 135 044 978 bytes originales se redujeron a 76 133 016 bytes de videos (43,62 % de ahorro), paquete ZIP 76 253 431 bytes. No se recortaron los clips. Se reconstruyó y verificó el ZIP completo, con hashes por clip y partición por participante. El paquete se deposita en Drive privado.

![Figura 23. Compresión CAUCAFall](fase7/figuras/23_cauca_compresion.svg)

**Extractor V2.** YOLO26n-pose congelado, 32 muestras uniformes por clip; se conserva la asociación espacial de la caja incluso cuando faltan hombros/caderas. Admite reasociación al perder tres muestras; puede asociar otra persona y no representa identidad. Se extraen 40 rasgos de trayectoria (centro, altura, ancho/altura, borde inferior y ancho), orientación del torso disponible y coberturas. Los cambios se normalizan por el intervalo de muestras observadas. Cuando faltan puntos, se mantiene la geometría de la caja sin inventar pose; la cobertura del torso se informa. Se requieren 16 de 32 cajas válidas, de lo contrario el clip se contabiliza sin alarma, no como situación segura.

Se comparan regresión logística (normalización solo train) y bosque aleatorio acotado, con semilla 2026. Se seleccionan candidato y umbral exclusivamente en validación, priorizando recall mínimo de 87,5 % cuando es alcanzable y exactitud equilibrada. El umbral se fija y se guarda antes de calcular test. Se informa sensibilidad, especificidad, precisión, F1, cobertura, desglose por sujeto y actividad. Se guardan caché resumida por clip y pesos en nueva carpeta privada. No se reusan los tests ya consultados de GMDCSA ni se afirma mejora directa entre corpus distintos.

Pasaron seis pruebas unitarias de respaldo por caja, ausencia de pose, cobertura, selección/reasociación y contabilización de omisiones. Se verificó el ZIP con el mismo validador que usará Colab. El entrenamiento neuronal y métricas aún están pendientes; no se inventan resultados. No se activa en el monitor ni se estima latencia por evento.

Evidencias: [selección](fase7/evidencias_fase7/cauca_seleccion.json), [manifiesto](fase7/evidencias_fase7/cauca_manifest.json), [resumen](fase7/evidencias_fase7/cauca_preparacion.json). [Continuación Colab](fase7/CONTINUAR_COLAB.md).

##### 20.1. Recuperación ante reinicio del entorno Colab

El primer intento notificó `ModuleNotFoundError: No module named 'ultralytics'` antes de iniciar la extracción. Se corrigió la celda de continuación para instalar Ultralytics 8.4.225, scikit-learn y joblib con el mismo intérprete Python antes de lanzar el proceso. Los paquetes de datos y código verificados se mantienen; la nueva ejecución y sus métricas siguen pendientes. A partir de esta actualización, la rama de trabajo es `Joel/fase7-entrenamiento`.

#### 21. Resultados CAUCAFall V2 en Colab (02/12/2026)

La instalación de Ultralytics tras el reinicio resolvió el error anterior. La ejecución terminó en GPU (dispositivo CUDA 0, PyTorch 2.14.1+cu130, Ultralytics 8.4.225, scikit-learn 1.6.1), en 75,31 s. Se recuperaron informe, selección en validación y predicciones originales de la carpeta privada `resultados_caidas_cauca/20261202_201939_206285`. Se recalcularon las métricas de las tres particiones a partir de las 100 predicciones individuales; coincidencia exacta.

##### 21.1 Selección de candidato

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

![Figura 24. Matriz CAUCAFall en test](fase7/figuras/24_cauca_colab_matriz.svg)

##### 21.2 Error por actividad y cobertura

Los dos participantes de test tuvieron 4/5 caídas detectadas. Las dos omisiones corresponden a caída hacia delante (S09 y S10), no a falta de cobertura mínima. Se detectaron 2/2 caídas hacia atrás, izquierda, derecha y desde sentado, respectivamente. Ninguna actividad normal activó alarma (10 clips). Dos ejemplos por actividad no permiten generalizar por tipo de caída.

![Figura 25. Sensibilidad por tipo de caída](fase7/figuras/25_cauca_colab_actividad.svg)

| Partición | Cobertura media caja | Cobertura media torso | Clips sin cobertura mínima |
|---|---:|---:|---:|
| Train | 94,17 % | 93,44 % | 0/60 |
| Val | 91,41 % | 90,63 % | 0/20 |
| Test | 93,28 % | 92,19 % | 0/20 |

![Figura 26. Cobertura de señales](fase7/figuras/26_cauca_colab_cobertura.svg)

El respaldo geométrico permitió producir 100/100 vectores válidos en este corpus. No cabe afirmar que sea una mejora controlada frente a GMDCSA (corpus y participantes distintos). Precisión de 100 % representa solo ocho alarmas verdaderas y diez negativos sin falsa alarma, no garantía operativa.

**Decisión:** candidato experimental, cumple la meta de validación por clip, pero no supera 80 % de sensibilidad en prueba. Mantener pesos en Drive y no activar en Fase 8. Siguiente hito: evaluar en videos continuos con anotaciones temporales y nuevas personas/escenarios, incluyendo caídas hacia delante y actividades confundibles; medir omisiones, alarmas falsas por hora y latencia. No diagnostica infartos, lesiones o incidentes infantiles.

Evidencias: [informe](fase7/evidencias_fase7/cauca_colab_informe.json), [selección](fase7/evidencias_fase7/cauca_colab_seleccion_validacion.json), [predicciones](fase7/evidencias_fase7/cauca_colab_predicciones.json).

#### 22. Evaluación de cierre y preparación de Fase 8 (02/12/2026)

Se congelan los candidatos existentes, sin reentrenar ni seleccionar umbrales sobre las pruebas consultadas. El objetivo es diagnosticar el cambio de comportamiento al pasar de clips/cuadros individuales a ventanas o grabaciones completas. No se trata de validación independiente ni de vigilancia operativa.

##### 22.1 Audio: repetición temporal de SESA

El umbral 0,60 y el artefacto original no cambian. Ventanas de 4 s con paso de 1 s, disparo de alarma por clip si alguna ventana supera el umbral y agrupación de señales consecutivas. Comparación con los 105 clips test ya consultados:

| Método | VP | FN | FP | VN | Recall | Precisión | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Clip completo (Colab) | 19 | 2 | 1 | 83 | 90,48 % | 95 % | 92,68 % |
| Ventanas (diagnóstico local) | 19 | 2 | 5 | 79 | 90,48 % | 79,17 % | 84,44 % |

![Figura 27. Audio por ventana](fase7/figuras/27_audio_replay.svg)

La repetición local usó scikit-learn 1.8 y generó advertencia de compatibilidad con el artefacto entrenado en 1.6.1. Por ello se reprodujo en Colab con versión fijada (véase sección 23). Los cinco episodios falsos se observaron en 660,50 s de clips negativos; su extrapolación aritmética (27,25 episodios/hora) no equivale a una medición sobre una hora continua. No hay etiqueta de instante exacto del evento. Se descarta activación automática. Evidencias: [métricas](fase7/evidencias_fase7/audio_replay_local.json), [predicciones](fase7/evidencias_fase7/audio_replay_local_predicciones.json).

##### 22.2 Armas: grabaciones completas del test UCLM

Se recuperaron las 26 grabaciones del test ya consultado de UCLM, verificando las huellas originales frente al manifiesto anterior: 16 positivas, 10 negativas. Se conservan anotaciones por cuadro (24 intervalos consecutivos de visibilidad), resolución, FPS, duración y número de fotogramas. Los archivos siguen sujetos a CC BY-NC 3.0 y se guardan en Drive privado para el uso académico no comercial.

![Figura 28. Compresión UCLM completa](fase7/figuras/28_uclm_continuo_compresion.svg)

231 744 819 bytes originales → 180 782 457 bytes de video H.264 (21,99 % de ahorro; SSIM mínimo 0,991084). ZIP con manifiesto/anotaciones: 182 563 007 bytes, dividido en dos partes verificadas SHA256. Exposición negativa total: 89,06 s; positiva: 156,08 s. La evaluación fijada toma cinco muestras/s y umbral 0,05 ya existente, compara alarma de una muestra frente a una regla diagnóstica fija de dos muestras consecutivas. Reporta resultados por muestra, grabación, intervalos anotados, retraso respecto a visibilidad y episodios falsos; no considera cuadros sin anotación de un video positivo como negativos confirmados. La corta exposición negativa impide deducir una tasa real de vigilancia. Resultados de inferencia en sección 23.

Evidencias: [manifiesto](fase7/evidencias_fase7/uclm_continuo_manifest.json), [configuración y huellas](fase7/evidencias_fase7/uclm_continuo_config.json).

##### 22.3 Caídas: repetición y transferencia

Con el candidato de CAUCAFall V2 congelado a 0,90, se evalúan ventanas de 6 s, paso de 2 s, sobre los 20 clips test de CAUCAFall y 64 clips de GMDCSA ya consultados (corpus distinto no usado para ajustar este candidato). No son una nueva prueba ciega. Se comparan clip completo y ventanas; se registra cobertura y se conservan omisiones, incluida falta de cobertura. No hay etiquetado temporal exacto de caídas para calcular latencia. El servidor de UR Fall devolvió descargas incompletas durante los intentos; no se usaron datos parciales. Resultados en sección 23.

##### 22.4 Correlación y revisión humana

Se implementó un correlador temporal de señales por cámara, con coincidencia en 5 s y supresión de repetición de 10 s. Arma visible, sonido compatible con disparo o agresión pueden originar una solicitud de revisión de posible incidente violento; caída + zona configurada puede originar revisión de posible caída en zona. No atribuye identidad, edad, delito, intención, diagnóstico ni lesión; ni fusiona scores de modelos como probabilidades. La ausencia de cobertura se reporta explícitamente. No se envían alertas reales ni se modifica el monitor actual.

Pasaron 12 pruebas del correlador y 10 del evaluador de cierre. La ejecución del escenario sintético guardó 9 eventos de revisión; es una prueba funcional, no desempeño del detector. [Entrada sintética](fase7/evidencias_fase7/correlacion_escenario_sintetico.jsonl), [salida](fase7/evidencias_fase7/correlacion_eventos_sinteticos.jsonl), [contrato de Fase 8](fase7/CONTRATO_INTEGRACION_FASE8.md).

##### 22.5 Estado del cierre

Los pesos experimentales anteriores se conservan. El paquete de evaluación y las dos partes UCLM están en Drive privado. Ejecutar la última celda de [CONTINUAR_COLAB.md](fase7/CONTINUAR_COLAB.md); los resultados se guardan por ejecución en `resultados_cierre_fase7/`. El informe llegó y se verificó; véase la sección 23. El cierre académico del prototipo no acredita un producto de seguridad: faltan nuevos corpus autorizados, anotaciones específicas de asaltos y accidentes domésticos, cámaras objetivo y exposición normal prolongada. Las señales visibles no diagnostican infarto ni prueban robo, muerte o lesión.

#### 23. Resultados finales y decisión de cierre (02/12/2026)

La última ejecución finalizó en GPU CUDA 0, con 105 clips de audio, 84 clips de caídas y 26 grabaciones de armas (215 archivos; todos procesados). Tiempo sumado de etapas: 238,04 s (audio 13,79; caídas 116,09; armas 108,15). El directorio privado de salida es `resultados_cierre_fase7/20261202_204841_363793/` (15:48:41 de Perú al inicio). Se recuperaron informe y tres exportaciones de predicciones, se resguardaron sus huellas SHA256 y se recalcularon las métricas, alarmas, cobertura e intervalos: coincidencia con el informe. No es una nueva inferencia independiente.

##### 23.1 Audio por ventanas

Se reproducen exactamente los resultados locales: VP 19, FN 2, FP 5, VN 79; sensibilidad 90,48 %, precisión 79,17 %, especificidad 94,05 %, F1 84,44 %. Los cinco falsos positivos corresponden a cuatro clips casuales y una sirena (ninguna explosión). En la evaluación previa por clip, FP=1 y F1=92,68 %. Por ventanas se conserva sensibilidad pero empeora precisión. La exposición negativa fue de 660,50 s y cinco episodios falsos; extrapolación matemática de 27,25/h, no medición de una hora real. No activar automáticamente.

##### 23.2 Caídas: prueba temporal y transferencia

| Corpus y método | VP | FP | VN | FN | Recall | Precisión | Especificidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CAUCAFall, clip | 8 | 0 | 10 | 2 | 80 % | 100 % | 100 % | 88,89 % |
| CAUCAFall, ventanas | 9 | 2 | 8 | 1 | 90 % | 81,82 % | 80 % | 85,71 % |
| GMDCSA, clip | 26 | 3 | 29 | 6 | 81,25 % | 89,66 % | 90,63 % | 85,25 % |
| GMDCSA, ventanas | 26 | 5 | 27 | 6 | 81,25 % | 83,87 % | 84,38 % | 82,54 % |

![Figura 29. Sensibilidad y especificidad de caída en dos corpus](fase7/figuras/29_caidas_cierre_metricas.svg)

La repetición del clip CAUCAFall coincide con el ensayo original. Se recuperó una de las dos caídas hacia delante con ventanas; los dos FP restantes son arrodillarse y recoger un objeto. La exactitud equilibrada cae del 90 al 85 %. En GMDCSA, las ventanas no mejoran sensibilidad y añaden dos FP; dos ventanas sin cobertura, ningún clip completo sin cobertura. La transferencia es diagnóstica, ya se consultó ese corpus.

![Figura 30. Actividades que provocan alarmas en CAUCAFall](fase7/figuras/30_caidas_cierre_actividad.svg)

Hubo 3 episodios falsos en 118,95 s negativos CAUCAFall y 5 en 298,48 s GMDCSA; extrapolaciones de 90,79/h y 60,31/h, respectivamente, con clips breves (no tasas operativas). No se dispone de instante exacto de caída. Resultados experimentales.

##### 23.3 Armas: prueba sobre grabaciones completas

| Método | VP | FP | VN | FN | Recall | Especificidad | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Una muestra, por muestra | 370 | 172 | 276 | 123 | 75,05 % | 61,61 % | 71,50 % |
| Dos consecutivas, por muestra | 323 | 130 | 318 | 170 | 65,52 % | 70,98 % | 68,29 % |
| Una muestra, por grabación | 16 | 10 | 0 | 0 | 100 % | 0 % | 76,19 % |
| Dos consecutivas, por grabación | 16 | 9 | 1 | 0 | 100 % | 10 % | 78,05 % |

![Figura 31. Alarmas por grabación e intervalos](fase7/figuras/31_armas_cierre_grabaciones.svg)

![Figura 32. Desempeño por muestra](fase7/figuras/32_armas_cierre_muestras.svg)

Las 941 muestras elegibles comprenden 493 cuadros anotados con arma visible y 448 muestras de grabaciones negativas. Cuadros no anotados de grabaciones positivas no se consideran negativos. La coincidencia localizada es **temporal** con la visibilidad anotada; no demuestra superposición espacial de cajas (IoU). Las dos reglas alertan dentro de intervalos en todas las 16 grabaciones positivas, pero la primera también alerta en todas las 10 negativas y la persistencia en 9. La segunda reduce episodios falsos de 42 a 25 en apenas 89,06 s negativos y reduce intervalos visibles detectados de 24/24 a 21/24. El retraso mediano del primer muestreo con alarma en los intervalos detectados es 0,10/0,20 s, respectivamente; no equivale a latencia extremo a extremo. Umbral 0,05 congelado, sin recalibración en este test. No se acepta para integración real.

##### 23.4 Conclusión final de Fase 7

Se cierra el trabajo académico de preparación, entrenamiento, diagnóstico y documentación. Se mantienen todos los pesos como candidatos experimentales; el monitor actual está intacto. El resultado evidencia que los ensayos por clip no bastan para una aplicación de seguridad: repetir ventanas aumenta falsos positivos y una tasa de detección alta con alarmas indiscriminadas no es un resultado aceptable. En Fase 8 puede probarse el contrato de revisión con datos simulados u observación controlada, no activar alertas reales ni fusionar automáticamente con main. Continúan pendientes de investigación los asaltos específicos, las emergencias médicas y los accidentes infantiles: no existe validación específica para tales eventos. Antes del despliegue se requieren corpus nuevos, autorización de datos, cámaras objetivo, actividad normal prolongada y criterios de aceptación fijados sin mirar test.

**Evidencias de cierre:** [informe](fase7/evidencias_fase7/cierre_colab_informe.json), [audio](fase7/evidencias_fase7/cierre_colab_predicciones_audio.json), [caídas](fase7/evidencias_fase7/cierre_colab_predicciones_caidas.json), [armas](fase7/evidencias_fase7/cierre_colab_predicciones_armas.json), [verificación](fase7/evidencias_fase7/cierre_colab_verificacion.json). Reproducir el recálculo sin GPU: `python fase7/backend/verificar_resultados_cierre.py`.


## Anexo L. Fase 8 — evolución de integración

**Fuente:** [informe o evidencia original](fase8/INFORME_FASE8_INTEGRACION_GENERAL.md). Se conserva su texto histórico; los enlaces locales se adaptaron para funcionar desde la raíz.

### Informe técnico — Fase 8, primera integración general

**Fecha:** 3 de diciembre de 2026. **Estado:** código reunido y comprobaciones aisladas aprobadas; prueba física en Windows pendiente.

#### Trazabilidad

La rama de integración general, consolidada en `main`, conserva los árboles originales de Fase 1 documental, entregas Arturo y Gabriel, Fase 6, Fase 7 y preintegración previa. Utiliza los commits base `e3cd289`, `734010c` (Gabriel, descendiente de Arturo `fcc18c7`), `addccf0` (6–7) y `f6b374f` (main). No altera las ramas originales. El script base de detección se actualizó en la integración para seleccionar YOLO26 por defecto y ajustar el visor. La consolidación en `main` conserva ambas líneas de historia y actualiza únicamente la documentación de arranque y su manifiesto respecto al código integrado.

Gabriel reportó 25 pruebas propias y 17 originales seleccionadas: 42/42, integridad de 149/149 archivos. Su código de Fase 4 audita etiquetas ficticias y Fase 5 usa SQLite de demostración. No es seguimiento visual autónomo ni detección operativa; no se importa `evento_demo`.

#### Flujo preparado

- Captura/recuperación de señal mediante código `FuenteReciente` de Arturo, con fallback de webcam Windows. El visor escala preservando relación de aspecto.
- YOLO26n preentrenado y seguimiento ByteTrack de Arturo. Regla experimental funcional por ID temporal para cruce de zona configurada, sin reconocimiento facial. El registro requiere UUID de cámara y fuente en vivo, no simula tiempo de grabación.
- `monitor_integral.py`: video, candidatos congelados de caída, agresión y arma, detección y zona, audio opcional de micrófono autorizado. Indicadores con scores/umbral, ventana temporal y estado de cobertura o resultado obsoleto. Colas acotadas; sin alarmas operativas, sin envío de IA y sin atribuir delitos.
- Paquete privado de cuatro pesos originales (CAUCAFall V2, R3D-18 V1, audio SESA, arma UCLM) recuperado de Drive y verificado con SHA-256 contra los hashes publicados de Fase 7. Sin credenciales, ni datasets, ni pesos privados en Git.
- `evaluar_clip_experimental.py`: diagnóstico offline reutilizando funciones del entrenamiento; no modifica pesos.
- `puente_api.py`: sólo prevalidación por defecto; envío manual con Auth, confirmación, verificación de cámara/sede y control de reintentos, evidencias opcionales, consulta y revisión. Rechaza tipos de demo y experimentales. El etiquetado local de procedencia no constituye prueba criptográfica de captura auténtica.

#### Verificaciones seleccionadas

| Grupo | Pruebas aprobadas | Entorno |
|---|---:|---|
| Fase 6 | 58/58 | Python 3.12, API con repositorio local y tests de adaptación |
| Fase 7, correlación | 12/12 | Python 3.12, pruebas de reglas |
| Fases 4–5, Gabriel | 25/25 | Python 3.12, simulaciones locales |
| Fase 8 | 33/33 | 8 anteriores y 25 nuevas, lógica de zona, sesión, validación, visor, ventanas y contrato API aislado |
| **Total seleccionado** | **128/128** | Sin cámaras físicas ni escrituras en Supabase |

La prueba de contrato invocó la aplicación real FastAPI con repositorio de prueba temporal; verificó cámara, evento, reintento, JPEG, acceso, revisión y auditoría. No se enviaron registros sintéticos a la nube. Se comprobó compilación de los scripts. Los cuatro logs de unittest se conservan en esta carpeta. Este entorno no contiene OpenCV/PyTorch/Ultralytics ni cámaras físicas; no se ejecutó inferencia de modelos ni la GUI real. La instalación en Windows y compatibilidad conjunta de la versión de ByteTrack deben comprobarse con el equipo.

#### Criterios de prueba física

1. Abrir una cámara autorizada; confirmar ventana ampliable, cajas, IDs, FPS y correcto estado al cortar señal.
2. Probar candidatos sobre clips autorizados, incluyendo ejemplos normales, sin actuar agresiones ni caídas peligrosas; distinguir resultado de clasificación de hecho real.
3. Confirmar un cruce de zona real; comprobar que la entrada inicial dentro, pérdida de señal u otro ID no generan cruce ficticio.
4. Revisar JSON local, prevalidar y registrar sólo si el operador autoriza las escrituras reales; verificar rol, evidencia si corresponde y revisión.
5. Medir latencia, falsos positivos y negativos con datos nuevos, almacenamiento, estabilidad y rendimiento; los candidatos IA no se habilitan operativamente sin aceptación y coordinación del equipo.

Consultar [guía de cámaras reales](fase8/GUIA_CAMARAS_REALES.md). La aplicación móvil completa, el despliegue y las notificaciones no están finalizados.

#### Actualización de rendimiento en vivo

Se separó la presentación del cuadro más reciente del resultado de IA, que se muestra sobre su propio fotograma (miniatura si es otro instante) y con edad. Se limitan los hilos nativos y ambas colas conservan como máximo una tarea pendiente reciente. Los perfiles ligero, equilibrado y potente configuran resolución del detector general, FPS objetivo, intervalos y concurrencia. Ligero alterna candidatos por ventanas nuevas para CPU; equilibrado y potente intentan los tres por ventana, rotan la prioridad y no comienzan trabajo obsoleto. No cambian modelos congelados, umbrales ni requisitos de cobertura. Se puede omitir un evento breve; los modelos no quedan validados para uso operativo.

Pruebas locales nuevas: **12/12** de configuración, cola reciente, fotograma exacto, descarte de datos obsoletos, rotación y cobertura. Se ejecutaron de nuevo **45/45** tests de Fase 8 (33 originales + 12). Total seleccionado acumulado: **140/140** incluyendo los otros grupos ya verificados. [Registro](fase8/pruebas_rendimiento.txt). No se midieron FPS físicos ni se ejecutó inferencia en este entorno sin OpenCV/PyTorch/cámara. Medir en el equipo real con los indicadores y consola antes de afirmar mejoras cuantitativas.

#### Actualización — Riesgo armado y audio ambiental en vivo

- El candidato de arma congelado se evalúa en un trabajador independiente con cola de último cuadro y límite configurable de 0,5 a 3 FPS. Conserva su umbral y no adquiere validación operativa. Persistencia de dos muestras consecutivas únicas, dentro de tres segundos; se conserva la advertencia histórica de falsas alarmas.
- Se añadió correlación conservadora de ventanas recientes del mismo flujo y época: arma persistente/agresión, arma persistente/sonido compatible, agresión/sonido. Las coincidencias dan indicios para revisión, no clasificación de delito. El micrófono independiente no se fusiona con video.
- Audio de cámara IP con FFmpeg (pista de red autorizada): PCM mono 16 kHz, colas acotadas, desconexión y reconexión, descarte de discontinuidades y ventanas vencidas. SESA mantiene umbral .60 y WAV temporal eliminado por ventana.
- YAMNet opcional, proceso local aislado con MediaPipe y modelo recomendado por [Google AI Edge](https://developers.google.com/edge/mediapipe/solutions/audio/audio_classifier?tab=Python), 521 categorías definidas. Los primeros candidatos y clases priorizadas se muestran para revisión, con puntuaciones no calibradas. No se fusionan sus resultados con el indicador de asalto ni se envían grabaciones a terceros.

**Verificación:** 21 pruebas nuevas y 66/66 tests Fase 8 aprobados (33 de integración + 12 de rendimiento + 21 de riesgo/audio). Total seleccionado acumulado: 161/161. [Log de pruebas](fase8/pruebas_riesgo_audio.txt). En una prueba de transporte local real con FFmpeg y un servidor HTTP de WAV sintético de tiempo real, se reconstruyeron 128000 bytes PCM de una ventana continua de cuatro segundos. La prueba verifica transporte, no precisión. MediaPipe, OpenCV, PyTorch y la cámara física no están disponibles en este entorno: no hay medición de latencia, validación de YAMNet/SESA conjunta ni evidencia de reconocimiento real de asaltos.

#### Actualización — Contexto temporal y visor Android

Se incorporó el seguimiento de episodios experimentales de caída, agresión, arma y acceso. Se registra primera/última observación positiva, persistencia y cierre tras dos observaciones negativas distintas; la interrupción por falta de cobertura se registra como fin no determinado. No se mide la duración exacta del hecho. Se agregó contexto de escena (personas/vehículos/otros, desplazamiento observado, proximidad y detención cerca después de un cruce), y cambio localizado con persona en ROI de puerta fija; no determina fuerza, delito ni rol policial. Las cajas se dibujan directamente en un cuadro reducido para disminuir costo de render; no se midieron FPS físicos.

El entrenamiento contextual V3 prepara un manifiesto de clips anotados, separación por fuente y hash, cuaderno Colab, cabeza multiclase R3D con abstención y carga por SHA-256. No se han incorporado datos nuevos ni entrenado un peso contextual.

La app Flutter original añade modo de visualización del monitor PC. El servidor opt-in se enlaza a una IPv4 privada explícita, usa certificado efímero/autenticación por token, entrega JPEG y estado en memoria, sin envío de comandos ni exposición de Supabase. Se verificó HTTPS real, huella, bloqueo sin token y caducidad de datos en loopback. Flutter SDK y cámara física no están disponibles; no hay APK compilado ni prueba Android–Windows.

**Resultados:** 15 pruebas nuevas, 81/81 tests de Fase 8 ejecutados y aprobados; acumulado seleccionado 176/176. Evidencia: [pruebas_contexto_movil.txt](fase8/pruebas_contexto_movil.txt). Consultar [informe técnico consolidado](INFORME_TECNICO_CONSOLIDADO.md), [guía de contexto](fase7/CONTEXTO_V3.md) y [visor Android](movil/MONITOR_EN_VIVO.md).

#### Actualización — interfaz moderna y notificaciones locales

Se reemplazó la composición anterior por un tablero de cuatro vistas, navegación mediante clic/teclado, miniatura ampliable, comparación e historial paginado. Pillow renderiza texto legible, tarjetas y avisos; se reutiliza el panel estático y se reduce el fotograma de presentación, manteniendo los cálculos de los candidatos separados. La bandeja agrupa hasta 100 notificaciones por sesión, cada transición conserva título, hora, detalle y severidad experimental; se muestran avisos en cola y se registran opcionalmente en JSONL. Los avisos no se duplican por cada cuadro. El cliente Flutter consulta las imágenes en directo y analizada por separado con HTTPS, compara y amplía sin cambiar la pantalla del PC, y presenta avisos dentro de la app.

**Verificación:** 7 pruebas nuevas, 88/88 de Fase 8 ejecutadas, 183/183 seleccionadas acumuladas. Render real de cuatro vistas con fotogramas de prueba, validación de navegación y notificaciones, HTTPS real y rechazo de imágenes vencidas. Falta probar interacción HighGUI y fluidez con Windows/cámara física, y compilar y probar APK; no se han cambiado pesos ni umbrales. [Registro](fase8/pruebas_interfaz_moderna.txt).
