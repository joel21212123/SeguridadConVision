@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
if not exist ".venv\Scripts\python.exe" (
  echo Falta el entorno Python del proyecto.
  pause
  exit /b 1
)
echo Prueba de objetos basicos con YOLO11n. Pulsa Q en el video para salir.
".venv\Scripts\python.exe" "backend\etapa_02_deteccion.py" --source 0 --model yolo11n.pt --conf 0.40
pause
