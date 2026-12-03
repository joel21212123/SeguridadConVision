@echo off
cd /d "%~dp0"
echo Windows solicitara permisos para consultar el cliente local de ZeroTier.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "CONSULTAR_RED.ps1"
pause
