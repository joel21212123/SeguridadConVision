@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo Detector general + especialista entrenado para celulares y audifonos.
echo Personas y demas categorias conservan el detector general.
echo Seguimiento ByteTrack: IDs temporales y trayectorias. No identifica personas.
echo A captura automatica; F error; S foto; V video; Q salir.
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source 0 --nombre precision_mejorada --fps 10 --captura-automatica --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
pause
