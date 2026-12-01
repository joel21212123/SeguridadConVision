@echo off
cd /d "%~dp0"
echo Fotos nuevas para entrenamiento. 1-6: objeto. S: foto. B: automaticas. Q: salir.
".venv\Scripts\python.exe" -u backend\recolectar_objetos.py --particion entrenamiento
pause
