@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo Comprueba primero ZeroTier y solicita la URL completa del transmisor.
echo Para EZVIZ, coordina que no haya otro receptor conectado.
set /p "FASE2_CAMARA_REMOTA=URL completa de video HTTP o RTSP: "
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source-env FASE2_CAMARA_REMOTA --nombre camara_remota --fps 10 --captura-automatica --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
set "FASE2_CAMARA_REMOTA="
pause
