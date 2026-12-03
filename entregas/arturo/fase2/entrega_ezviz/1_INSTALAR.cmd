@echo off
cd /d "%~dp0"
if exist ".venv-ezviz\Scripts\python.exe" goto dependencias
py -3.11 -m venv .venv-ezviz
if errorlevel 1 goto error
:dependencias
".venv-ezviz\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo Instalacion terminada. No necesita PyTorch, CUDA ni YOLO en esta PC.
pause
exit /b 0
:error
echo No se completo. Comprueba Python 3.11 para Windows y la conexion a Internet.
pause
exit /b 1
