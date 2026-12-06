# Seguridad con Visión (SCV)

**Fase 8 · Integración general de las fases 1–8 · Ingeniería de Sistemas, Piura**

Sistema de videovigilancia asistida por inteligencia artificial para viviendas y lugares de trabajo. Reúne captura de cámaras locales y remotas autorizadas, detección de objetos con **YOLO26**, seguimiento, reglas de zona, candidatos entrenados de análisis de riesgos, revisión humana y almacenamiento seguro de evidencias.

**Actualización: 5 de diciembre de 2026 (Perú).** La rama oficial `main` reúne el código, informes, pruebas y entregas de todas las fases. Ya no es necesario cambiar de rama para acceder a ellas. Se conservan las ramas e historiales originales de trabajo.

> **Estado de la entrega:** integración técnica preparada para pruebas con cámaras reales; 195 pruebas seleccionadas acumuladas (100 de Fase 8 ejecutadas en esta actualización y 95 de suites previas). El backend de Fase 6 ya fue validado de extremo a extremo (7/7) en Windows con Supabase real. La inferencia y el visor integrados aún deben comprobarse en el equipo con cámaras autorizadas. Los candidatos de IA son experimentales: sus indicios requieren revisión humana, no confirman delitos ni diagnósticos, ni activan emergencias automáticamente.

- [Informe técnico consolidado (fases 1–8)](INFORME_TECNICO_CONSOLIDADO.md)
- [Detección rápida y verificación facial voluntaria](fase8/FACIAL_Y_RENDIMIENTO.md)
- [Arranque rápido en Windows (Fase 8)](#arranque-rápido-en-windows-fase-8)
- [Guía completa de cámaras reales, IA y API](fase8/GUIA_CAMARAS_REALES.md)
- [Estado de las fases](#estado-de-las-fases)
- [Estructura y documentación](#estructura-y-documentación)
- [Ejecución por componentes](#ejecución-por-componentes)
- [Fase 6 — Backend y Supabase](#fase-6--backend-real-y-supabase)
- [Fase 7 — Entrenamiento](#fase-7--entrenamiento-y-evaluación)
- [Pruebas y tareas pendientes](#pruebas-y-tareas-pendientes)
- [Acceso del equipo](#acceso-del-equipo)
- [Integrantes](#integrantes)

## Arquitectura integrada

```mermaid
flowchart LR
    A["Cámara autorizada"] --> B["Captura y visor"]
    B --> C["YOLO26 + ByteTrack"]
    C --> D["Cruce de zona por ID"]
    B --> E["Candidatos IA experimentales"]
    E --> F["Indicio local: revisar"]
    D --> G["Prevalidación y autorización"]
    G --> H["FastAPI · Fase 6"]
    H --> I["Supabase Auth, PostgreSQL y Storage privado"]
    I --> J["Revisión y auditoría"]
```

Las predicciones experimentales permanecen locales. Solo los cruces de zona observados, prevalidados y autorizados pueden enviarse mediante el puente de Fase 8.

## Arranque rápido en Windows (Fase 8)

En PowerShell, clonar la rama principal `main`, que reúne todas las fases. Para ahorrar tiempo y descarga, usar una copia dispersa: los ZIP históricos, gráficas y demás archivos permanecen en GitHub.

~~~powershell
New-Item -ItemType Directory -Force D:\Proyectos | Out-Null
cd D:\Proyectos
git clone --depth 1 --filter=blob:none --sparse --branch main --single-branch https://github.com/joel21212123/SeguridadConVision.git SeguridadConVision-Fase8
cd .\SeguridadConVision-Fase8
git sparse-checkout set --no-cone '/backend/' '/fase6/' '/fase8/' '/fase7/backend/' '/fase7/evidencias_fase7/correlacion_eventos_sinteticos.jsonl' '/entregas/arturo/fase2/backend/video_fase2.py' '/entregas/arturo/fase2/backend/seguimiento_fase2.py' '/entregas/gabriel/'
~~~

Si ya existe un clon de `main`, entrar en su carpeta y ejecutar `git pull --ff-only`. Si se clonó anteriormente otra rama con `--single-branch`, conservar ese clon y usar una carpeta nueva (por ejemplo `SeguridadConVision-Main`) para `main`. Adaptar las rutas siguientes al nombre elegido. Las ramas originales y sus historiales se conservan; no es necesario fusionarlas de nuevo.

### Dependencias

Si ya hay Python con PyTorch, OpenCV y Ultralytics en el equipo de pruebas, se recomienda usar ese intérprete (verificar que sea compatible con YOLO26 y ByteTrack). No reinstalar CUDA si ya funciona. Si no hay entorno, crear el entorno de visión CPU en D:

~~~powershell
# Mantener las cachés de instalación y modelos en el disco D:.
$env:PIP_CACHE_DIR = "$PWD\fase8\datos\pip-cache"
$env:TORCH_HOME = "$PWD\fase8\datos\torch"
$env:YOLO_CONFIG_DIR = "$PWD\fase8\datos\ultralytics"
powershell -NoProfile -ExecutionPolicy Bypass -File .\fase8\scripts\preparar_vision.ps1
$py = (Resolve-Path .\fase8\.venv-vision\Scripts\python.exe).Path
& $py -m pip install -r .\fase8\requirements-experimental.txt
~~~

En cada nueva terminal, volver a configurar las tres variables de caché anteriores y asignar `$py` al ejecutable correspondiente. En un equipo con un entorno de visión ya instalado, asignar `$py` a su ejecutable Python existente; instalar solo las dependencias que falten. La versión de Ultralytics usada en el entrenamiento fue 8.4.225 y la de scikit-learn 1.6.1. El entorno experimental carga PyTorch, torchvision, joblib, scipy y, opcionalmente, sounddevice para el micrófono. El script de preparación instala PyTorch CPU; el visor integral selecciona GPU si se utiliza un entorno CUDA funcional y `--device auto`.

### Pesos congelados

El archivo privado **SCV_Fase8_Pesos_Experimentales.zip** contiene únicamente los cuatro pesos de Fase 7 verificados por SHA-256. No está en GitHub. Descargarlo y extraerlo en la carpeta de datos:

~~~powershell
New-Item -ItemType Directory -Force .\fase8\datos\pesos | Out-Null
$zip = Read-Host "Ruta completa del ZIP de pesos descargado"
Expand-Archive -LiteralPath $zip -DestinationPath .\fase8\datos\pesos
~~~

No modificar ni renombrar los subdirectorios del ZIP. YOLO26n, YOLO26n-pose y R3D-18 Kinetics400 V1 son pesos base oficiales que se descargan la primera vez (R3D-18 aproximadamente 127 MB). Los candidatos de caída, arma, audio y la cabeza de agresión se cargan desde el ZIP; no se repite entrenamiento. Las descargas de pesos base y la instalación requieren Internet. Se verifican hashes de los pesos entrenados antes de cargarlos. No subir datos a Git.

### Probar la cámara y el visor

Primero comprobar el video y la detección sin registrar eventos ni cargar los cuatro candidatos:

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil ligero --duracion 180
~~~

Usar índice 1 o 2 si es USB/OBS Virtual Camera. **F** alterna pantalla completa y **Q/Esc** cierra. Si falla solo el tracker, probar el script independiente `monitor_camaras.py --solo-ver --sin-seguimiento` con la fuente correspondiente; eso verifica únicamente detección. El visor ajusta el cuadro a la ventana conservando proporción, no deforma el video ni aumenta su resolución real. Para objetos/personas lejos, probar `--imgsz 640` y medir FPS; una fuente de baja resolución o un recorte incorrecto no se arregla aumentando el tamaño de la ventana.

Para EZVIZ que ya llega vía emisor OBS/MJPEG o una URL RTSP autorizada:

~~~powershell
try {
    $env:SCV_CAMARA_URL = Read-Host "URL privada del flujo autorizado"
    & $py .\fase8\monitor_integral.py --source-env SCV_CAMARA_URL --solo-objetos --perfil ligero --duracion 180
} finally {
    Remove-Item Env:SCV_CAMARA_URL -ErrorAction SilentlyContinue
}
~~~

No publicar IP, URL ni clave; utilizar ZeroTier/LAN autorizada. El monitor no crea el emisor. Si se usa OBS, compartir únicamente la vista de cámara elegida; retirar navegadores, Discord y superposiciones ajenas al video. Si la cámara no entrega video, el visor muestra el fallo y no afirma ausencia de riesgo.

### Visor integral: detección y modelos entrenados

Con el ZIP extraído y el entorno preparado:

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --device auto --etapas caidas agresion armas --zona "0.55,0.15,1.0,1.0" --duracion 300 --guardar-resultados
~~~

En OBS/USB cambiar 0 por su índice. Para EZVIZ, sustituir `--source 0` por `--source-env SCV_CAMARA_URL` en el bloque anterior. Para un MP4 autorizado usar `--archivo "D:\Videos\prueba.mp4"`; no se puede importar como captura en vivo.

El panel muestra el video, objetos de YOLO26, IDs ByteTrack, indicios experimentales de agresión/caída/objeto tipo arma, cruce de zona, audio y riesgo armado. Cuando un candidato supera su umbral congelado, la tarjeta muestra **INDICIO - REVISAR** en rojo. Los indicios no permiten distinguir de forma validada un deporte de una agresión ni una postura de una lesión. Un cruce de zona configurada no confirma robo. Las salidas de IA son únicamente experimentales, no se envían a Supabase.

Los candidatos de caída y agresión en vivo necesitan una ventana de unos seis segundos con cuadros únicos. La caída exige 32; si hay menos cobertura se informa insuficiente y no se inventa resultado. Agresión necesita 16. La inferencia se realiza en trabajadores separados con colas limitadas; si se atrasa se descarta trabajo pendiente y se muestra un resultado vencido o sin resultado reciente. El uso simultáneo de modelos puede ser lento en CPU. Para una primera prueba en la Dell:

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --device cpu --etapas caidas agresion --sin-objetos --duracion 180
~~~

Luego activar objetos y armas si el equipo lo permite. La opción `--guardar-resultados` guarda scores locales, no imágenes. El visor actual no envía notificaciones push.



### Ampliación: detección rápida y verificación facial voluntaria

El nuevo perfil `rapido` usa YOLO26 con límite de 4 FPS en CPU (320 px) y 8 FPS en CUDA (416 px), con descarte a 1,5 s. El panel PC y el visor móvil muestran el tiempo real de inferencia y recepción a resultado. Los valores son objetivos, no mediciones de hardware.

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil rapido --duracion 180
~~~

El módulo facial es opcional: conteo anónimo en una cámara privada con consentimiento y verificación individual 1:1 voluntaria por alias, en sesión separada, con bóveda cifrada local. No reconoce ni identifica transeúntes, no se vincula a riesgos o alertas, y no controla acceso. Ver [instalación, comandos, seguridad y protocolo](fase8/FACIAL_Y_RENDIMIENTO.md). Aún falta probar los ONNX y la webcam física; no se anuncian métricas de reconocimiento ni FPS conseguidos.

### Rendimiento en vivo (Dell / equipo con GPU)

El visor conserva siempre el último fotograma recibido. La vista de IA aparece en una miniatura del fotograma analizado con su antigüedad; nunca se dibujan cajas antiguas sobre personas de otro fotograma. El video y los FPS de inferencia se muestran por separado. Los límites son objetivos, no FPS medidos ni garantizados.

| Perfil | Detector general | Visor (objetivo) | Candidatos temporales |
|---|---:|---:|---|
| `auto` | Según dispositivo | Según dispositivo | Ligero en CPU, equilibrado si PyTorch reconoce CUDA |
| `ligero` | 320 px / hasta 1.5 FPS | 14 FPS | Rotación de caída/agresión, ventana de 6 s por turno; objetivo de envío 8 s |
| `equilibrado` | 416 px / hasta 3 FPS | 20 FPS | Intenta caída y agresión por ventana, con descarte de trabajo atrasado |
| `potente` | 640 px / hasta 5 FPS | 24 FPS | Mismo análisis temporal; mayor carga del detector general |

Probar directamente con la **cámara en vivo**, no con grabaciones; para USB/OBS cambiar el índice 0 por el que corresponda:

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --device auto --perfil ligero --etapas caidas agresion armas --duracion 300 --guardar-resultados
~~~

Para cámara IP/EZVIZ autorizada:

~~~powershell
try {
    $env:SCV_CAMARA_URL = Read-Host "URL privada del flujo autorizado"
    & $py .\fase8\monitor_integral.py --source-env SCV_CAMARA_URL --device auto --perfil ligero --etapas caidas agresion armas --duracion 300 --guardar-resultados
} finally {
    Remove-Item Env:SCV_CAMARA_URL -ErrorAction SilentlyContinue
}
~~~

En un equipo con GPU compatible y CUDA funcional, cambiar a `--perfil equilibrado` para intentar los candidatos de caída/agresión en cada ventana. Si aun así hay saturación, volver a ligero. La IA temporal conserva sus pesos, umbrales y tamaños de muestra; el perfil ligero reduce frecuencia y puede omitir eventos breves. **No es detección simultánea continua de todos los riesgos ni garantía de respuesta inmediata.** Si una ventana supera la antigüedad admisible, aparece como vencida, no como alerta actual. El modo equilibrado también omite trabajo obsoleto si no alcanza. No se inventan cuadros o resultados.

Para diagnosticar solo la cámara y detector sin cargar los candidatos:

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil ligero --duracion 120
~~~

Si los FPS de video son bajos incluso sin candidatos, comprobar señal, ancho de banda y fuente. Usar subflujo de baja resolución autorizado si la cámara lo ofrece, sin exponer credenciales; la menor resolución puede ocultar objetos distantes. Para comparar, se permite `--imgsz 416 --fps-objetos 2 --fps-visor 18 --hilos 3`; no aumentar todo a la vez. Comprobar uso de CPU/GPU, FPS de video/IA y segundos de inferencia en consola. No es necesario volver a entrenar ni reinstalar para actualizar el código.

### Posible asalto armado y sonidos ambientales (en vivo, experimental)

El panel **ASALTO / RIESGO ARMADO** distingue posibles armas, sonidos compatibles con disparos y coincidencias con agresiones. El candidato de armas ahora analiza cuadros recientes en una cola independiente, sin esperar al ciclo de caídas y agresiones. El límite es 1/2/3 FPS según el perfil ligero/equilibrado/potente; cambiarlo con `--fps-armas 0.5` a `--fps-armas 3`. Conserva el modelo y umbral de Fase 7. Dos cuadros positivos distintos y próximos constituyen persistencia; no garantizan que se trate de un arma ni un asalto.

- Un arma aislada muestra **REVISAR POSIBLE ARMA**, no robo confirmado.
- Señales coincidentes y recientes de arma persistente/agresión o agresión/sonido compatible de cámara permiten **POSIBLE ASALTO - REVISAR**; arma persistente/sonido, **RIESGO ARMADO - REVISAR**.
- Sonido compatible de la cámara sin evidencia visual: **REVISAR POSIBLE DISPARO**. No se infiere origen físico, identidad ni intención. Los candidatos entrenados conservan sus limitaciones; el de armas tuvo falsas alarmas en 10/10 negativos UCLM (9/10 con persistencia).
- No se envían emergencias, notificaciones ni predicciones al backend. Si se activa `--guardar-resultados`, se guardan únicamente puntuaciones, categorías y avisos locales para revisión humana.

**Pista de audio de una cámara IP/RTSP autorizada.** La captura OpenCV original no entrega sonido; ahora se puede solicitar la pista de audio del mismo flujo mediante FFmpeg. Confirmar que el flujo tenga audio y que el operador esté autorizado a escucharlo. Si FFmpeg no está en PATH, instalarlo (por ejemplo, Windows con WinGet: `winget install --id Gyan.FFmpeg --exact`), abrir una terminal nueva y comprobar `ffmpeg -version`. Para URLs con credenciales se suprime la salida de FFmpeg, pero el argumento puede ser visible a usuarios locales con acceso a inspección de procesos; usar un equipo confiable y permisos mínimos.

**Audio ambiental general (opcional).** YAMNet/MediaPipe reconoce 521 categorías definidas de audio, entre ellas gritos, sonidos de disparos, roturas, alarmas, sirenas, animales, conversaciones, música y sonidos cotidianos. No reconoce literalmente todos los sonidos posibles. Se muestra la categoría candidata con puntuación y se priorizan algunas clases para revisión, sin usar estos scores no calibrados como prueba de un asalto. Se instala en un entorno separado en D:, sin sustituir OpenCV/PyTorch ni reentrenar:

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\fase8\scripts\preparar_audio_general.ps1
~~~

El script descarga el [modelo oficial recomendado por Google AI Edge](https://developers.google.com/edge/mediapipe/solutions/audio/audio_classifier?tab=Python) y registra su SHA-256 local; no se publica el peso en Git.

Con los cuatro pesos privados de Fase 7 extraídos, ejecutar desde la raíz:

~~~powershell
try {
    $env:SCV_CAMARA_URL = Read-Host "URL privada del flujo autorizado"
    & $py .\fase8\monitor_integral.py --source-env SCV_CAMARA_URL --audio-camara --audio-general --device auto --perfil equilibrado --etapas caidas agresion armas --duracion 1800 --guardar-resultados
} finally {
    Remove-Item Env:SCV_CAMARA_URL -ErrorAction SilentlyContinue
}
~~~

Si el equipo tiene CPU limitada, cambiar a `--perfil ligero`. Se puede omitir `--audio-general` hasta instalar YAMNet; SESA y la pista de cámara siguen siendo utilizables. Si el flujo es MJPEG sin audio, no hay sonido que clasificar: usar un flujo autorizado con pista real de audio. Si es OBS Virtual Camera, usar el índice de video y un dispositivo de audio autorizado independiente:

~~~powershell
& $py -c "import sounddevice as s; print(s.query_devices())"
# Sustituir el número por el dispositivo autorizado real:
& $py .\fase8\monitor_integral.py --source 0 --microfono 1 --audio-general --device auto --perfil ligero --etapas caidas agresion armas --duracion 300
~~~

El micrófono independiente no se fusiona con las señales visuales para inferir asalto. Para el audio del flujo se usan ventanas PCM mono 16 kHz de 4 s; se descartan discontinuidades, atrasos y resultados vencidos. La recepción de red es aproximada, no un reloj sincronizado de captura. No se guardan grabaciones: el extractor SESA utiliza un WAV temporal que se elimina tras cada ventana y YAMNet recibe PCM por una tubería local. No se realiza reconocimiento de identidad ni transcripción. La predicción de categorías no confirma disparos reales; ensayar con clips controlados y verificar falsos positivos antes de cualquier uso operativo.

### Contexto de la escena, duración de alertas y actividad en accesos

El monitor muestra recuentos de personas, vehículos y otros objetos detectados, así como desplazamientos observados de IDs temporales. Si solo detecta peatones o vehículos en movimiento, indica **TRÁNSITO OBSERVADO**; no declara ausencia de peligro. Las cajas se dibujan en una miniatura de máximo 720 px, sobre su propio cuadro, para reducir trabajo de render.

Las tarjetas de caída, agresión y arma agrupan observaciones distintas en un episodio: primer indicio, persistencia, última señal positiva y dos observaciones negativas posteriores para cierre. La consola y el JSONL opcional muestran fechas UTC aproximadas y tiempo entre indicios. Si se pierde video o la inferencia queda obsoleta, muestra FIN NO DETERMINADO, no “calma confirmada”. Un indicio aislado no confirma un hecho.

En cámaras fijas se puede configurar una puerta o acceso. **Sustituir las coordenadas del ejemplo por la región real de la puerta** (x1,y1,x2,y2 normalizados):

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --device auto --perfil ligero --zona "0.55,0.15,1.0,1.0" --acceso "0.60,0.20,0.85,0.93" --duracion 300 --guardar-resultados
~~~

La regla examina cambio localizado en el acceso con presencia de persona y tres observaciones positivas. Si cambia la escena global o falta cobertura, no declara un negativo. Una apertura normal también puede dar indicio; **no identifica si alguien fuerza la puerta**. Cuando una persona que cruzó una zona deja de desplazarse cerca de otra, indica interacción posterior al cruce. Tras un indicio armado/agresión muestra proximidad posterior cuando la observa, sin atribuir identidad, rol, culpabilidad ni detención policial.

El **entrenamiento contextual V3** está preparado en [CONTEXTO_V3.md](fase7/CONTEXTO_V3.md): clases de tránsito, ingreso normal, interacción física, agresión, acceso forzado y asalto anotado, con un cuaderno Colab. No se ha entrenado un nuevo peso contextual; se requieren intervalos anotados autorizados, particiones por fuente y evaluación independiente. El candidato futuro se carga con `--contexto-peso` y `--contexto-sha256`, reutilizando R3D de agresión.

### Visor móvil Android de solo lectura

Instalar la dependencia opcional y arrancar el monitor con la IPv4 privada de esta PC:

~~~powershell
& $py -m pip install -r .\fase8\requirements-movil.txt
$pc = Read-Host "IPv4 privada real de esta PC"
& $py .\fase8\monitor_integral.py --source 0 --device auto --perfil ligero --movil-host $pc --movil-port 8766 --duracion 1800 --guardar-resultados
~~~

En el teléfono, elegir **Ver cámara en vivo** e introducir IP, puerto, código efímero y huella TLS SHA-256 que imprime la consola. La app presenta la imagen del monitor (hasta 2 FPS), estados, recuentos, audio clasificado y últimos episodios. Es de solo lectura y no expone Supabase; no habilitar puertos en Internet. Para otra cámara, utilizar una instancia y puerto distintos; una sesión sirve una fuente.

[Preparación, compilación APK e instrucciones de emparejamiento](movil/MONITOR_EN_VIVO.md). HTTPS local y autenticación están probados en loopback. Flutter no está instalado en este entorno; el APK y la prueba física Android–Windows están pendientes.

### Interfaz moderna y notificaciones

El tablero de escritorio utiliza un diseño oscuro, tipografía legible y tarjetas con estados separados. Las cuatro vistas se cambian sin reiniciar la inferencia:

| Control | Función |
|---|---|
| Directo / V | Video reciente con miniatura de análisis |
| Clic en Ampliar o A | Fotograma analizado ampliado, con antigüedad |
| Comparar / B | Directo y analizado lado a lado |
| Historial / H | Bandeja paginada de notificaciones de la sesión |
| Esc | Volver a directo desde una vista ampliada |
| F / Q | Pantalla completa / salir |

La vista de análisis se actualiza con el último resultado reciente y no presenta imágenes vencidas como directas. Los avisos locales muestran nombre del indicio, hora local, detalle, severidad experimental, persistencia y tiempo entre observaciones cuando corresponda. Se encolan sin repetir por cada fotograma; se conservan hasta 100 avisos en memoria y, con `--guardar-resultados`, se registran los avisos en JSONL. No son notificaciones push ni alertas externas. Un cese observado no confirma que la situación sea segura.

La app Flutter añade las vistas Directo, Análisis y Comparar; ampliar abre una vista navegable con zoom y botón para volver. Mientras está abierta y conectada recibe avisos nuevos y el historial de sesión. Las vistas de PC y teléfono son independientes. El servidor HTTPS autenticado entrega las imágenes separadas y rechaza las vencidas.

Actualizar el clon existente de main (cerrar antes el monitor) y verificar Pillow:

~~~powershell
git pull --ff-only
$py = (Resolve-Path .\fase8\.venv-vision\Scripts\python.exe).Path
& $py -c "import PIL; print(PIL.__version__)"
~~~

Si faltara Pillow, instalar `& $py -m pip install "Pillow>=10,<14"`. Ejecutar el mismo comando de cámara que ya se utilizaba. Recompilar Android para usar el nuevo cliente. Las pruebas de render se realizaron con fotogramas de prueba y las rutas HTTPS en loopback, no en cámara física ni APK.

**Guía de operación:** [cámara remota, audio opcional, validación de clips y envío autorizado a Fase 6](fase8/GUIA_CAMARAS_REALES.md). El ZIP de cuatro pesos entrenados se comparte de forma privada con el equipo; no está incorporado en GitHub y no se necesitan datasets para probar la inferencia.

## Estado de las fases

| Fase / componente | Estado | Trabajo disponible y límites |
|---|---|---|
| 01 — Captura | **Cierre funcional histórico**; código e informe en `main` | Cuatro fuentes probadas: webcam local, Android, USB remota y EZVIZ mediante OBS/ZeroTier. Ocho casos validados; rendimiento y evidencia de MP4 local pendientes. [Informe y evidencias](fase1/INFORME_TECNICO_FASE1.md). |
| 02 — Detección | **YOLO26** como modelo principal; entrega ampliada | Ejecución de la base con YOLO26n. La entrega histórica de Arturo incluye detección combinada y ByteTrack; 65 pruebas aprobadas, con errores de clasificación aún pendientes. |
| 03 — Alertas locales / riesgos | Base y ampliación experimental en `main` | Zona rectangular, foto y evento JSONL; revisión de riesgos, marcas manuales y análisis de archivos en entrega de Arturo. No hay detección operativa de armas/violencia certificada. |
| 04 — Seguimiento | **Entrega preliminar de Gabriel** | Auditoría de IDs ficticios y pruebas seleccionadas de ByteTrack de Arturo. El monitor integral reutiliza el tracker y prepara cruce por ID; prueba visual real pendiente. |
| 05 — Riesgos complejos | **Entrega preliminar de Gabriel** | SQLite de eventos simulados y revisión; 25 pruebas propias y 17 originales seleccionadas. Los candidatos de Fase 7 siguen experimentales. Falta aceptación operativa. |
| 06 — Backend y base de datos | **Cierre funcional verificado (7/7)** | FastAPI, Supabase Auth, seis tablas, veinte políticas RLS, Storage privado, roles y auditoría. Verificado desde Windows. |
| 07 — Entrenamiento de IA | **Cierre académico** | Colab CPU/GPU, candidatos, métricas, evidencias y 32 gráficas. No habilitados para vigilancia real. |
| 08 — Integración general | **Código reunido, 195 pruebas seleccionadas acumuladas (100 de Fase 8 ejecutadas en esta actualización y 95 de suites previas)** | Visor integral, YOLO26, ByteTrack, zona, candidatos congelados y puente de revisión. Prueba física, rendimiento, app y validación operativa pendientes. |
| App móvil Flutter | Captura Android parcial en `movil/` | Existe una app que transmite al receptor Python. Ahora incluye un visor de solo lectura HTTPS local del monitor PC; compilación y prueba Android–Windows pendientes. El cliente completo con Auth de Fase 6 y notificaciones push siguen pendientes. `mobile/` es un marcador del plan anterior. |

**Numeración:** la Fase 7 de los entregables actuales corresponde al entrenamiento. La etapa 07 del plan original del monitor correspondía a Flutter; se distinguen ambas actividades para no dar por terminada la app.



## Estructura y documentación

| Ruta | Contenido |
|---|---|
| [backend/](backend/) | Captura, detección YOLO26, zona y receptor Android originales. |
| [fase1/](fase1/) | [Guía](fase1/README.md), [informe técnico](fase1/INFORME_TECNICO_FASE1.md) y [evidencias](fase1/evidencias/INDICE.md). |
| [entregas/arturo/](entregas/arturo/) | Fases 2–3: código, seguimiento, modelos históricos, informes y ZIP de entrega. |
| [entregas/gabriel/](entregas/gabriel/) | Fases 4–5: auditoría de seguimiento, revisión y simulaciones offline. |
| [fase6/](fase6/) | [API y ejecución](fase6/README.md), [Supabase](fase6/SUPABASE.md), [informe técnico](fase6/INFORME_TECNICO_FASE6.md) y evidencias. |
| [fase7/](fase7/) | [Entrenamiento](fase7/README.md), [informe de resultados](fase7/INFORME_TECNICO_FASE7.md), Colab y gráficas. |
| [fase8/](fase8/) | Monitor integral, adaptador API, [guía final de ejecución](fase8/GUIA_CAMARAS_REALES.md), [informe técnico de integración](fase8/INFORME_FASE8_INTEGRACION_GENERAL.md) y [manifiesto SHA-256](fase8/MANIFIESTO_GENERAL_SHA256.json). |
| [movil/](movil/) y [mobile/](mobile/) | App Flutter de captura Android y marcador histórico de planificación. |

Las ramas de trabajo `Joel/fase1-camaras`, `codex/arturo-fase2`, `codex/gabriel-fase4-fase5`, `Joel/fase6-backend`, `Joel/fase7-entrenamiento`, `Joel/integracion-fase6-fase7` y `Joel/fase8-integracion-general` permanecen como referencia histórica. El clon recomendado ahora es **main**. También se conserva la antigua rama `codex/fase7-entrenamiento`.

## Ejecución por componentes

Estos pasos son opcionales para reproducir las entregas originales de manera independiente, no son necesarios si solo se probará el visor integral. Para acceder a todos los informes, ZIP y Flutter, usar un clon completo de `main` (sin las opciones de clon disperso). Para preparar el Python de la base:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
~~~

### Fase 1: cámaras y grabación

Desarrollada por [@joel21212123](https://github.com/joel21212123). El [informe técnico de Fase 1](fase1/INFORME_TECNICO_FASE1.md) reúne arquitectura, resultados históricos, incidencias, reproducción e [índice de las 119 figuras originales con diez capturas seleccionadas](fase1/evidencias/INDICE.md). El Word original queda en custodia privada. EZVIZ fue integrada mediante el puente EZVIZ Studio/OBS y ZeroTier, **no por RTSP directo**; el receptor necesita que la fuente remota autorizada esté activa.

~~~powershell
# Webcam principal
.\.venv\Scripts\python.exe .\backend\etapa_01_camara.py --source 0

# Cámara secundaria o video local
.\.venv\Scripts\python.exe .\backend\etapa_01_fuentes_externas.py --source 1
.\.venv\Scripts\python.exe .\backend\etapa_01_fuentes_externas.py --source "D:\Videos\prueba.mp4"
~~~

Webcam: **S** guarda una foto, **Q** o Esc cierra; hay botones en pantalla. Las capturas quedan en `backend/datos/capturas/`. Las fuentes externas tienen carpetas en `backend/datos/fuentes_externas/`; consultar las opciones del script con `--help`. Para una fuente de red autorizada, configurar su URL localmente en una variable y usar `--source-env`. No guardar URLs con contraseñas en Git. Comprobar permisos, IP, códec, credenciales y que otra aplicación no esté usando la cámara.

### Captura desde Android (opcional)

En la base `main`, iniciar el receptor Python y mantenerlo abierto:

~~~powershell
.\.venv\Scripts\python.exe .\backend\servidor_celular.py
~~~

El servidor muestra una clave temporal y escucha en el puerto **8765**. Utilizar solo en una red privada confiable: transmite HTTP sin cifrado y no es el backend autenticado de Fase 6. No exponer el puerto a Internet.

Con Flutter compatible con el Dart SDK indicado en `movil/pubspec.yaml`, conectar un dispositivo Android autorizado y, en otra terminal:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8\movil
flutter doctor
flutter pub get
flutter devices
flutter run
~~~

Elegir el dispositivo cuando se solicite. En la app indicar la IP privada actual de la computadora y la clave temporal del receptor; no asumir que la IP predeterminada es correcta. Permitir cámara, iniciar transmisión y detener para finalizar el MP4. Los equipos necesitan conectividad autorizada. No compartir la clave ni grabaciones. El código de captura existe, pero no se afirma una nueva compilación ni prueba de teléfono.

### Fases 2 y 3: detección y zona local

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8
.\.venv\Scripts\python.exe -m pip install --upgrade -r .\backend\requirements-ia.txt

.\.venv\Scripts\python.exe .\backend\etapa_02_deteccion.py --source 0 --model yolo26n.pt
.\.venv\Scripts\python.exe .\backend\etapa_03_intrusos.py --source 0 --zone "0.55,0.15,1.0,1.0" --model yolo26n.pt
~~~

**Modelo principal: YOLO26n.** Utilizar el argumento `--model yolo26n.pt` en los comandos anteriores para seleccionar el modelo correcto independientemente del valor predeterminado heredado de los scripts. Instalar una versión de Ultralytics compatible con YOLO26 y descargar los pesos la primera vez. Medir el rendimiento según el equipo.

La zona usa coordenadas normalizadas (izquierda, arriba, derecha, abajo) y estima los pies de la persona. Genera alerta **local**, JPG en `backend/datos/evidencias/` y una línea en `backend/datos/eventos.jsonl`. No realiza identificación individual persistente, ni detección de armas, disparos o caídas; no transmite automáticamente a Fase 6 ni envía avisos al celular.

Pruebas de la base:

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\backend\tests -v
~~~


## Entrega de detección y seguimiento (Arturo)

Conservada en `main`, directorio `entregas/arturo/fase2/`. Fase 3 reutiliza el mismo monitor, entorno y pesos. Los resultados históricos de esta entrega corresponden a YOLOE11s PF + YOLO11n especialista; no se presentan como métricas de YOLO26. Su migración y evaluación con YOLO26 requiere coordinación y una nueva prueba.

Para reproducir la entrega histórica, utilizar un clon completo (no el clon disperso de arranque rápido), en Windows:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8\entregas\arturo\fase2
.\INSTALAR_DEMO.cmd
.\PROBAR_SEGUIMIENTO.cmd
~~~

El instalador permite elegir CPU o CUDA; requiere Python 3.11 e Internet. Su instalación en otra PC no fue validada en la entrega. También se puede descargar el [ZIP histórico de Fase 2](entregas/arturo/SeguridadConVision_FASE2_2026-11-30.zip) y leer `LEEME_ENTREGA.txt`. Para los cambios posteriores de Fase 3 utilizar los archivos actuales en `main`, no asumir que están en ese ZIP.

Para revisión local de riesgos, ejecutar `.\PROBAR_FASE3.cmd` en esa carpeta. Las marcas manuales y predicciones son indicios sujetos a revisión. El análisis integrado de archivos y audio opcional necesita los pesos externos descritos en la guía; Grounding DINO requiere CUDA en ese flujo.

**Evidencia de entrega:** 65 pruebas aprobadas, sesión CUDA de 1.084 cuadros en 120,52 s (8,99 FPS), fotos y MP4 comprobados en la laptop de Arturo. No equivale a precisión general. Las pruebas de armas muestran errores; las cámaras USB/EZVIZ remotas mediante ZeroTier siguen pendientes de autorización y prueba.

- [Guía, código, modelos y ZIP de Arturo](entregas/arturo/README.md)
- [Informe Fase 2 (PDF)](entregas/arturo/fase2/entrega_fase2/INFORME_FASE_2_ENTREGA.pdf)
- [Informe Fase 3](entregas/arturo/fase2/INFORME_FASE_3.md)
- [Conexión remota autorizada](entregas/arturo/fase2/CONEXION_REMOTA_FASE_2.md)


## Fase 6 — Backend real y Supabase

**Funcional y validado desde Windows.** FastAPI local con Supabase Auth, Data API, PostgreSQL y Storage privado. Seis tablas operacionales aisladas de los datasets, veinte políticas RLS, roles por sede, revisión humana y auditoría. No necesita GPU.

Para probar el backend de forma independiente:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8\fase6
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\iniciar.ps1
~~~

El script crea `fase6/.venv` y arranca Uvicorn en **http://127.0.0.1:8086/docs**. Mantener esa terminal abierta. No exponer la API directamente a Internet. La clave publicable ya forma parte de la configuración; los permisos dependen de una cuenta Auth y su membresía. No repetir migraciones ni compartir contraseñas de administrador.

En otra terminal:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8\fase6
.\.venv\Scripts\python.exe scripts\verificar_conexion.py
~~~

Ingresar la cuenta individual. La prueba de lectura requiere rol admin para auditoría; otros miembros pueden usar las rutas autorizadas en Swagger. La contraseña no se muestra al escribir. No compartir tokens.

**Prueba integral 02/12/2026:** `scripts/verificar_flujo_real.py` aprobó **7/7** en la Dell: cámara técnica, evento, idempotencia, imagen privada con SHA256, bloqueo sin token, revisión versionada y auditoría. SQL corroboró un evento único descartado v2, un PNG de 3.567 bytes y cuatro acciones de auditoría. Sin detección de cámara ni alerta operativa. Solo repetir este verificador en una sede administrada y con autorización explícita (`CONFIRMAR`); crea o reutiliza registros técnicos en la base real.

- [Guía de API y ejecución](fase6/README.md)
- [Instalación y seguridad Supabase](fase6/SUPABASE.md)
- [Informe técnico de cierre Fase 6](fase6/INFORME_TECNICO_FASE6.md)
- [Evidencia de flujo 7/7](fase6/evidencias/flujo_windows_real.json)


## Fase 7 — Entrenamiento y evaluación

Código, cuadernos, evidencias y documentación de origen en `fase7/`. Se entrenaron y evaluaron candidatos para agresión física, objetos compatibles con armas, caída/desplome, sonido compatible con disparo y reglas de zona. Los modelos son experimentales: no diagnostican infartos, no confirman robo u homicidio ni infieren edad infantil.

### Ejecutar en Colab

1. Obtener acceso autorizado a los datasets privados de entrenamiento (Supabase/Drive), separado de los usuarios de la app.
2. Descargar o importar [ENTRENAR_COLAB.ipynb](fase7/ENTRENAR_COLAB.ipynb) en Google Colab y usar [V2](fase7/ENTRENAR_COLAB_V2.ipynb) después de V1.
3. Seleccionar GPU T4 si está disponible o CPU como alternativa; montar Drive y ejecutar en orden las instrucciones de [continuación en Colab](fase7/CONTINUAR_COLAB.md). El acceso de lectura temporal caduca; renovar siguiendo la [guía Supabase Fase 7](fase7/SUPABASE_FASE7.md).
4. Verificar SHA256; conservar cachés, pesos e informes privados. No es necesario reentrenar para ejecutar la Fase 6 ni probar los candidatos congelados de Fase 8.

### Resultados documentados

| Ensayo | Resultado relevante | Decisión |
|---|---|---|
| R3D-18 inicial | 269 clips elegibles; test: precisión 75 %, recall 84 %, 7 FP y 4 FN | Experimental |
| R3D-18 V2 con AIRTLab | 230 clips adicionales; recall histórico cayó de 84 % a 44 % | No integrar para operación |
| Audio SESA, ventanas | 19/21 positivos, 5/84 negativos con alarma | Experimental |
| Caídas CAUCAFall / GMDCSA, ventanas | 9/10 y 2/10 FP; 26/32 y 5/32 FP, respectivamente | Experimental |
| Armas UCLM, grabaciones completas | 16/16 positivas con alarma temporal, pero 10/10 negativas con alarma (9/10 con persistencia) | No integrar para operación |

La evaluación final procesó 215 archivos en 238,04 s de GPU; el informe contiene **32 gráficas**. Datasets y pesos permanecen en Supabase/Drive privados, separados de eventos operacionales. Las métricas por clip, cuadro o ventana no acreditan vigilancia real.

- [Guía completa Fase 7](fase7/README.md)
- [Informe técnico, métricas y gráficas](fase7/INFORME_TECNICO_FASE7.md)
- [Preparación y compresión de videos](fase7/VIDEOS_NUBE_FASE7.md)
- [Contrato experimental Fase 8](fase7/CONTRATO_INTEGRACION_FASE8.md)



## Pruebas y tareas pendientes

| Grupo de integración | Pruebas aprobadas |
|---|---:|
| Fase 6 (backend) | 58/58 |
| Fase 7 (correlación) | 12/12 |
| Fases 4–5 (Gabriel, simulaciones locales) | 25/25 |
| Fase 8 (integración, rendimiento, riesgo/audio, contexto, móvil y facial) | 100/100 |
| **Total seleccionado** | **195/195** |

Los registros de pruebas se conservan en [fase8/](fase8/) junto al [informe de integración](fase8/INFORME_FASE8_INTEGRACION_GENERAL.md). No equivalen a una prueba física de cámaras ni a un 100 % de precisión. La comprobación histórica de la Fase 6 (7/7) es una prueba separada sobre Supabase real.

1. Probar cámaras autorizadas, ventana ampliable, seguimiento, reconexión y FPS en Windows.
2. Evaluar cada candidato con clips autorizados nuevos, incluidas escenas normales. Medir falsos positivos, omisiones y latencia.
3. Comprobar cruces de zona, prevalidación, envío autorizado de evidencia y revisión humana.
4. Completar el cliente móvil autenticado, historial y notificaciones; validar seguridad multiusuario y retención.
5. Evaluar despliegue, múltiples cámaras, HTTPS, estabilidad y rendimiento antes de uso operativo.

## Acceso del equipo

1. El propietario concede acceso al repositorio privado; cada integrante utiliza su cuenta GitHub.
2. El responsable crea o invita cuentas individuales de Supabase Auth para quienes utilicen la API y asigna una membresía a su sede.
3. Cada integrante clona `main` y ejecuta el servicio local. Los permisos se verifican en la base remota, sin dar a todos acceso al panel administrador.

| Rol | Permisos en su sede |
|---|---|
| `admin` | Registrar cámaras, registrar y revisar eventos/evidencias, consultar auditoría. |
| `operator` | Registrar y revisar eventos y evidencias. |
| `viewer` | Consultar cámaras, eventos y evidencias autorizadas. |

Preferir permisos mínimos. La clave publicable ya está configurada en el cliente; **no colocar contraseñas, JWT, claves secretas, service_role, URLs RTSP con credenciales ni accesos privados de entrenamiento en Git**. Las cuentas de GitHub, del panel Supabase y de la aplicación son distintas.


## Privacidad y seguridad

Usar exclusivamente cámaras, datos y espacios autorizados. Guardar evidencias necesarias, proteger accesos, considerar consentimiento, avisos y retención limitada. No exponer servicios de prueba directamente a Internet. Mantener credenciales fuera de Git y respetar las licencias de datasets y modelos. Cualquier indicador de evento requiere revisión humana y validación operativa.

Documentación oficial: [OpenCV](https://docs.opencv.org/) · [YOLO26](https://docs.ultralytics.com/models/yolo26/) · [FastAPI](https://fastapi.tiangolo.com/) · [Flutter](https://docs.flutter.dev/) · [Supabase](https://supabase.com/docs) · [Licencia Ultralytics](https://www.ultralytics.com/license).


## Integrantes

Equipo de investigación y desarrollo (Ingeniería de Sistemas, Piura, 2026). Nombres según la portada del trabajo de investigación formativa.

| Integrante | Responsabilidad |
|---|---|
| Aponte Porras, Jordan Jose | Exposición y sustentación del proyecto ante el docente. |
| Castro Palacios, Daniel Jair | Cámaras de seguridad: apoyo en fuentes de video, equipos de vigilancia y pruebas de integración. |
| Cordova Rios, Gabriel de Jesus | Responsable de las Fases 4 (seguimiento) y 5 (análisis de riesgos complejos). |
| Flores Riofrio, Arturo Joseloy | Responsable de las entregas de Fases 2 y 3, con avances de seguimiento en su rama. |
| Saldaña Peralta, Cristopher Joel ([`@joel21212123`](https://github.com/joel21212123)) | Responsable de Fase 1 (captura e informe), Fase 6 (backend), Fase 7 (entrenamiento) y Fase 8 (integración general de las fases 1–8). |

Las responsabilidades identifican las entregas asignadas al equipo. Los avances experimentales y las pruebas pendientes no se consideran módulos operativos definitivos.
