@echo off
setlocal
cd /d "%~dp0"
echo Instalacion de la demo en Windows. Requiere Python 3.11 e Internet.
echo 1: GPU NVIDIA y controlador compatible con CUDA 12.8
echo 2: CPU, sin requerir GPU NVIDIA
choice /c 12 /n /m "Elige 1 o 2: "
set "MODO=%ERRORLEVEL%"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto error
if "%MODO%"=="1" (
  ".venv\Scripts\python.exe" -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128
) else (
  ".venv\Scripts\python.exe" -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cpu
)
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install ultralytics==8.4.183 opencv-python==5.0.0.93 numpy==2.4.6 psutil==7.2.2 PyYAML==6.0.3 lap==0.5.14
if errorlevel 1 goto error
echo Instalacion terminada. Ejecuta PROBAR_SEGUIMIENTO.cmd.
echo En CPU el rendimiento puede ser menor. Verifica el informe de entrega.
pause
exit /b 0
:error
echo No se completo la instalacion. Revisa el mensaje anterior.
pause
exit /b 1
