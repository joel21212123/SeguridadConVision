@echo off
cd /d "%~dp0"
set "YOLO_CONFIG_DIR=%~dp0.config-yolo"
echo R: marcar incidente. S: foto. V: MP4. Q: salir.
".venv\Scripts\python.exe" -u backend\monitor_fase2.py --source 0 --nombre fase3_webcam --revision-riesgos --perfil-especialista modelos\precision_fase2\perfil_evaluado.json
pause
