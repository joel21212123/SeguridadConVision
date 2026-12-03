@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo Deja IP Webcam abierta y con el servidor iniciado.
echo Esta prueba guarda una foto, un MP4 de 15 segundos y metricas durante un minuto.
set /p "CAMARA_TELEFONO_URL=URL de video del telefono (incluye /video): "
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source-env CAMARA_TELEFONO_URL --nombre telefono_validacion --fps 10 --segundos 60 --sin-ventana --grabar --limite-video 15 --foto-inicial --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
pause
