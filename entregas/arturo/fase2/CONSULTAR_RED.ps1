$ErrorActionPreference = 'Stop'
$scriptZT = Join-Path $PSScriptRoot 'CONFIGURAR_ZEROTIER.ps1'
$archivoEstado = Join-Path $PSScriptRoot 'backend\datos\fase_02\red\estado_zerotier.json'
$argumentosZT = '-NoProfile -ExecutionPolicy Bypass -File "' + $scriptZT + '" -SoloEstado'
try {
    $procesoZT = Start-Process -FilePath 'powershell.exe' -ArgumentList $argumentosZT -Verb RunAs -WindowStyle Hidden -PassThru -Wait
    if (Test-Path -LiteralPath $archivoEstado) {
        $estadoZT = Get-Content -LiteralPath $archivoEstado -Raw | ConvertFrom-Json
        Write-Host 'Nodo:' $estadoZT.nodo
        Write-Host 'Red:' $estadoZT.red
        Write-Host 'Estado:' $estadoZT.estado_red
        Write-Host 'IP:' ($estadoZT.ips -join ', ')
        if ($estadoZT.error) { Write-Host 'Error:' $estadoZT.error }
    }
    exit $procesoZT.ExitCode
} catch {
    Write-Host 'No se pudo consultar:' $_.Exception.Message
    exit 1
}
