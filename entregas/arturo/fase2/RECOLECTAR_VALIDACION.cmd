@echo off
cd /d "%~dp0"
echo Cambia fondo o condiciones para esta sesion de validacion.
".venv\Scripts\python.exe" -u backend\recolectar_objetos.py --particion validacion
pause
