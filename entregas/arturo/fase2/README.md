# Entrega local de Fase 2 - 30/11/2026

La demo actual incluye deteccion combinada y seguimiento ByteTrack con IDs temporales.
Ejecutar `PROBAR_SEGUIMIENTO.cmd` en el entorno ya instalado; en otra PC consultar
`INSTALAR_DEMO.cmd`. La instalacion en otra PC no esta validada.

Informe vigente: [INFORME_FASE_2.md](INFORME_FASE_2.md).
Documento para el equipo: [Informe PDF](entrega_fase2/INFORME_FASE_2_ENTREGA.pdf).
La verificacion del 30/11 completo 65 pruebas y una sesion de webcam de 120,52 s,
1084 cuadros, 8,99 FPS, con fotos y MP4 comprobados. La deteccion sigue teniendo
limitaciones; estos resultados no certifican precision universal ni armas/violencia.
La conexion y validacion de camaras de companeros por ZeroTier sigue pendiente.

El contenido siguiente conserva la descripcion inicial del proyecto.

# Seguridad con Visión — base ejecutable por etapas

## Estado honesto

- **Etapa 01 (implementada):** abre webcam, vídeo o cámara RTSP y permite guardar una fotografía.
- **Etapa 02 (implementada):** detecta objetos con YOLO11n y muestra cajas en el vídeo.
- **Etapa 03 (implementada):** detecta personas en una zona rectangular, crea alertas *locales*, guarda imagen y añade un evento JSONL.
- **Etapas 04–08 (pendientes):** seguimiento por identidad, detección de riesgos complejos, API, base de datos, aplicación Flutter y despliegue.

El código de las tres primeras etapas está escrito y validado sintácticamente; sus reglas tienen pruebas unitarias. Para demostrar el resultado completo con webcam y YOLO hay que instalar dependencias y probarlo en **tu Windows, con tu cámara**. No se garantiza detectar todas las situaciones ni se considera un sistema certificado de seguridad.

## 1. Preparar Python / VS Code (Windows 11)

Instala preferentemente Python **3.11** de 64 bits para un entorno reproducible. En **PowerShell**:

```powershell
cd D:\Proyectos
# Descomprime SeguridadConVision.zip aquí para tener D:\Proyectos\SeguridadConVision
cd .\SeguridadConVision
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

La instalación puede requerir conexión a internet. Si `py -3.11` no existe, comprueba las versiones instaladas con `py -0p` y agrega Python 3.11. No es necesario activar el entorno porque siempre usamos el ejecutable de `.venv`.

Abre esta carpeta en VS Code con **File > Open Folder**. Selecciona el intérprete `.venv\Scripts\python.exe` en **Python: Select Interpreter**.

## 2. Primera prueba: cámara

```powershell
.\.venv\Scripts\python.exe .\backend\etapa_01_camara.py --source 0
```

- Abre una ventana mostrando el vídeo. **S** guarda una foto en `backend/datos/capturas/`; **Q** sale.
- Si tienes una cámara USB adicional, prueba `--source 1`.
- Para vídeo local, usa `--source "D:\Videos\prueba.mp4"`.
- Para cámara IP, usa `--source "rtsp://usuario:clave@IP:554/ruta"`, reemplazando la ruta por la **real** del fabricante. No compartas estas credenciales, ni subas URLs con claves al repositorio.
- Si no abre, comprueba permisos de cámara en Windows, que ninguna otra app la está bloqueando, IP y códec del RTSP. Algunas cámaras solo proporcionan RTSP si se activa su configuración correspondiente.

## 3. Segunda prueba: detección IA

Instala Ultralytics:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements-ia.txt
.\.venv\Scripts\python.exe .\backend\etapa_02_deteccion.py --source 0
```

La primera ejecución necesita internet para bajar el modelo `yolo11n.pt`. Muestra rectángulos y etiquetas de objetos de un modelo preentrenado. Se recomienda probar primero con CPU; para NVIDIA + CUDA se optimizará PyTorch según el hardware real.

## 4. Tercera prueba: alerta por entrada a zona

```powershell
.\.venv\Scripts\python.exe .\backend\etapa_03_intrusos.py --source 0 --zone "0.55,0.15,1.0,1.0"
```

`--zone` define (izquierda, arriba, derecha, abajo) como proporciones del cuadro. En el ejemplo se vigila una gran región a la derecha. El criterio usa la **posición estimada de los pies** de una persona y requiere varias detecciones consecutivas, por lo que depende del encuadre y puede fallar si los pies no son visibles.

Comprueba que al cruzar esa zona:

1. Aparece el texto de alerta en pantalla.
2. Se crea una imagen `backend/datos/evidencias/intrusion_...jpg`.
3. Se añade una línea JSON a `backend/datos/eventos.jsonl`.
4. No emite alertas continuamente mientras la zona permanezca ocupada.

**Limitación:** la zona es rectangular y el monitor detecta ocupación agregada, no personas individuales. Esta etapa no envía avisos al móvil, no detecta disparos, caídas ni agresiones.

## 5. Pruebas automáticas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\backend\tests -v
```

Verifican que la geometría, las entradas y los tiempos de espera funcionen independientemente del modelo de IA.

## Próximas etapas

- 04: ByteTrack/BoT-SORT, identificadores y trayectorias; métricas para eventos por individuo.
- 05: datasets anotados y validación temporal de caídas y situaciones de riesgo; detección acústica de disparos solo si hay audio y un modelo compatible.
- 06: FastAPI, PostgreSQL/Supabase, roles, permisos, logs y carga segura de evidencias.
- 07: Flutter Android, historial, conexión autenticada y notificaciones push.
- 08: múltiples cámaras, reconexión RTSP, pruebas de estrés, privacidad, precisión, latencia y FPS.

## Privacidad y seguridad

Usa únicamente cámaras y espacios donde tengas autorización. Mantén claves fuera del código fuente, restringe las redes, cifra conexiones cuando sea posible, aplica retención limitada y configura consentimiento, avisos y permisos apropiados. Las alertas son **indicadores de eventos**, no pruebas definitivas de delito o peligro.

## Fuentes oficiales

- OpenCV: https://docs.opencv.org/
- YOLO11: https://docs.ultralytics.com/models/yolo11/
- FastAPI: https://fastapi.tiangolo.com/
- Flutter: https://docs.flutter.dev/
- Licencia Ultralytics: https://www.ultralytics.com/license
