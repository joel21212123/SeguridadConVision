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

El panel muestra el video, objetos de YOLO26, IDs ByteTrack, indicios experimentales de agresión/caída/objeto tipo arma, cruce de zona y audio. Cuando un candidato supera su umbral congelado, la tarjeta muestra **INDICIO - REVISAR** en rojo. Los indicios no permiten distinguir de forma validada un deporte de una agresión ni una postura de una lesión. Un cruce de zona configurada no confirma robo. Las salidas de IA son únicamente experimentales, no se envían a Supabase.

Los candidatos temporales en vivo necesitan una ventana de unos seis segundos con cuadros únicos. La caída exige 32; si hay menos cobertura se informa insuficiente y no se inventa resultado. Agresión necesita 16. La inferencia se realiza en trabajadores separados con colas limitadas; si se atrasa se descarta trabajo pendiente y se muestra un resultado vencido o sin resultado reciente. El uso simultáneo de modelos puede ser lento en CPU. Para una primera prueba en la Dell:

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --device cpu --etapas caidas agresion --sin-objetos --duracion 180
~~~

Luego activar objetos y armas si el equipo lo permite. La opción `--guardar-resultados` guarda scores locales, no imágenes. El visor actual no envía notificaciones push.

### Rendimiento en vivo (Dell / equipo con GPU)

El visor conserva siempre el último fotograma recibido. La vista de IA aparece en una miniatura del fotograma analizado con su antigüedad; nunca se dibujan cajas antiguas sobre personas de otro fotograma. El video y los FPS de inferencia se muestran por separado. Los límites son objetivos, no FPS medidos ni garantizados.

| Perfil | Detector general | Visor (objetivo) | Candidatos temporales |
|---|---:|---:|---|
| `auto` | Según dispositivo | Según dispositivo | Ligero en CPU, equilibrado si PyTorch reconoce CUDA |
| `ligero` | 320 px / hasta 1.5 FPS | 14 FPS | Rotación entre los modelos activos, nueva ventana de 6 s por turno; objetivo de envío 8 s |
| `equilibrado` | 416 px / hasta 3 FPS | 20 FPS | Intenta todos los candidatos por ventana, con descarte de trabajo atrasado |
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

En un equipo con GPU compatible y CUDA funcional, cambiar a `--perfil equilibrado` para intentar todos los candidatos en cada ventana. Si aun así hay saturación, volver a ligero. La IA temporal conserva sus pesos, umbrales y tamaños de muestra; el perfil ligero reduce frecuencia y puede omitir eventos breves. **No es detección simultánea continua de todos los riesgos ni garantía de respuesta inmediata.** Si una ventana supera la antigüedad admisible, aparece como vencida, no como alerta actual. El modo equilibrado también omite trabajo obsoleto si no alcanza. No se inventan cuadros o resultados.

Para diagnosticar solo la cámara y detector sin cargar los candidatos:

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil ligero --duracion 120
~~~

Si los FPS de video son bajos incluso sin candidatos, comprobar señal, ancho de banda y fuente. Usar subflujo de baja resolución autorizado si la cámara lo ofrece, sin exponer credenciales; la menor resolución puede ocultar objetos distantes. Para comparar, se permite `--imgsz 416 --fps-objetos 2 --fps-visor 18 --hilos 3`; no aumentar todo a la vez. Comprobar uso de CPU/GPU, FPS de video/IA y segundos de inferencia en consola. No es necesario volver a entrenar ni reinstalar para actualizar el código.

### Audio experimental opcional

OpenCV no entrega audio de la cámara. Solo si hay entrada de audio autorizada, listar dispositivos y seleccionar su índice:

~~~powershell
& $py -c "import sounddevice as s; print(s.query_devices())"
# Agregar --microfono NUMERO al comando del visor integral.
~~~

Se procesa PCM mono a 16 kHz por ventanas de cuatro segundos con el candidato congelado. El micrófono es independiente de la cámara; no atribuir sonidos a personas ni vincularlos automáticamente. No se conserva audio crudo excepto un archivo temporal que se elimina al salir normalmente. Sin entrada válida, el panel indica que no hay audio habilitado.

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
