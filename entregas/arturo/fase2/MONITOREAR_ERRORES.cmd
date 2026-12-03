@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo Observacion de webcam por 15 minutos, con IA y hasta 20 muestras para revision.
echo Las fotos no son errores confirmados. A pausa capturas; F guarda un caso; Q sale.
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source 0 --nombre revision_webcam --fps 10 --segundos 900 --captura-automatica --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
pause
