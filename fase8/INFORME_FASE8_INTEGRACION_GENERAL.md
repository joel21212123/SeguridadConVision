# Informe técnico — Fase 8, primera integración general

**Fecha:** 3 de diciembre de 2026. **Estado:** código reunido y comprobaciones aisladas aprobadas; prueba física en Windows pendiente.

## Trazabilidad

La rama de integración general, consolidada en `main`, conserva los árboles originales de Fase 1 documental, entregas Arturo y Gabriel, Fase 6, Fase 7 y preintegración previa. Utiliza los commits base `e3cd289`, `734010c` (Gabriel, descendiente de Arturo `fcc18c7`), `addccf0` (6–7) y `f6b374f` (main). No altera las ramas originales. El script base de detección se actualizó en la integración para seleccionar YOLO26 por defecto y ajustar el visor. La consolidación en `main` conserva ambas líneas de historia y actualiza únicamente la documentación de arranque y su manifiesto respecto al código integrado.

Gabriel reportó 25 pruebas propias y 17 originales seleccionadas: 42/42, integridad de 149/149 archivos. Su código de Fase 4 audita etiquetas ficticias y Fase 5 usa SQLite de demostración. No es seguimiento visual autónomo ni detección operativa; no se importa `evento_demo`.

## Flujo preparado

- Captura/recuperación de señal mediante código `FuenteReciente` de Arturo, con fallback de webcam Windows. El visor escala preservando relación de aspecto.
- YOLO26n preentrenado y seguimiento ByteTrack de Arturo. Regla experimental funcional por ID temporal para cruce de zona configurada, sin reconocimiento facial. El registro requiere UUID de cámara y fuente en vivo, no simula tiempo de grabación.
- `monitor_integral.py`: video, candidatos congelados de caída, agresión y arma, detección y zona, audio opcional de micrófono autorizado. Indicadores con scores/umbral, ventana temporal y estado de cobertura o resultado obsoleto. Colas acotadas; sin alarmas operativas, sin envío de IA y sin atribuir delitos.
- Paquete privado de cuatro pesos originales (CAUCAFall V2, R3D-18 V1, audio SESA, arma UCLM) recuperado de Drive y verificado con SHA-256 contra los hashes publicados de Fase 7. Sin credenciales, ni datasets, ni pesos privados en Git.
- `evaluar_clip_experimental.py`: diagnóstico offline reutilizando funciones del entrenamiento; no modifica pesos.
- `puente_api.py`: sólo prevalidación por defecto; envío manual con Auth, confirmación, verificación de cámara/sede y control de reintentos, evidencias opcionales, consulta y revisión. Rechaza tipos de demo y experimentales. El etiquetado local de procedencia no constituye prueba criptográfica de captura auténtica.

## Verificaciones seleccionadas

| Grupo | Pruebas aprobadas | Entorno |
|---|---:|---|
| Fase 6 | 58/58 | Python 3.12, API con repositorio local y tests de adaptación |
| Fase 7, correlación | 12/12 | Python 3.12, pruebas de reglas |
| Fases 4–5, Gabriel | 25/25 | Python 3.12, simulaciones locales |
| Fase 8 | 33/33 | 8 anteriores y 25 nuevas, lógica de zona, sesión, validación, visor, ventanas y contrato API aislado |
| **Total seleccionado** | **128/128** | Sin cámaras físicas ni escrituras en Supabase |

La prueba de contrato invocó la aplicación real FastAPI con repositorio de prueba temporal; verificó cámara, evento, reintento, JPEG, acceso, revisión y auditoría. No se enviaron registros sintéticos a la nube. Se comprobó compilación de los scripts. Los cuatro logs de unittest se conservan en esta carpeta. Este entorno no contiene OpenCV/PyTorch/Ultralytics ni cámaras físicas; no se ejecutó inferencia de modelos ni la GUI real. La instalación en Windows y compatibilidad conjunta de la versión de ByteTrack deben comprobarse con el equipo.

## Criterios de prueba física

1. Abrir una cámara autorizada; confirmar ventana ampliable, cajas, IDs, FPS y correcto estado al cortar señal.
2. Probar candidatos sobre clips autorizados, incluyendo ejemplos normales, sin actuar agresiones ni caídas peligrosas; distinguir resultado de clasificación de hecho real.
3. Confirmar un cruce de zona real; comprobar que la entrada inicial dentro, pérdida de señal u otro ID no generan cruce ficticio.
4. Revisar JSON local, prevalidar y registrar sólo si el operador autoriza las escrituras reales; verificar rol, evidencia si corresponde y revisión.
5. Medir latencia, falsos positivos y negativos con datos nuevos, almacenamiento, estabilidad y rendimiento; los candidatos IA no se habilitan operativamente sin aceptación y coordinación del equipo.

Consultar [guía de cámaras reales](GUIA_CAMARAS_REALES.md). La aplicación móvil completa, el despliegue y las notificaciones no están finalizados.

## Actualización de rendimiento en vivo

Se separó la presentación del cuadro más reciente del resultado de IA, que se muestra sobre su propio fotograma (miniatura si es otro instante) y con edad. Se limitan los hilos nativos y ambas colas conservan como máximo una tarea pendiente reciente. Los perfiles ligero, equilibrado y potente configuran resolución del detector general, FPS objetivo, intervalos y concurrencia. Ligero alterna candidatos por ventanas nuevas para CPU; equilibrado y potente intentan los tres por ventana, rotan la prioridad y no comienzan trabajo obsoleto. No cambian modelos congelados, umbrales ni requisitos de cobertura. Se puede omitir un evento breve; los modelos no quedan validados para uso operativo.

Pruebas locales nuevas: **12/12** de configuración, cola reciente, fotograma exacto, descarte de datos obsoletos, rotación y cobertura. Se ejecutaron de nuevo **45/45** tests de Fase 8 (33 originales + 12). Total seleccionado acumulado: **140/140** incluyendo los otros grupos ya verificados. [Registro](pruebas_rendimiento.txt). No se midieron FPS físicos ni se ejecutó inferencia en este entorno sin OpenCV/PyTorch/cámara. Medir en el equipo real con los indicadores y consola antes de afirmar mejoras cuantitativas.

## Actualización — Riesgo armado y audio ambiental en vivo

- El candidato de arma congelado se evalúa en un trabajador independiente con cola de último cuadro y límite configurable de 0,5 a 3 FPS. Conserva su umbral y no adquiere validación operativa. Persistencia de dos muestras consecutivas únicas, dentro de tres segundos; se conserva la advertencia histórica de falsas alarmas.
- Se añadió correlación conservadora de ventanas recientes del mismo flujo y época: arma persistente/agresión, arma persistente/sonido compatible, agresión/sonido. Las coincidencias dan indicios para revisión, no clasificación de delito. El micrófono independiente no se fusiona con video.
- Audio de cámara IP con FFmpeg (pista de red autorizada): PCM mono 16 kHz, colas acotadas, desconexión y reconexión, descarte de discontinuidades y ventanas vencidas. SESA mantiene umbral .60 y WAV temporal eliminado por ventana.
- YAMNet opcional, proceso local aislado con MediaPipe y modelo recomendado por [Google AI Edge](https://developers.google.com/edge/mediapipe/solutions/audio/audio_classifier?tab=Python), 521 categorías definidas. Los primeros candidatos y clases priorizadas se muestran para revisión, con puntuaciones no calibradas. No se fusionan sus resultados con el indicador de asalto ni se envían grabaciones a terceros.

**Verificación:** 21 pruebas nuevas y 66/66 tests Fase 8 aprobados (33 de integración + 12 de rendimiento + 21 de riesgo/audio). Total seleccionado acumulado: 161/161. [Log de pruebas](pruebas_riesgo_audio.txt). En una prueba de transporte local real con FFmpeg y un servidor HTTP de WAV sintético de tiempo real, se reconstruyeron 128000 bytes PCM de una ventana continua de cuatro segundos. La prueba verifica transporte, no precisión. MediaPipe, OpenCV, PyTorch y la cámara física no están disponibles en este entorno: no hay medición de latencia, validación de YAMNet/SESA conjunta ni evidencia de reconocimiento real de asaltos.

## Actualización — Contexto temporal y visor Android

Se incorporó el seguimiento de episodios experimentales de caída, agresión, arma y acceso. Se registra primera/última observación positiva, persistencia y cierre tras dos observaciones negativas distintas; la interrupción por falta de cobertura se registra como fin no determinado. No se mide la duración exacta del hecho. Se agregó contexto de escena (personas/vehículos/otros, desplazamiento observado, proximidad y detención cerca después de un cruce), y cambio localizado con persona en ROI de puerta fija; no determina fuerza, delito ni rol policial. Las cajas se dibujan directamente en un cuadro reducido para disminuir costo de render; no se midieron FPS físicos.

El entrenamiento contextual V3 prepara un manifiesto de clips anotados, separación por fuente y hash, cuaderno Colab, cabeza multiclase R3D con abstención y carga por SHA-256. No se han incorporado datos nuevos ni entrenado un peso contextual.

La app Flutter original añade modo de visualización del monitor PC. El servidor opt-in se enlaza a una IPv4 privada explícita, usa certificado efímero/autenticación por token, entrega JPEG y estado en memoria, sin envío de comandos ni exposición de Supabase. Se verificó HTTPS real, huella, bloqueo sin token y caducidad de datos en loopback. Flutter SDK y cámara física no están disponibles; no hay APK compilado ni prueba Android–Windows.

**Resultados:** 15 pruebas nuevas, 81/81 tests de Fase 8 ejecutados y aprobados; acumulado seleccionado 176/176. Evidencia: [pruebas_contexto_movil.txt](pruebas_contexto_movil.txt). Consultar [informe técnico consolidado](../INFORME_TECNICO_CONSOLIDADO.md), [guía de contexto](../fase7/CONTEXTO_V3.md) y [visor Android](../movil/MONITOR_EN_VIVO.md).

## Actualización — interfaz moderna y notificaciones locales

Se reemplazó la composición anterior por un tablero de cuatro vistas, navegación mediante clic/teclado, miniatura ampliable, comparación e historial paginado. Pillow renderiza texto legible, tarjetas y avisos; se reutiliza el panel estático y se reduce el fotograma de presentación, manteniendo los cálculos de los candidatos separados. La bandeja agrupa hasta 100 notificaciones por sesión, cada transición conserva título, hora, detalle y severidad experimental; se muestran avisos en cola y se registran opcionalmente en JSONL. Los avisos no se duplican por cada cuadro. El cliente Flutter consulta las imágenes en directo y analizada por separado con HTTPS, compara y amplía sin cambiar la pantalla del PC, y presenta avisos dentro de la app.

**Verificación:** 7 pruebas nuevas, 88/88 de Fase 8 ejecutadas, 183/183 seleccionadas acumuladas. Render real de cuatro vistas con fotogramas de prueba, validación de navegación y notificaciones, HTTPS real y rechazo de imágenes vencidas. Falta probar interacción HighGUI y fluidez con Windows/cámara física, y compilar y probar APK; no se han cambiado pesos ni umbrales. [Registro](pruebas_interfaz_moderna.txt).

## Actualización del 5 de diciembre de 2026

Se añade el perfil rápido, telemetría de inferencia y verificación facial voluntaria 1:1 aislada de la videovigilancia. El conteo facial en vivo exige zona privada y consentimiento, sin registro ni transmisión. El [informe y guía detallados](FACIAL_Y_RENDIMIENTO.md) describe el funcionamiento, la seguridad, los criterios y las pruebas pendientes. Suite Fase 8: 100/100 (12 tests nuevos); acumulado seleccionado: 195/195, incluidas 95 pruebas históricas no repetidas en esta ampliación. [Log](pruebas_facial_rapido.txt). No se ha ejecutado inferencia facial ni medido FPS físicos.
