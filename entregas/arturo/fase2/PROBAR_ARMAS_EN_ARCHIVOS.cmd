@echo off
cd /d "%~dp0"
echo Prueba de objetos visibles sobre imagenes publicas y negativos locales.
echo No usa webcam ni determina incidentes violentos. Los resultados quedan en backend\datos\fase_02\grounding_dino.
".venv\Scripts\python.exe" -u backend\probar_dino_archivos.py
pause
