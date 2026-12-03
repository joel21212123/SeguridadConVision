@echo off
cd /d "%~dp0"
if not exist ".venv-ezviz\Scripts\python.exe" goto falta
".venv-ezviz\Scripts\python.exe" -u transmitir_ezviz.py
pause
exit /b
:falta
echo Ejecuta primero 1_INSTALAR.cmd
pause
exit /b 1
