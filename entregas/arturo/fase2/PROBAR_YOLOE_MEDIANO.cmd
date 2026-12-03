@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo YOLOE-11m: modelo mediano, vocabulario de 4585 categorias.
echo Q o ESC: salir. S: guardar ejemplo. F: guardar confusion.
echo Captura automatica activa. A: pausar o reactivar. Maximo 20 casos por sesion.
".venv\Scripts\python.exe" -u "backend\probar_yoloe.py" --modelo yoloe-11m-seg-pf.pt --fps 15 --captura-automatica
pause
