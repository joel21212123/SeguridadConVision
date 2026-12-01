@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo Antes de probar: ZeroTier OK y transmisor EZVIZ listo, sin otro receptor.
echo Prueba de tres minutos. Guarda foto, clip de 15 segundos y muestras de revision.
set /p "FASE2_EZVIZ_URL=URL real completa de video: "
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source-env FASE2_EZVIZ_URL --nombre ezviz_validacion --fps 10 --segundos 180 --grabar --limite-video 15 --foto-inicial --captura-automatica --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
set "FASE2_EZVIZ_URL="
pause
