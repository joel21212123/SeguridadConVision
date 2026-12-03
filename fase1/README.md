# Fase 1 — Integración de cámaras y almacenamiento de video

**Responsable:** [@joel21212123](https://github.com/joel21212123). **Rama:** `Joel/fase1-camaras`.

Se documentan las cuatro fuentes ensayadas: webcam local, teléfono Android, webcam USB remota y EZVIZ H8c Pro 2K mediante EZVIZ Studio, OBS y ZeroTier. Resultados históricos: ocho casos funcionales validados, rendimiento pendiente y grabación MP4 de webcam local sin evidencia adjunta. Esta rama conserva la versión del código base probada documentalmente sin incorporar las ramas de detección, backend o entrenamiento como nuevas entregas.

## Documentación

- [Informe técnico de Fase 1 (versión 1.3)](INFORME_TECNICO_FASE1.md): objetivos, arquitectura, incidencias, pruebas, límites e instrucciones de reproducción.
- [Índice de evidencias](evidencias/INDICE.md): 119 figuras inventariadas y diez capturas seleccionadas; datos de red y rostro protegidos. Los comandos, registros y estructuras se presentan en bloques de código.
- [Manifiesto SHA-256](MANIFIESTO_SHA256.json): integridad documental.
- [README general del proyecto](https://github.com/joel21212123/SeguridadConVision/blob/main/README.md): mapa de fases y entregas del equipo.

## Ejecutar en Windows

Abrir PowerShell en el disco D: (adaptar si no existe). Si ya se dispone de un clon, no duplicarlo sin necesidad.

~~~powershell
New-Item -ItemType Directory -Force D:\Proyectos | Out-Null
cd D:\Proyectos
git clone --branch Joel/fase1-camaras --single-branch https://github.com/joel21212123/SeguridadConVision.git SeguridadConVision-Fase1
cd .\SeguridadConVision-Fase1
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
.\.venv\Scripts\python.exe .\backend\etapa_01_camara.py --source 0
~~~

Para ejecutar fuentes externas y Android, seguir las secciones 6.1 y 6.2 del [informe](INFORME_TECNICO_FASE1.md). Usar cámaras y red privada autorizadas, no exponer servicios a Internet y no guardar videos privados ni credenciales en Git.

La rama se creó a partir de la base de `main` verificada documentalmente, que conserva también scripts iniciales de detección. Su finalidad es mantener separada la entrega y documentación de Fase 1; no es una nueva evaluación de los modelos de IA.
