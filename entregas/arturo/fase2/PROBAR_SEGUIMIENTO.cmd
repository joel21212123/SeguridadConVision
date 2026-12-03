@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo Deteccion combinada y seguimiento ByteTrack con IDs temporales.
echo S foto; V video; F posible error; A captura automatica; Q salir.
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source 0 --nombre seguimiento_local --fps 10 --captura-automatica --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
pause
