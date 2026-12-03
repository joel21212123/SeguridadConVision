@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo YOLOE-11s prompt-free: vocabulario amplio de 4585 categorias.
echo Q o ESC: salir. S: guardar foto. No graba video.
echo Captura automatica activa. A: pausar o reactivar. Maximo 20 casos por sesion.
".venv\Scripts\python.exe" -u "backend\probar_yoloe.py" --modelo yoloe-11s-seg-pf.pt --captura-automatica
pause
