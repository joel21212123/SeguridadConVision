@echo off
cd /d "%~dp0"
echo Revisa y corrige las cajas. Enter confirma; N/P navega; E exporta; Q sale.
echo Las imagenes pertenecen a evaluacion; no se entrenara con esta sesion.
".venv\Scripts\python.exe" -u backend\etiquetar_objetos.py
pause
