@echo off
cd /d "%~dp0"
echo Abriendo la ultima sesion de recoleccion con fotos.
".venv\Scripts\python.exe" -u backend\etiquetar_objetos.py --ultima-recoleccion
pause
