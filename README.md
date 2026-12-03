> Entrega de Arturo en esta rama: [documentación, código, modelos y ZIP](entregas/arturo/README.md).

# Seguridad con Visión — base ejecutable por etapas

## Estado de esta entrega

**Responsable: Flores Riofrio, Arturo Joseloy.** Esta rama reúne las entregas de Fases 2 y 3 y un avance de seguimiento **ByteTrack**. Se mantiene separada de `main` y de las ramas de los demás integrantes.

- **Fase 2:** detección de objetos y personas, combinación YOLOE11s PF + YOLO11n especialista, IDs temporales y registro local. La entrega histórica documenta 65 pruebas aprobadas y una sesión CUDA de 1.084 cuadros en 120,52 s (8,99 FPS), con fotografías y MP4 verificados.
- **Fase 3:** análisis experimental de riesgos sobre archivos, revisión humana y marcas de eventos. La detección de armas, violencia y alertas en vivo requiere validación adicional.
- **Modelo principal del proyecto: YOLO26.** Los resultados históricos publicados en esta rama corresponden a los modelos indicados arriba. No equivalen a una evaluación de YOLO26.
- **Fases 4 y 5:** responsabilidad de Gabriel, con avances previos de detección y seguimiento; pendientes de consolidación y validación.
- **Fases 6 y 7:** backend real y entrenamiento académico documentados en ramas Joel; preintegración 6–7 en su rama propia.

## Entrega de Fases 2 y 3

- [Guía de la entrega, modelos y ZIP](entregas/arturo/README.md)
- [Informe de Fase 2 (PDF)](entregas/arturo/fase2/entrega_fase2/INFORME_FASE_2_ENTREGA.pdf)
- [Informe de Fase 3](entregas/arturo/fase2/INFORME_FASE_3.md)
- [Informe técnico consolidado](entregas/arturo/informe-tecnico/INFORME_TECNICO.md)

Para reproducir esta entrega en Windows, usando PowerShell:

~~~powershell
New-Item -ItemType Directory -Force D:\Proyectos | Out-Null
cd D:\Proyectos
git clone --branch codex/arturo-fase2 --single-branch https://github.com/joel21212123/SeguridadConVision.git SeguridadConVision-Arturo
cd .\SeguridadConVision-Arturo\entregas\arturo\fase2
.\INSTALAR_DEMO.cmd
.\PROBAR_SEGUIMIENTO.cmd
~~~

El instalador requiere Python 3.11 e Internet y permite CPU o CUDA; no se validó en una segunda PC. Para Fase 3 consultar su informe, los pesos externos y `PROBAR_FASE3.cmd` en la misma carpeta. Las cámaras remotas requieren autorización y una prueba nueva.

> Los comandos de las siguientes secciones corresponden a la base inicial incluida en esta rama. Para la entrega ampliada de Arturo utilizar la guía anterior.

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
.\.venv\Scripts\python.exe .\backend\etapa_02_deteccion.py --source 0 --model yolo26n.pt
```

La primera ejecución necesita internet para descargar `yolo26n.pt` y una versión compatible de Ultralytics. Estos comandos seleccionan YOLO26 explícitamente; el código heredado aún tiene YOLO11n como valor predeterminado y los resultados históricos de Arturo no corresponden a YOLO26. Muestra rectángulos y etiquetas de objetos de un modelo preentrenado. Se recomienda probar primero con CPU; para NVIDIA + CUDA se optimizará PyTorch según el hardware real.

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

## Estado general y próximas entregas

| Fase | Responsable | Estado |
|---|---|---|
| 1. Captura de cámaras | Cristopher Joel, con apoyo de Daniel en cámaras de seguridad | [Informe y pruebas históricas](https://github.com/joel21212123/SeguridadConVision/tree/Joel/fase1-camaras/fase1): cuatro fuentes, ocho casos funcionales validados. |
| 2. Detección | Arturo | Entrega implementada en esta rama; validación adicional con fuentes remotas. |
| 3. Alertas y riesgos | Arturo | Entrega experimental en esta rama; no certifica alertas en vivo. |
| 4. Seguimiento | Gabriel | Por consolidar; avance ByteTrack en la entrega de Arturo. |
| 5. Riesgos complejos | Gabriel | Por consolidar y validar; candidatos experimentales de Fase 7. |
| 6. Backend y base de datos | Cristopher Joel | [Funcional, 7/7 verificaciones](https://github.com/joel21212123/SeguridadConVision/tree/Joel/fase6-backend/fase6). |
| 7. Entrenamiento de IA | Cristopher Joel | [Cierre académico](https://github.com/joel21212123/SeguridadConVision/tree/Joel/fase7-entrenamiento/fase7); candidatos no habilitados para vigilancia real. |
| 8. Integración | Equipo | [Preintegración Fases 6 y 7](https://github.com/joel21212123/SeguridadConVision/tree/Joel/integracion-fase6-fase7/fase8); integración global pendiente. |

La aplicación móvil final, el enlace operativo entre monitor y backend, las pruebas de cámaras remotas y el despliegue seguro siguen pendientes. Consultar el [README principal](https://github.com/joel21212123/SeguridadConVision/blob/main/README.md) para las instrucciones generales y las ramas actuales.

## Privacidad y seguridad

Usa únicamente cámaras y espacios donde tengas autorización. Mantén claves fuera del código fuente, restringe las redes, cifra conexiones cuando sea posible, aplica retención limitada y configura consentimiento, avisos y permisos apropiados. Las alertas son **indicadores de eventos**, no pruebas definitivas de delito o peligro.

## Fuentes oficiales

- OpenCV: https://docs.opencv.org/
- YOLO26 (modelo principal): https://docs.ultralytics.com/models/yolo26/
- YOLO11 (referencia histórica de esta entrega): https://docs.ultralytics.com/models/yolo11/
- FastAPI: https://fastapi.tiangolo.com/
- Flutter: https://docs.flutter.dev/
- Licencia Ultralytics: https://www.ultralytics.com/license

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
