# Arranque de la API REAL. Usa Supabase Auth, Data API y Storage.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Instala Python 3.11 de 64 bits y vuelve a intentar.' }
}
$python = Join-Path $PWD '.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'La instalación de dependencias falló.' }
Write-Host 'API real: http://127.0.0.1:8086/docs'
Write-Host 'Ingresa con Supabase Auth en POST /api/v1/auth/login.'
Write-Host 'No expongas esta API a Internet directamente.'
& $python -m scv6.main
