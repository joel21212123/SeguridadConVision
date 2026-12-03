$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $root
$venv = Join-Path $root "fase8\.venv-audio"
$models = Join-Path $root "fase8\datos\modelos"
New-Item -ItemType Directory -Force $models | Out-Null
$env:PIP_CACHE_DIR = Join-Path $root "fase8\datos\pip-cache"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    py -3.11 -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno de audio" }
}
$python = Join-Path $venv "Scripts\python.exe"
& $python -m pip install mediapipe
if ($LASTEXITCODE -ne 0) { throw "No se pudo instalar MediaPipe" }
$dest = Join-Path $models "yamnet.tflite"
if (-not (Test-Path $dest)) {
    $tmp = "$dest.part"
    try {
        Invoke-WebRequest -UseBasicParsing -Uri "https://huggingface.co/litert-community/MediaPipe-AudioClassifier-YAMNet/resolve/main/yamnet.tflite" -OutFile $tmp
        Move-Item -LiteralPath $tmp -Destination $dest
    } finally {
        Remove-Item -LiteralPath $tmp -ErrorAction SilentlyContinue
    }
}
Get-FileHash -Algorithm SHA256 $dest | Format-List
& $python -c "import mediapipe as mp; print('MediaPipe',mp.__version__); assert hasattr(mp.tasks.audio,'AudioClassifier')"
if ($LASTEXITCODE -ne 0) { throw "No se pudo verificar MediaPipe AudioClassifier" }
Write-Host "Audio general preparado. Ejecutar monitor_integral con --audio-general y una fuente de audio autorizada."
