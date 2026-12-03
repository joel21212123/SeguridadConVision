# Informe técnico — Fase 1: adquisición, transmisión y almacenamiento de video

**Proyecto:** Seguridad con Visión (SCV)  
**Código documental:** SCV-INF-F01 · **Versión:** 1.3 (edición técnica para GitHub)  
**Informe original:** 19 de octubre de 2026, versión 1.1, con 119 figuras.  
**Responsable de la implementación y del informe original:** [@joel21212123](https://github.com/joel21212123), integrante del equipo.  
**Actualización documental:** 2 de diciembre de 2026 (Perú).  
**Estado:** implementación concluida para el alcance funcional de Fase 1; pruebas de rendimiento y una evidencia local de MP4 pendientes.

[README principal](../README.md) · [Índice de evidencias](evidencias/INDICE.md) · [Manifiesto de integridad](MANIFIESTO_SHA256.json)

## 1. Resumen ejecutivo

La primera fase estableció la infraestructura de captura sobre la que se desarrollan las funciones de visión artificial de Seguridad con Visión. Se integraron cuatro fuentes: webcam local, teléfono Android, webcam USB en otra vivienda y cámara de vigilancia EZVIZ H8c Pro 2K en otra vivienda. Se utilizó Python/OpenCV como receptor común, Flutter para el teléfono y ZeroTier para comunicar equipos remotos autorizados.

El informe original registra ocho casos funcionales validados, un caso de medición de rendimiento pendiente y un caso de grabación local sin evidencia adjunta. La cámara EZVIZ se pudo recibir mediante **EZVIZ Studio → OBS Virtual Camera → emisor Python HTTP/MJPEG → ZeroTier → receptor OpenCV**; no se demostró acceso RTSP directo para ese equipo. Se obtuvieron fotografías y videos en las pruebas de Android y fuentes remotas, y fotografías de la webcam local.

Esta edición conserva lo comprobado en octubre, contrasta los comandos con la base disponible en `main` y selecciona evidencias originales aptas para compartir con el equipo. No es una nueva ejecución de los ensayos ni una certificación de producción.

## 2. Objetivos y alcance

**Objetivo general:** construir un subsistema de adquisición, recepción, visualización y almacenamiento de video de fuentes heterogéneas que pueda alimentar después modelos de IA.

Objetivos específicos:

- Acceder a cámaras locales y producir fotografías JPEG.
- Transmitir fotogramas de Android al receptor Python, mostrar la señal y finalizar grabaciones MP4.
- Recibir video de una webcam USB en otra vivienda usando una red privada autorizada.
- Incorporar una cámara de seguridad EZVIZ mediante una ruta de captura alternativa cuando RTSP directo no entrega video.
- Verificar la creación de evidencias y registrar los errores, las soluciones y los límites.

La fase no incluye inferencia YOLO26, seguimiento individual, clasificación de comportamientos de riesgo, autenticación de usuarios de la aplicación final, auditoría ni avisos push. Esas funcionalidades corresponden a otras fases.

## 3. Arquitectura implementada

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

### 3.1 Componentes y entorno

| Componente | Tecnología o recurso | Función |
|---|---|---|
| Equipo de desarrollo | Windows, VS Code, Python 3.11.9 (histórico), entorno `.venv` | Entorno local y depuración. |
| Captura y procesamiento | OpenCV, NumPy | Apertura de fuentes, fotogramas, visualización, fotografías y video. |
| Aplicación | Flutter, Dart, paquetes `camera` y `http`; dispositivo Android 16 (histórico) | Permiso de cámara, vista previa, envío y control de transmisión. |
| Servidor móvil | Python HTTP, puerto 8765, clave temporal | Recepción y conversión de fotogramas, captura y grabación. |
| Red remota | ZeroTier | Conectividad privada entre viviendas. |
| Puente EZVIZ | EZVIZ Studio + OBS Studio (cámara virtual) | Captura indirecta de la vista autorizada de la cámara. |
| Persistencia | JPEG, MP4 | Evidencias locales para posterior análisis; aún sin base de datos central. |

### 3.2 Correspondencia con el código del repositorio

La referencia de código comprobada es [la base de main del 2 de diciembre de 2026](https://github.com/joel21212123/SeguridadConVision/tree/1b9a4ccf777ccd8314ade5b359b2d05e0d18a64a). Los scripts del emisor remoto experimental no se presentan como parte del receptor ni como código confirmado disponible en esta rama.

| Archivo | Responsabilidad |
|---|---|
| [backend/etapa_01_camara.py](../backend/etapa_01_camara.py) y [backend/camara.py](../backend/camara.py) | Cámara local y captura JPEG; controles de teclado y ratón. |
| [backend/etapa_01_fuentes_externas.py](../backend/etapa_01_fuentes_externas.py) | USB por índice, URL de video compatible o archivo; fotograma, foto, grabación y reintento de conexión. |
| [backend/servidor_celular.py](../backend/servidor_celular.py) | Servidor local, recepción y gestión de grabación móvil (puerto 8765). |
| [movil/lib/main.dart](../movil/lib/main.dart) | App de cámara Android; envía desde la cámara seleccionada y detiene la sesión. |
| [movil/pubspec.yaml](../movil/pubspec.yaml) y [movil/test/widget_test.dart](../movil/test/widget_test.dart) | Dependencias Flutter y prueba básica de creación de la app. |

El servidor móvil crea una clave al arrancar y exige el encabezado `X-Camera-Key` en solicitudes POST; `GET /health` comprueba disponibilidad. Las rutas `/start`, `/frame`, `/stop`, `/snapshot` y `/captura` permiten iniciar, recibir, finalizar y obtener imágenes. Se convierten formatos de cámara YUV a BGR para OpenCV. La app no transmite audio; limita los intentos de envío de fotogramas a intervalos de 200 ms. El servidor configura 5 FPS y límite de 120 s de grabación. Son parámetros de diseño, **no mediciones de FPS efectivo o latencia**. El receptor externo utiliza 640 × 480 como dimensiones solicitadas, 10 FPS de escritura y 120 s por defecto; admite modificar esos parámetros. No se garantiza la resolución nativa de la EZVIZ.

## 4. Implementación y evidencias

> **Criterio de presentación.** Los comandos se muestran en bloques PowerShell; las salidas históricas se transcriben en bloques de terminal, y la estructura de archivos en formato de árbol. Las transcripciones abrevían rutas absolutas y omiten líneas repetidas o datos privados cuando corresponde. No son ejecuciones nuevas. Solo se muestran imágenes cuando aportan evidencia visual que no puede sustituirse por texto. Las capturas originales seleccionadas se conservan mediante enlaces.

### 4.1 Webcam local

Se preparó Python y se instalaron las dependencias de captura. Durante la primera prueba, el visor de OpenCV mostraba una imagen verde pese a haber abierto la cámara. Se revisaron la inicialización, el dispositivo y el backend de captura. Tras corregir el problema de visualización y el guardado de fotografías, se verificaron los controles del visor.

**Incidencia — imagen verde (figura 008)**

<img src="evidencias/008-webcam-imagen-verde.jpg" alt="Ventana de cámara con imagen verde de 640 por 480" width="480">

La figura demuestra el fallo visual de la adquisición inicial, no un resultado satisfactorio.

**Corrección — visualización operativa (figura 021)**

<img src="evidencias/021-webcam-operativa-rostro-oculto.jpg" alt="Visor de webcam con imagen, resolución 640 por 480 y botones Guardar y Salir; rostro oculto" width="480">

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

Evidencias de respaldo: [figura 008](evidencias/008-webcam-imagen-verde.jpg) · [figura 021](evidencias/021-webcam-operativa-rostro-oculto.jpg) · [figura 022](evidencias/022-webcam-jpeg.jpg).

### 4.2 Teléfono Android y receptor Python

Se creó la aplicación Flutter, se declararon permisos de cámara y red y se verificó el servidor desde Windows y el teléfono. El desarrollo avanzó del envío de imágenes al envío de fotogramas y grabación MP4, con cierre del archivo al detener la transmisión.

Se corrigió una incidencia de compilación Gradle/Kotlin y la referencia de una prueba obsoleta del proyecto Flutter.

#### 4.2.1 Verificación del código Flutter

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

#### 4.2.2 Recepción de video y grabación MP4

**Evidencia visual — receptor Android (figura 070)**

<img src="evidencias/070-android-video-rostro-oculto.jpg" alt="Visor de video Android con controles de foto, salida e indicador REC de 35 fotogramas; rostro oculto" width="520">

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

Evidencias de respaldo: [figura 064](evidencias/064-flutter-analyze.jpg) · [figura 065](evidencias/065-flutter-test.jpg) · [figura 070](evidencias/070-android-video-rostro-oculto.jpg) · [figura 073](evidencias/073-android-mp4-ip-oculta.jpg).

### 4.3 Webcam USB remota

En la PC colaboradora se ejecutó un emisor Python HTTP/MJPEG conectado a una webcam USB. Se utilizó ZeroTier y el puerto TCP 8770 para recibir su señal desde otra vivienda. Se diagnosticó un conflicto de reglas de Firewall de Windows que impedía el acceso remoto. Se consiguió conectividad y se probó captura y almacenamiento. La configuración permanente de firewall debe mantener solo la excepción mínima necesaria y no desactivar la protección general.

**Salida histórica — recepción de fuente externa (figura 089)**

~~~text
[FUENTE] red | Nombre: webcam_amigo
[INFO] Las credenciales y URL no se muestran.
[FOTO] backend/datos/fuentes_externas/capturas/foto_20261018_221806_628692.jpg
[VIDEO] Grabando: backend/datos/fuentes_externas/videos/video_20261018_221810_604354.mp4
~~~

**Resultado:** el receptor registra una fotografía y el inicio de grabación desde una fuente de red. La finalización MP4 se reporta en el informe original (P04–P05); la salida por sí sola no certifica la reproducción del archivo.

Evidencia de respaldo: [figura 089](evidencias/089-usb-remota-archivos.jpg).

### 4.4 Cámara EZVIZ H8c Pro 2K remota

No se consiguió un flujo RTSP nativo utilizable durante los intentos: se observaron problemas de autenticación y conectividad al puerto 554. La disponibilidad de otro puerto no demuestra compatibilidad con RTSP u ONVIF. Se adoptó la alternativa verificable: visualizar la cámara en EZVIZ Studio, capturar su ventana con OBS Studio y activar OBS Virtual Camera. Se identificó la cámara virtual como índice 1 en el equipo emisor de la prueba; el índice puede variar.

Un emisor Python llevó ese flujo por la red privada hasta el receptor, utilizando el puerto 8771. Se comprobó conectividad TCP, visualización y producción de JPEG/MP4. Se necesita mantener activos los programas del puente; la sesión de navegador simultánea podía bloquear el emisor de prueba. No es una integración nativa ni autónoma con la cámara.

#### 4.4.1 Conectividad de la red privada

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

#### 4.4.2 Almacenamiento de evidencias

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

Evidencias de respaldo: [figura 114](evidencias/114-ezviz-tcp-red-oculta.jpg) · [figura 117](evidencias/117-ezviz-archivos.jpg).

## 5. Matriz de pruebas históricas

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

**Balance:** 8 casos validados según pruebas reportadas, 1 pendiente y 1 pendiente de evidencia. Este conteo describe la cobertura de la matriz, no la precisión de un modelo de IA ni un porcentaje de fiabilidad operativa. Los resultados de la edición original no fueron repetidos durante esta actualización documental. Las 119 figuras se agrupan en el [índice de evidencias](evidencias/INDICE.md).

## 6. Reproducción con el código disponible

Seguir la [instalación de main](../README.md#instalación-y-ejecución-en-windows), usando Windows, Python 3.11 y `D:\Proyectos\SeguridadConVision-Base` (o la carpeta existente). Los comandos siguientes se verificaron contra la interfaz de los scripts; no son una nueva prueba sobre hardware real.

### 6.1 Cámara local y fuentes externas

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

### 6.2 Android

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

### 6.3 Archivos de salida

| Prueba | Carpeta relativa |
|---|---|
| Webcam local | `backend/datos/capturas/` |
| Teléfono, imágenes | `backend/datos/capturas_celular/` |
| Teléfono, videos | `backend/datos/videos_celular/` |
| Fuentes externas, imágenes | `backend/datos/fuentes_externas/capturas/` |
| Fuentes externas, videos | `backend/datos/fuentes_externas/videos/` |

Los archivos de prueba quedan en el disco donde se clonó el proyecto (D: en el entorno original). Verificar que cada JPEG se abre y que cada MP4 se reproduce después de detener la sesión; guardar datos sensibles fuera del repositorio.

## 7. Incidencias, soluciones y riesgos residuales

| Incidencia | Solución histórica | Riesgo residual / verificación |
|---|---|---|
| Webcam con pantalla verde | Ajustes en selección/inicialización del dispositivo y backend OpenCV. | Probar diferentes cámaras y controladores. |
| Fallo al guardar fotografía | Revisión de ruta, creación de carpeta y resultado de escritura. | Verificar permisos y espacio en disco. |
| Gradle/Kotlin y test Flutter obsoleto | Ajuste de configuración; corrección de la prueba. | Revalidar en Android y versión de herramientas actual. |
| MP4 móvil no finalizado | Finalización de sesión y liberación de escritor. | Comprobar reproducibilidad ante pérdida de red y cierre abrupto. |
| Firewall bloquea emisor USB | Diagnóstico TCP y corrección del conflicto durante el ensayo. | Reglas restringidas; comprobar estado final del firewall. |
| EZVIZ RTSP no entrega video | Puente EZVIZ Studio/OBS; no se fuerza el acceso RTSP. | Dependencia de aplicaciones y sesión activa, calidad y latencia variables. |
| Receptor sin argumentos de fuente | Uso de `--source` o `--source-env`. | Evitar registrar URL, clave o datos sensibles. |

## 8. Seguridad, privacidad y limitaciones

- Capturar únicamente cámaras y espacios autorizados; informar a las personas, minimizar grabaciones y limitar acceso y retención.
- Usar redes privadas, no abrir puertos directamente a Internet ni desactivar firewall de forma general. HTTP/MJPEG y el receptor móvil no incorporan TLS propio.
- Mantener secretos, direcciones privadas, credenciales de cámara y claves de sesión fuera de Git. Rotar claves expuestas en capturas antiguas.
- Configurar OBS para la ventana autorizada, evitando ventanas privadas y contenido de terceros.
- No confundir la clave temporal de cámara (Fase 1) con Supabase Auth y los roles de Fase 6. Las sesiones de cámara y los eventos de la API todavía no se encuentran integrados operativamente.
- No se dispone de mediciones sistemáticas de latencia, pérdida de fotogramas, FPS efectivo, ancho de banda, uso de CPU o estabilidad prolongada. Los FPS configurados no equivalen a FPS medidos.

## 9. Continuidad y mejoras previstas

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

## 10. Conclusiones

La Fase 1 demostró viabilidad funcional de captura local y remota, transmisión móvil y almacenamiento de evidencias audiovisuales en el entorno de pruebas. La integración indirecta de EZVIZ resolvió una necesidad concreta sin presentar como resuelto el RTSP nativo. Esta base permite incorporar visión artificial con YOLO26 en las siguientes fases y un backend de gestión; no corresponde afirmar que toda la solución de vigilancia integrada ya esté validada.

**Control documental:** la versión 1.3 es editable en Markdown. Se conserva el informe Word original de forma privada; las transcripciones de consola y estructuras de archivos están diferenciadas de las imágenes visuales. Las diez figuras seleccionadas se explican en el índice; dos presentan el rostro oculto y dos los datos de red ocultos. Se deben completar los datos de curso, docente, integrantes y firmas cuando el equipo confirme la portada definitiva.
