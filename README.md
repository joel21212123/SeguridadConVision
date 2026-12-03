> **Rama de integración general:** todas las entregas originales se conservan. Para empezar en esta rama, seguir [GUÍA DE CÁMARAS REALES Y MODELOS ENTRENADOS](fase8/GUIA_CAMARAS_REALES.md). No activar alarmas operativas; las predicciones requieren revisión humana.

# Seguridad con Visión (SCV)

Sistema de videovigilancia asistida por inteligencia artificial para viviendas y lugares de trabajo. Combina captura de cámaras locales y remotas autorizadas, detección de objetos con **YOLO26**, evaluación de indicios de riesgo, revisión humana y almacenamiento seguro de evidencias.

**Estado actualizado: 3 de diciembre de 2026 (Perú).** Existe una base ejecutable en `main`, entregas en ramas separadas, un backend real validado en Windows y entrenamiento de IA evaluado académicamente. La conexión operativa de todos los módulos, la validación en cámaras reales y el despliegue público todavía requieren trabajo.

> Las señales de IA requieren revisión humana. El proyecto no diagnostica enfermedades, confirma delitos ni despacha emergencias automáticamente.

- [Estado de las fases](#estado-de-las-fases)
- [Ramas y entregas](#ramas-y-entregas)
- [Informe técnico de Fase 1 y evidencias](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase1-camaras/fase1/INFORME_TECNICO_FASE1.md)
- [Instalación y ejecución](#instalación-y-ejecución-en-windows)
- [Entrega de Arturo](#entrega-de-detección-y-seguimiento-arturo)
- [Fase 6: backend](#fase-6--backend-real-y-supabase)
- [Fase 7: entrenamiento](#fase-7--entrenamiento-y-evaluación)
- [Fase 8: integración](#fase-8--preintegración)
- [Acceso del equipo](#acceso-del-equipo)
- [Integrantes](#integrantes)

## Fase 8 — Prueba prioritaria de la integración general

**Rama vigente para pruebas de cámara:** `Joel/fase8-integracion-general`. El visor integral permite probar video, YOLO26, IDs temporales, cruce de zona y candidatos de IA que muestran indicios para revisión. **No envía automáticamente predicciones ni emergencias.** Los pesos privados fueron recuperados y verificados por SHA-256 en un ZIP separado. No volver a entrenar para empezar las pruebas.

- [Guía de arranque en Windows (D:), cámara USB/OBS/EZVIZ, modelos y API](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase8-integracion-general/fase8/GUIA_CAMARAS_REALES.md)
- [Informe técnico y evidencias de 128 pruebas seleccionadas](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase8-integracion-general/fase8/INFORME_FASE8_INTEGRACION_GENERAL.md)
- La prueba visual, los pesos base y las dependencias se comprueban en el equipo del usuario; no se ha certificado rendimiento operativo.

## Estado de las fases

| Fase / componente | Estado | Trabajo disponible y límites |
|---|---|---|
| 01 — Captura | **Cierre funcional histórico**; código base en `main`, informe en `Joel/fase1-camaras` | Cuatro fuentes probadas: webcam local, Android, USB remota y EZVIZ mediante OBS/ZeroTier. Ocho casos validados; rendimiento y evidencia de MP4 local pendientes. [Informe y evidencias](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase1-camaras/fase1/INFORME_TECNICO_FASE1.md). |
| 02 — Detección | **YOLO26** como modelo principal; entrega ampliada | Ejecución de la base con YOLO26n. La entrega histórica de Arturo incluye detección combinada y ByteTrack; 65 pruebas aprobadas, con errores de clasificación aún pendientes. |
| 03 — Alertas locales / riesgos | Base en `main`; ampliación experimental | Zona rectangular, foto y evento JSONL; revisión de riesgos, marcas manuales y análisis de archivos en entrega de Arturo. No hay detección operativa de armas/violencia certificada. |
| 04 — Seguimiento | **Entrega preliminar de Gabriel** | Auditoría de IDs ficticios y pruebas seleccionadas de ByteTrack de Arturo. La rama integral reutiliza el tracker y prepara cruce por ID; prueba visual real pendiente. |
| 05 — Riesgos complejos | **Entrega preliminar de Gabriel** | SQLite de eventos simulados y revisión; 25 pruebas propias y 17 originales seleccionadas. Los candidatos de Fase 7 siguen experimentales. Falta aceptación operativa. |
| 06 — Backend y base de datos | **Cierre funcional verificado (7/7)** | FastAPI, Supabase Auth, seis tablas, veinte políticas RLS, Storage privado, roles y auditoría. Verificado desde Windows. |
| 07 — Entrenamiento de IA | **Cierre académico** | Colab CPU/GPU, candidatos, métricas, evidencias y 32 gráficas. No habilitados para vigilancia real. |
| 08 — Integración general | **Código reunido, 128 pruebas seleccionadas aprobadas** | Visor integral, YOLO26, ByteTrack, zona, candidatos congelados y puente de revisión. Prueba física, rendimiento, app y validación operativa pendientes. |
| App móvil Flutter | Captura Android parcial en `movil/` | Existe una app que transmite al receptor Python. El cliente completo con Auth, historial y notificaciones push aún no está conectado a Fase 6. `mobile/` es un marcador del plan anterior. |

**Numeración:** la Fase 7 de los entregables actuales corresponde al entrenamiento. La etapa 07 del plan original del monitor correspondía a Flutter; se distinguen ambas actividades para no dar por terminada la app.

## Ramas y entregas

El README visible al entrar al repositorio está en `main`. Los archivos de las entregas no fusionadas se consultan cambiando a su rama o siguiendo estos enlaces.

| Rama | Contenido y documentación | Estado |
|---|---|---|
| [main](https://github.com/joel21212123/SeguridadConVision/tree/main) | `backend/`, `movil/`, `mobile/` | Base principal e índice de entregas |
| [Joel/fase1-camaras](https://github.com/joel21212123/SeguridadConVision/tree/Joel/fase1-camaras) | `fase1/`: [guía e informe técnico](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase1-camaras/fase1/README.md), evidencias y código base de captura | Fase 1, entrega documental y funcional |
| [codex/arturo-fase2](https://github.com/joel21212123/SeguridadConVision/tree/codex/arturo-fase2) | [Entrega de Arturo, fases 2 y 3](https://github.com/joel21212123/SeguridadConVision/blob/codex/arturo-fase2/entregas/arturo/README.md), código, modelos y ZIP | Entrega separada |
| [codex/gabriel-fase4-fase5](https://github.com/joel21212123/SeguridadConVision/tree/codex/gabriel-fase4-fase5) | [Entrega preliminar de Gabriel](https://github.com/joel21212123/SeguridadConVision/tree/codex/gabriel-fase4-fase5/entregas/gabriel), pruebas y revisión simulada | Fases 4 y 5: aporte offline, 42/42 seleccionadas reportadas |
| [Joel/fase6-backend](https://github.com/joel21212123/SeguridadConVision/tree/Joel/fase6-backend) | `fase6/`: [guía, API y pruebas](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase6-backend/fase6/README.md) | Backend funcional |
| [Joel/fase7-entrenamiento](https://github.com/joel21212123/SeguridadConVision/tree/Joel/fase7-entrenamiento) | `fase7/`: [cuadernos y guía](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/README.md) | Cierre académico |
| [Joel/integracion-fase6-fase7](https://github.com/joel21212123/SeguridadConVision/tree/Joel/integracion-fase6-fase7) | `fase6/` + `fase7/` + `fase8/`: [preintegración](https://github.com/joel21212123/SeguridadConVision/blob/Joel/integracion-fase6-fase7/fase8/README.md) | Rama conjunta de trabajo |
| [Joel/fase8-integracion-general](https://github.com/joel21212123/SeguridadConVision/tree/Joel/fase8-integracion-general) | Unión fases 1–7, [guía de pruebas con cámaras reales](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase8-integracion-general/fase8/GUIA_CAMARAS_REALES.md) | Rama nueva para pruebas físicas, no producción |
| `codex/fase7-entrenamiento` | Rama histórica anterior a la rama Joel | Conservada; utilizar la rama Joel vigente |

Las ramas conservan sus entregas e historiales. La rama histórica integra 6–7; la rama general reúne además Fase 1, Arturo y Gabriel y añade las herramientas de prueba. Ninguna se ha fusionado con `main`.

## Instalación y ejecución en Windows

### 1. Requisitos

- Git y acceso al repositorio privado.
- Python **3.11 de 64 bits**, PowerShell y, opcionalmente, VS Code.
- Internet para instalar paquetes, descargar pesos y usar Supabase.
- Webcam o fuente autorizada para captura; GPU opcional para IA. Fase 6 no requiere GPU, Torch ni YOLO.
- Flutter y Android SDK solamente para probar la aplicación móvil.

Se usa `D:\Proyectos` como destino; adaptar la unidad si no existe D:. Si ya se clonó una rama, entrar en su carpeta y usar `git pull --ff-only` en vez de volver a clonarla. Crear un entorno virtual por clon, no copiarlo entre carpetas.

### 2. Clonar y preparar la base de main

~~~powershell
New-Item -ItemType Directory -Force D:\Proyectos | Out-Null
cd D:\Proyectos
git clone --branch main --single-branch https://github.com/joel21212123/SeguridadConVision.git SeguridadConVision-Base
cd .\SeguridadConVision-Base
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
~~~

En VS Code seleccionar `.venv\Scripts\python.exe` como intérprete. Si Python no se encuentra, comprobar `py -0p` e instalar la versión apropiada.

### 3. Fase 1: cámaras y grabación

Desarrollada por [@joel21212123](https://github.com/joel21212123). El [informe técnico de Fase 1](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase1-camaras/fase1/INFORME_TECNICO_FASE1.md) reúne arquitectura, resultados históricos, incidencias, reproducción e [índice de las 119 figuras originales con diez capturas seleccionadas](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase1-camaras/fase1/evidencias/INDICE.md). El Word original queda en custodia privada. EZVIZ fue integrada mediante el puente EZVIZ Studio/OBS y ZeroTier, **no por RTSP directo**; el receptor necesita que la fuente remota autorizada esté activa.

~~~powershell
# Webcam principal
.\.venv\Scripts\python.exe .\backend\etapa_01_camara.py --source 0

# Cámara secundaria o video local
.\.venv\Scripts\python.exe .\backend\etapa_01_fuentes_externas.py --source 1
.\.venv\Scripts\python.exe .\backend\etapa_01_fuentes_externas.py --source "D:\Videos\prueba.mp4"
~~~

Webcam: **S** guarda una foto, **Q** o Esc cierra; hay botones en pantalla. Las capturas quedan en `backend/datos/capturas/`. Las fuentes externas tienen carpetas en `backend/datos/fuentes_externas/`; consultar las opciones del script con `--help`. Para una fuente de red autorizada, configurar su URL localmente en una variable y usar `--source-env`. No guardar URLs con contraseñas en Git. Comprobar permisos, IP, códec, credenciales y que otra aplicación no esté usando la cámara.

### 4. Captura desde Android (opcional)

En la base `main`, iniciar el receptor Python y mantenerlo abierto:

~~~powershell
.\.venv\Scripts\python.exe .\backend\servidor_celular.py
~~~

El servidor muestra una clave temporal y escucha en el puerto **8765**. Utilizar solo en una red privada confiable: transmite HTTP sin cifrado y no es el backend autenticado de Fase 6. No exponer el puerto a Internet.

Con Flutter compatible con el Dart SDK indicado en `movil/pubspec.yaml`, conectar un dispositivo Android autorizado y, en otra terminal:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Base\movil
flutter doctor
flutter pub get
flutter devices
flutter run
~~~

Elegir el dispositivo cuando se solicite. En la app indicar la IP privada actual de la computadora y la clave temporal del receptor; no asumir que la IP predeterminada es correcta. Permitir cámara, iniciar transmisión y detener para finalizar el MP4. Los equipos necesitan conectividad autorizada. No compartir la clave ni grabaciones. El código de captura existe, pero no se afirma una nueva compilación ni prueba de teléfono.

### 5. Fases 2 y 3: detección y zona local

~~~powershell
cd D:\Proyectos\SeguridadConVision-Base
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

Disponible en `codex/arturo-fase2`, directorio `entregas/arturo/fase2/`. Fase 3 reutiliza el mismo monitor, entorno y pesos. Los resultados históricos de esta entrega corresponden a YOLOE11s PF + YOLO11n especialista; no se presentan como métricas de YOLO26. Su migración y evaluación con YOLO26 requiere coordinación y una nueva prueba.

Para instalar en otra PC Windows:

~~~powershell
cd D:\Proyectos
git clone --branch codex/arturo-fase2 --single-branch https://github.com/joel21212123/SeguridadConVision.git SeguridadConVision-Arturo
cd .\SeguridadConVision-Arturo\entregas\arturo\fase2
.\INSTALAR_DEMO.cmd
.\PROBAR_SEGUIMIENTO.cmd
~~~

El instalador permite elegir CPU o CUDA; requiere Python 3.11 e Internet. Su instalación en otra PC no fue validada en la entrega. También se puede descargar el [ZIP histórico de Fase 2](https://github.com/joel21212123/SeguridadConVision/blob/codex/arturo-fase2/entregas/arturo/SeguridadConVision_FASE2_2026-11-30.zip) y leer `LEEME_ENTREGA.txt`. Para los cambios posteriores de Fase 3 utilizar la rama, no asumir que están en ese ZIP.

Para revisión local de riesgos, ejecutar `.\PROBAR_FASE3.cmd` en esa carpeta. Las marcas manuales y predicciones son indicios sujetos a revisión. El análisis integrado de archivos y audio opcional necesita los pesos externos descritos en la guía; Grounding DINO requiere CUDA en ese flujo.

**Evidencia de entrega:** 65 pruebas aprobadas, sesión CUDA de 1.084 cuadros en 120,52 s (8,99 FPS), fotos y MP4 comprobados en la laptop de Arturo. No equivale a precisión general. Las pruebas de armas muestran errores; las cámaras USB/EZVIZ remotas mediante ZeroTier siguen pendientes de autorización y prueba.

- [Guía, código, modelos y ZIP de Arturo](https://github.com/joel21212123/SeguridadConVision/blob/codex/arturo-fase2/entregas/arturo/README.md)
- [Informe Fase 2 (PDF)](https://github.com/joel21212123/SeguridadConVision/blob/codex/arturo-fase2/entregas/arturo/fase2/entrega_fase2/INFORME_FASE_2_ENTREGA.pdf)
- [Informe Fase 3](https://github.com/joel21212123/SeguridadConVision/blob/codex/arturo-fase2/entregas/arturo/fase2/INFORME_FASE_3.md)
- [Conexión remota autorizada](https://github.com/joel21212123/SeguridadConVision/blob/codex/arturo-fase2/entregas/arturo/fase2/CONEXION_REMOTA_FASE_2.md)

## Fase 6 — Backend real y Supabase

**Funcional y validado desde Windows.** FastAPI local con Supabase Auth, Data API, PostgreSQL y Storage privado. Seis tablas operacionales aisladas de los datasets, veinte políticas RLS, roles por sede, revisión humana y auditoría. No necesita GPU.

Para probar el backend de forma independiente:

~~~powershell
cd D:\Proyectos
git clone --branch Joel/fase6-backend --single-branch https://github.com/joel21212123/SeguridadConVision.git SeguridadConVision-Fase6
cd .\SeguridadConVision-Fase6\fase6
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\iniciar.ps1
~~~

El script crea `fase6/.venv` y arranca Uvicorn en **http://127.0.0.1:8086/docs**. Mantener esa terminal abierta. No exponer la API directamente a Internet. La clave publicable ya forma parte de la configuración; los permisos dependen de una cuenta Auth y su membresía. No repetir migraciones ni compartir contraseñas de administrador.

En otra terminal:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Fase6\fase6
.\.venv\Scripts\python.exe scripts\verificar_conexion.py
~~~

Ingresar la cuenta individual. La prueba de lectura requiere rol admin para auditoría; otros miembros pueden usar las rutas autorizadas en Swagger. La contraseña no se muestra al escribir. No compartir tokens.

**Prueba integral 02/12/2026:** `scripts/verificar_flujo_real.py` aprobó **7/7** en la Dell: cámara técnica, evento, idempotencia, imagen privada con SHA256, bloqueo sin token, revisión versionada y auditoría. SQL corroboró un evento único descartado v2, un PNG de 3.567 bytes y cuatro acciones de auditoría. Sin detección de cámara ni alerta operativa. Solo repetir este verificador en una sede administrada y con autorización explícita (`CONFIRMAR`); crea o reutiliza registros técnicos en la base real.

- [Guía de API y ejecución](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase6-backend/fase6/README.md)
- [Instalación y seguridad Supabase](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase6-backend/fase6/SUPABASE.md)
- [Informe técnico de cierre Fase 6](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase6-backend/fase6/INFORME_TECNICO_FASE6.md)
- [Evidencia de flujo 7/7](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase6-backend/fase6/evidencias/flujo_windows_real.json)

## Fase 7 — Entrenamiento y evaluación

Rama `Joel/fase7-entrenamiento`, código en `fase7/`. Se entrenaron y evaluaron candidatos para agresión física, objetos compatibles con armas, caída/desplome, sonido compatible con disparo y reglas de zona. Los modelos son experimentales: no diagnostican infartos, no confirman robo u homicidio ni infieren edad infantil.

### Ejecutar en Colab

1. Obtener acceso autorizado a los datasets privados de entrenamiento (Supabase/Drive), separado de los usuarios de la app.
2. Descargar o importar [ENTRENAR_COLAB.ipynb](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/ENTRENAR_COLAB.ipynb) en Google Colab y usar [V2](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/ENTRENAR_COLAB_V2.ipynb) después de V1.
3. Seleccionar GPU T4 si está disponible o CPU como alternativa; montar Drive y ejecutar en orden las instrucciones de [continuación en Colab](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/CONTINUAR_COLAB.md). El acceso de lectura temporal caduca; renovar siguiendo la [guía Supabase Fase 7](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/SUPABASE_FASE7.md).
4. Verificar SHA256; conservar cachés, pesos e informes privados. No es necesario reentrenar para ejecutar Fase 6.

### Resultados documentados

| Ensayo | Resultado relevante | Decisión |
|---|---|---|
| R3D-18 inicial | 269 clips elegibles; test: precisión 75 %, recall 84 %, 7 FP y 4 FN | Experimental |
| R3D-18 V2 con AIRTLab | 230 clips adicionales; recall histórico cayó de 84 % a 44 % | No integrar para operación |
| Audio SESA, ventanas | 19/21 positivos, 5/84 negativos con alarma | Experimental |
| Caídas CAUCAFall / GMDCSA, ventanas | 9/10 y 2/10 FP; 26/32 y 5/32 FP, respectivamente | Experimental |
| Armas UCLM, grabaciones completas | 16/16 positivas con alarma temporal, pero 10/10 negativas con alarma (9/10 con persistencia) | No integrar para operación |

La evaluación final procesó 215 archivos en 238,04 s de GPU; el informe contiene **32 gráficas**. Datasets y pesos permanecen en Supabase/Drive privados, separados de eventos operacionales. Las métricas por clip, cuadro o ventana no acreditan vigilancia real.

- [Guía completa Fase 7](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/README.md)
- [Informe técnico, métricas y gráficas](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/INFORME_TECNICO_FASE7.md)
- [Preparación y compresión de videos](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/VIDEOS_NUBE_FASE7.md)
- [Contrato experimental Fase 8](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/CONTRATO_INTEGRACION_FASE8.md)

## Fase 8 — Preintegración

La rama `Joel/integracion-fase6-fase7` conserva los historiales y archivos de las dos fases. Es la recomendada para revisar ambas conjuntamente; **no activa los modelos**.

~~~powershell
cd D:\Proyectos
git clone --branch Joel/integracion-fase6-fase7 --single-branch https://github.com/joel21212123/SeguridadConVision.git SeguridadConVision-Integrado
cd .\SeguridadConVision-Integrado\fase6
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\iniciar.ps1
~~~

Con el entorno de Fase 6 preparado, en otra terminal:

~~~powershell
cd D:\Proyectos\SeguridadConVision-Integrado
cd fase6
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
.\fase6\.venv\Scripts\python.exe -m unittest discover -s fase8/tests -v
$env:PYTHONPATH = "$PWD\fase7\backend"
.\fase6\.venv\Scripts\python.exe -m unittest discover -s fase7/backend/tests -p test_correlacion_riesgos.py -v
Remove-Item Env:PYTHONPATH
~~~

**78 pruebas seleccionadas aprobadas:** 58 backend, 12 correlador y 8 adaptador. El adaptador `fase8/prevalidar_eventos.py` prepara JSONL local compatible con la API, exige hora de captura con zona horaria y UUID de cámara, mantiene IDs estables y **no transmite predicciones a Supabase**. Son pruebas de contrato aisladas, no evaluación operativa de cámaras.

[Guía de Fase 8 y bloqueos](https://github.com/joel21212123/SeguridadConVision/blob/Joel/integracion-fase6-fase7/fase8/README.md) · [Plan de integración de entregas](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase6-backend/fase6/PLAN_INTEGRACION.md).

## Acceso del equipo

1. El propietario concede acceso al repositorio privado; cada integrante utiliza su cuenta GitHub.
2. El responsable crea o invita cuentas individuales de Supabase Auth para quienes utilicen la API y asigna una membresía a su sede.
3. Cada integrante clona su rama y ejecuta el servicio local. Los permisos se verifican en la base remota, sin dar a todos acceso al panel administrador.

| Rol | Permisos en su sede |
|---|---|
| `admin` | Registrar cámaras, registrar y revisar eventos/evidencias, consultar auditoría. |
| `operator` | Registrar y revisar eventos y evidencias. |
| `viewer` | Consultar cámaras, eventos y evidencias autorizadas. |

Preferir permisos mínimos. La clave publicable ya está configurada en el cliente; **no colocar contraseñas, JWT, claves secretas, service_role, URLs RTSP con credenciales ni accesos privados de entrenamiento en Git**. Las cuentas de GitHub, del panel Supabase y de la aplicación son distintas.

## Lo que falta para la versión integrada

- Revisar la entrega de Arturo y coordinar las demás ramas antes de unirlas; probar dispositivos USB/IP/EZVIZ y reconexión autorizada.
- Evaluar los candidatos de IA en datos nuevos e independientes; medir falsas alarmas por hora, omisiones, latencia, FPS, RAM y VRAM, y definir criterios antes de habilitarlos.
- Conectar monitor, backend y app móvil: Auth, historial, revisión humana y notificaciones. Aún no se completó el flujo operativo.
- Verificar roles multiusuario por HTTP, retención de evidencias, respaldo, HTTPS, protección de contraseñas, límites y rendimiento. El cierre de Fase 6 no autoriza producción pública.
- Consolidar informes y evidencias de las entregas; revisar el resultado conjuntamente antes de fusionar código con `main`.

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
| Saldaña Peralta, Cristopher Joel ([`@joel21212123`](https://github.com/joel21212123)) | Responsable de Fase 1 (captura e informe), Fase 6 (backend), Fase 7 (entrenamiento) y preintegración de Fases 6–7. |

Las responsabilidades identifican las entregas asignadas al equipo. Los avances experimentales y las pruebas pendientes no se consideran módulos operativos definitivos.
