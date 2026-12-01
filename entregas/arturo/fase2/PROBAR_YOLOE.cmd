@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo YOLOE-11s: audifonos, celulares, controles y objetos basicos.
echo Q o ESC: salir. S: guardar foto. No graba video.
".venv\Scripts\python.exe" -u "backend\probar_yoloe.py" --modelo yoloe-11s-basicos.pt
pause
