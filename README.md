# Seguridad con Visión — base ejecutable por etapas

## Estado honesto

- **Etapa 01 (implementada):** abre webcam, vídeo o cámara RTSP y permite guardar una fotografía.
- **Etapa 02 (implementada):** detecta objetos con YOLO26n y muestra cajas en el vídeo.
- **Etapa 03 (implementada):** detecta personas en una zona rectangular, crea alertas *locales*, guarda imagen y añade un evento JSONL.
- **Etapa 06 (backend funcional verificado):** FastAPI y Supabase real, 7/7 verificaciones en la Dell. Véase [Fase 6](fase6/README.md).
- **Fase 7 (entrenamiento, cierre académico):** candidatos evaluados y documentación; no habilitados para vigilancia real.
- **Fase 8 (preintegración):** código de Fase 6 y 7 unido en rama propia; adaptador local de revisión, sin envío de predicciones a Supabase.
- **Etapas restantes del monitor:** seguimiento, riesgos complejos operativos, aplicación Flutter y despliegue requieren validación y coordinación.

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

Instala o actualiza Ultralytics para utilizar YOLO26:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade -r .\backend\requirements-ia.txt
.\.venv\Scripts\python.exe .\backend\etapa_02_deteccion.py --source 0 --model yolo26n.pt
```

La primera ejecución necesita internet para bajar el modelo `yolo26n.pt`. El argumento `--model` selecciona explícitamente YOLO26n. Muestra rectángulos y etiquetas de objetos de un modelo preentrenado. Se recomienda probar primero con CPU; para NVIDIA + CUDA se optimizará PyTorch según el hardware real.

## 4. Tercera prueba: alerta por entrada a zona

```powershell
.\.venv\Scripts\python.exe .\backend\etapa_03_intrusos.py --source 0 --zone "0.55,0.15,1.0,1.0" --model yolo26n.pt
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

## Fase 6 — Backend verificado en la Dell

API real con Supabase Auth y RLS, seis tablas, veinte políticas, Storage privado y auditoría. Las siete comprobaciones Auth/REST/Storage se completaron desde Windows; SQL confirmó un evento técnico descartado v2 y una imagen PNG con SHA256 coincidente, sin duplicados. No se modificaron los datasets de entrenamiento. Documentos: [README Fase 6](fase6/README.md), [informe técnico](fase6/INFORME_TECNICO_FASE6.md), [evidencia de cierre](fase6/evidencias/flujo_windows_real.json).

## Fase 7 — Entrenamiento y evaluación de IA (cierre académico)

El objetivo es aportar alertas de seguridad integral en viviendas y lugares de trabajo: asaltos, violencia asociada a robos, emergencias visibles y accidentes domésticos. Se buscan señales observables, no diagnósticos médicos ni determinaciones de delito. El trabajo se encuentra en [`fase7/`](fase7/README.md), en la rama `Joel/fase7-entrenamiento`.

- **Detección:** YOLO26 es el modelo de detección de objetos del proyecto. Para reconocer peleas mediante secuencias de video, se preparó un candidato complementario R3D-18 preentrenado.
- **Dataset:** 300 videos de peleas y escenas normales. Se separaron 212 para entrenamiento, 15 para validación y 42 para prueba; 31 quedan excluidos por su procedencia.
- **Compresión y almacenamiento:** videos H.264 de 91,5 MB reducidos a 86 MB sin cambiar resolución ni FPS. Se almacenan en Supabase privado con etiquetas, procedencia, particiones y verificación SHA256.
- **Entrenamiento en la nube:** Google Colab con GPU cuando esté disponible y CPU como alternativa. Los 269 clips utilizables se procesaron en una sesión CPU; se guardaron los pesos, historial e informe en Drive.
- **Validación:** descarga completa y caché verificadas; 10 pruebas aprobadas. En el test histórico, R3D-18 obtuvo 75 % de precisión, 84 % de recall y 71,41 % de exactitud equilibrada. Redujo las falsas alarmas de 15 a 7, pero aún requiere validación externa. El clasificador inicial de flujo óptico quedó descartado.
- **Segunda iteración:** se incorporaron 230 clips AIRTLab de 115 escenas, comprimidos de 720,33 a 126,99 MB y verificados en Supabase. En total son 499 clips elegibles. El cuaderno V2 compara los candidatos sobre dos conjuntos de prueba separados; 13 pruebas automatizadas pasaron. V2 concluyó en CPU: redujo las falsas alarmas, pero el recall histórico cayó de 84 % a 44 %; se descarta para integración.
- **Seguridad integral:** 64 clips GMDCSA24 de caídas y actividades normales (445,23 → 163,99 MB), 60 imágenes sintéticas de armas anotadas y 585 clips SESA de audio, en Drive privado. Colab completó YOLO26n-pose para caída (6/8 positivos), YOLO26n para armas visibles (2/9 positivos) y audio (19/21 positivos; 1/84 falsas alarmas en test). Los tres son experimentales; el detector de armas sintético no se acepta para integración. Las reglas de zonas de riesgo pasaron pruebas funcionales.
- **Nuevo candidato de armas:** 272 cuadros de 68 grabaciones actuadas UCLM, 168 cajas anotadas, sujetos separados; ZIP privado de 41,33 MB. YOLO26n entrenado: 37/64 positivos detectados por cuadro, 8/40 negativos con alarma. Por grabación muestreada, 15/16 positivas y 7/10 negativas con alarma; no integrar.
- **Nuevo candidato de caídas:** CAUCAFall v5, 100 videos, 10 sujetos, 135,04→76,13 MB sin reducir resolución o FPS; YOLO26n-pose con trayectoria de caja de respaldo. Colab GPU completado: 8/10 caídas detectadas, 0/10 falsas alarmas en test, 100/100 clips con cobertura mínima. Experimental; dos caídas hacia delante omitidas.
- **Evaluación de cierre verificada:** 215 archivos, 238,04 s GPU. Audio: 19/21 positivos y 5/84 FP. Caídas por ventanas: CAUCAFall 9/10 y 2/10 FP; GMDCSA 26/32 y 5/32 FP. Armas: 16/16 positivas con alarma temporal, 10/10 negativas con alarma (9/10 con persistencia). 32 figuras y métricas recalculadas a partir de predicciones. No se activa ningún candidato.
- **Cierre académico:** completado el entrenamiento, diagnóstico y documentación; el [contrato experimental de Fase 8](fase7/CONTRATO_INTEGRACION_FASE8.md) requiere revisión humana. Pendiente de validación independiente con datos específicos de asaltos, accidentes domésticos y cámaras reales; no hay diagnóstico médico ni detector de delito.

**Archivos principales:** [Informe técnico de Fase 7](fase7/INFORME_TECNICO_FASE7.md) · [Colab V1](fase7/ENTRENAR_COLAB.ipynb) · [Colab V2](fase7/ENTRENAR_COLAB_V2.ipynb) · [Continuar en el mismo Colab](fase7/CONTINUAR_COLAB.md) · [Configuración de Supabase](fase7/SUPABASE_FASE7.md) · [Preparación de videos](fase7/VIDEOS_NUBE_FASE7.md).

## Preintegración de fases 6 y 7

Esta rama de trabajo conserva el historial de ambos entregables. [Fase 8 — contrato, pruebas y prevalidación](fase8/README.md). Pasaron 58 pruebas de Fase 6, 12 del correlador y 8 de compatibilidad. El adaptador es offline, no transmite ni activa detecciones. No se fusiona con main ni se habilita el despliegue público. La numeración de las ramas de trabajo (Fase 7 entrenamiento) se conserva; la etapa 07 de la hoja de ruta original del monitor (app Flutter) sigue pendiente.

## Próximas etapas

- 04: ByteTrack/BoT-SORT, identificadores y trayectorias; métricas para eventos por individuo.
- 05: datasets anotados y validación temporal de caídas y situaciones de riesgo; detección acústica de disparos solo si hay audio y un modelo compatible.
- 06: backend, completado y verificado dentro del alcance; pendiente endurecimiento para despliegue público.
- 07: Flutter Android, historial, conexión autenticada y notificaciones push.
- 08: múltiples cámaras, reconexión RTSP, pruebas de estrés, privacidad, precisión, latencia y FPS.

## Privacidad y seguridad

Usa únicamente cámaras y espacios donde tengas autorización. Mantén claves fuera del código fuente, restringe las redes, cifra conexiones cuando sea posible, aplica retención limitada y configura consentimiento, avisos y permisos apropiados. Las alertas son **indicadores de eventos**, no pruebas definitivas de delito o peligro.

## Fuentes oficiales

- OpenCV: https://docs.opencv.org/
- YOLO26: https://docs.ultralytics.com/models/yolo26/
- FastAPI: https://fastapi.tiangolo.com/
- Flutter: https://docs.flutter.dev/
- Licencia Ultralytics: https://www.ultralytics.com/license
