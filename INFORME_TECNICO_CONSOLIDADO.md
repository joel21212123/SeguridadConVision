# Seguridad con Visión — informe técnico consolidado

**Proyecto de Ingeniería de Sistemas, Piura, Perú.**  
**Fecha de corte:** 3 de diciembre de 2026.  
**Versión:** Fases 1–8 integradas en `main`, extensión de contexto temporal y visor móvil.

## Resumen ejecutivo

Seguridad con Visión (SCV) es un prototipo de videovigilancia asistida por inteligencia artificial que integra adquisición de video, detección de objetos, rastreo mediante identificadores temporales, análisis de señales de riesgo, revisión humana de registros y gestión segura de evidencias. Está dirigido a usuarios autorizados de viviendas y lugares de trabajo que necesitan revisar la actividad de sus cámaras sin depender exclusivamente de la observación manual.

El aporte de ingeniería es una arquitectura modular que aprovecha cámaras existentes, combina información visual y acústica, distingue el estado de cobertura de la inferencia y conserva trazabilidad de los experimentos. No sustituye una alarma certificada, no identifica delincuentes ni diagnostica enfermedades. Los candidatos de riesgos complejos se mantienen experimentales.

La rama principal reúne las ocho fases, informes originales y código de cada integrante. El backend obtuvo 7/7 comprobaciones funcionales con Supabase real. Las suites seleccionadas de integración suman 183/183 pruebas aprobadas de lógica y contrato (88 de Fase 8); esta cifra no mide precisión de IA. Los resultados de las cámaras y modelos integrados, la compilación Android y la evaluación contextual ampliada siguen pendientes de validación física.

## 1. Problema, objetivos y alcance

La videovigilancia convencional exige revisar continuamente grabaciones y depende de las condiciones de la escena. SCV busca apoyar esa revisión mediante tecnologías de visión por computador, detección de actividad y almacenamiento de evidencias autorizado.

- Adquirir video desde webcam, Android, USB y sistemas IP autorizados.
- Detectar objetos y seguir trayectorias mediante IDs temporales, sin reconocimiento facial.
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
| Total seleccionado acumulado | 183/183 |

La suite actual de Fase 8 se volvió a ejecutar y pasó 88/88. Se incluyen reglas, colas, fotogramas únicos, límites de persistencia, cierres y pérdida de fuente, validación de manifiestos de entrenamiento y servidor HTTPS real en loopback. La prueba de FFmpeg reconstruyó 128000 bytes PCM de cuatro segundos mediante transporte HTTP local. No se ejecutó una nueva inferencia de ML ni se midieron FPS físicos en el entorno actual sin OpenCV/PyTorch/MediaPipe/cámara.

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

