$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $root
$vision = Join-Path $root "fase8\.venv-vision"
$datos = Join-Path $root "fase8\datos"
New-Item -ItemType Directory -Force $datos | Out-Null
$env:PIP_CACHE_DIR = Join-Path $datos "pip-cache"
$env:TORCH_HOME = Join-Path $datos "torch"
$env:YOLO_CONFIG_DIR = Join-Path $datos "ultralytics"
$env:TEMP = Join-Path $datos "tmp"
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Force $env:TEMP | Out-Null
if (-not (Test-Path (Join-Path $vision "Scripts\python.exe"))) {
    py -3.11 -m venv $vision
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear entorno Python 3.11" }
}
$python = Join-Path $vision "Scripts\python.exe"
& $python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE -ne 0) { throw "No se pudo instalar PyTorch CPU" }
& $python -m pip install -r (Join-Path $root "fase8\requirements-vision.txt")
if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar dependencias de vision" }
& $python -c "import cv2,torch,ultralytics,lap; print('VISION IMPORTS OK',torch.__version__,ultralytics.__version__,'CUDA:',torch.cuda.is_available())"
if ($LASTEXITCODE -ne 0) { throw "No se pudieron importar dependencias" }
Write-Host "Entorno de vision preparado en $vision. El modelo YOLO26n se descarga al primer arranque."
