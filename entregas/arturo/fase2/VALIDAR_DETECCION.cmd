@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo Evaluacion local de 3 minutos con YOLOE amplio, a un maximo de 15 FPS.
echo Muestra los objetos a varias distancias y con distinta iluminacion.
echo F: guardar error. S: guardar ejemplo. Q o ESC: terminar antes.
echo Los informes quedan en backend\datos\fase_02\evaluaciones.
".venv\Scripts\python.exe" -u "backend\probar_yoloe.py" --segundos 180
pause
