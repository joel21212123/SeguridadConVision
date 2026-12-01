@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
set /p "CAMARA_TELEFONO_URL=URL de video del telefono (incluye /video): "
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source-env CAMARA_TELEFONO_URL --nombre telefono --fps 10 --captura-automatica --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
pause
