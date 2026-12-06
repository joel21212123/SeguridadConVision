# Fase 8 — Prueba integral con cámaras y modelos entrenados

**Estado: integración de código y pruebas de contrato.** Visor operativo preparado para la prueba física, con candidatos experimentales separados. No es un sistema certificado ni una garantía de detectar delitos o emergencias. La prueba en Windows se debe hacer con cámara autorizada.

## 1. Arranque rápido en Windows, en D:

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

## 2. Probar la cámara y el visor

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

## 3. Visor integral: detección y modelos entrenados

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

El **entrenamiento contextual V3** está preparado en [CONTEXTO_V3.md](../fase7/CONTEXTO_V3.md): clases de tránsito, ingreso normal, interacción física, agresión, acceso forzado y asalto anotado, con un cuaderno Colab. No se ha entrenado un nuevo peso contextual; se requieren intervalos anotados autorizados, particiones por fuente y evaluación independiente. El candidato futuro se carga con `--contexto-peso` y `--contexto-sha256`, reutilizando R3D de agresión.

### Visor móvil Android de solo lectura

Instalar la dependencia opcional y arrancar el monitor con la IPv4 privada de esta PC:

~~~powershell
& $py -m pip install -r .\fase8\requirements-movil.txt
$pc = Read-Host "IPv4 privada real de esta PC"
& $py .\fase8\monitor_integral.py --source 0 --device auto --perfil ligero --movil-host $pc --movil-port 8766 --duracion 1800 --guardar-resultados
~~~

En el teléfono, elegir **Ver cámara en vivo** e introducir IP, puerto, código efímero y huella TLS SHA-256 que imprime la consola. La app presenta la imagen del monitor (hasta 2 FPS), estados, recuentos, audio clasificado y últimos episodios. Es de solo lectura y no expone Supabase; no habilitar puertos en Internet. Para otra cámara, utilizar una instancia y puerto distintos; una sesión sirve una fuente.

[Preparación, compilación APK e instrucciones de emparejamiento](../movil/MONITOR_EN_VIVO.md). HTTPS local y autenticación están probados en loopback. Flutter no está instalado en este entorno; el APK y la prueba física Android–Windows están pendientes.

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

### Revisión de clips con la metodología Fase 7

Además del modo en vivo, `evaluar_clip_experimental.py` reutiliza los extractores de la evaluación congelada sobre clips autorizados y genera un JSON local. Ejemplo para caída y armas:

~~~powershell
& $py .\fase8\evaluar_clip_experimental.py --base-pesos .\fase8\datos\pesos --video "D:\Videos\prueba.mp4" --etapas caidas armas --device auto --salida .\fase8\datos\evaluacion_01.json
~~~

Para agresión agregar `--etapas agresion --peso-agresion .\fase8\datos\pesos\resultados\20261202_060546_156405\candidato_r3d_head.pt` (clip de máximo 20 s). Para audio, proporcionar `--audio "D:\Videos\prueba.wav" --etapas audio` (PCM mono 16 kHz). En ninguno de los modos se modifica el entrenamiento ni se envían predicciones.

## 4. Flujo técnico real de zona con backend Fase 6

Los cruces observados de zona son el único tipo habilitado por este adaptador. Requiere cámara registrada y revisión. Las predicciones experimentales de agresión, caída, arma y audio se mantienen aisladas.

**Terminal A:** iniciar Fase 6 real. Si ya está iniciada en la Dell en su clon anterior, conservarla; no se repiten migraciones.

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8\fase6
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\iniciar.ps1
~~~

**Terminal B:** desde la raíz de la rama, con Python de Fase 6 (no el entorno de IA):

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase8
$apiPy = (Resolve-Path .\fase6\.venv\Scripts\python.exe).Path
& $apiPy .\fase8\puente_api.py camaras
~~~

Se solicita el correo y contraseña de Supabase Auth de la aplicación, sin mostrar la contraseña. Copiar UUID de la sede y cámara que corresponda a la fuente autorizada. Si falta la cámara, un admin puede crearla con `registrar --sede UUID --nombre "Camara autorizada" --codigo C01`; solicita CONFIRMAR, no comparte claves.

Desde el entorno de visión, ejecutar monitor integral o monitor de cámara añadiendo `--camara UUID_CAMARA --zona "0.55,0.15,1.0,1.0"` a la fuente en vivo. Para guardar una fotografía local autorizada al cruce, añadir `--guardar-foto`. No guardar imágenes si no corresponde. Se imprimirá la ruta a `eventos.jsonl`. La regla exige ver el mismo ID tiempo fuera y después dentro de la zona; las oclusiones, distancia y pérdida de seguimiento pueden impedir detectar cruces. El tiempo es recepción aproximada en el equipo, no reloj del sensor.

Prevalidar sin escribir en Supabase:

~~~powershell
$archivo = Read-Host "Ruta a eventos.jsonl de la sesión"
$camara = Read-Host "UUID de la cámara usada"
& $apiPy .\fase8\puente_api.py importar $archivo --camara $camara
~~~

Solo cuando se tenga autorización para registrar esos cruces reales, ejecutar con `--enviar`; requiere autenticación, comprobar la cámara de la sede y escribir CONFIRMAR. No incluir un clip de YouTube ni datos simulados.

~~~powershell
$sede = Read-Host "UUID de la sede"
& $apiPy .\fase8\puente_api.py importar $archivo --camara $camara --sede $sede --enviar
& $apiPy .\fase8\puente_api.py eventos --sede $sede
~~~

Añadir `--fotografias` a la prevalidación y envío exclusivamente si las imágenes locales están autorizadas. El adaptador valida binario JPEG, SHA256, límites y rutas antes de enviar. No reenvía automáticamente. Puede revisar en `/docs` o usar `puente_api.py revisar --evento UUID --estado descartado` tras comprobarlo. Las escrituras quedan auditadas; un error detiene el lote y los IDs se conservan para reintentar.

## 5. Pruebas y alcances

- Unir módulos no valida una precisión del 100 %. No se simularon peleas o caídas peligrosas para demostrar resultados. Usar videos autorizados/escenas seguras.
- Fase 4/5 de Gabriel sigue siendo prototipo offline: tests de IDs y revisión; no confundir sus eventos ficticios con registros reales.
- Candidato de armas: falsas alarmas en 10/10 grabaciones negativas del corpus UCLM en evaluación por grabación. No habilitar vigilancia.
- CAUCAFall: 8/10 caídas detectadas por clip, 0/10 negativos con alarma en test pequeño; dos caídas hacia delante omitidas. Ventanas cambian el rendimiento.
- R3D-18 V1: candidato académico; no distingue de forma validada deporte de agresión real. Audio: requiere captación válida.
- La app móvil original, notificaciones y despliegue integral siguen pendientes. Una cámara por proceso; probar rendimiento antes de usar varias.

[Informe técnico y pruebas de esta integración](INFORME_FASE8_INTEGRACION_GENERAL.md).

## Ampliación del 5 de diciembre de 2026

[Detección rápida y verificación facial voluntaria](FACIAL_Y_RENDIMIENTO.md): perfil rápido, medidores de inferencia y latencia de recepción; módulo facial local privado y opcional. No usar reconocimiento en cámaras de calle.
