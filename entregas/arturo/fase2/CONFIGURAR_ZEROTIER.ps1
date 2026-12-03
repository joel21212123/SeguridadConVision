param([switch]$SoloEstado)
$ErrorActionPreference = 'Stop'
$redProyecto = 'b103a835d2dd2f76'
$cliZT = 'C:\ProgramData\ZeroTier\One\zerotier-one_x64.exe'
$directorioEstado = Join-Path $PSScriptRoot 'backend\datos\fase_02\red'
New-Item -ItemType Directory -Path $directorioEstado -Force | Out-Null
$archivoEstado = Join-Path $directorioEstado 'estado_zerotier.json'

try {
    $identidad = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identidad)
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Ejecuta esta configuracion como administrador.'
    }
    if (-not (Test-Path -LiteralPath $cliZT)) { throw 'No se encontro ZeroTier instalado.' }
    $redes = & $cliZT -q -j listnetworks | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar ZeroTier.' }
    if (-not $SoloEstado -and -not ($redes | Where-Object { $_.nwid -eq $redProyecto -or $_.id -eq $redProyecto })) {
        $respuestaUnion = & $cliZT -q join $redProyecto
        if ($LASTEXITCODE -ne 0) { throw "No se pudo solicitar acceso: $respuestaUnion" }
    }
    # Solo preferencias de esta laptop para esta red privada.
    if (-not $SoloEstado) {
        foreach ($ajuste in @('allowDefault=false','allowGlobal=false','allowDNS=false','allowManaged=true')) {
            $respuestaAjuste = & $cliZT -q set $redProyecto $ajuste
            if ($LASTEXITCODE -ne 0) { throw "Fallo al configurar $ajuste : $respuestaAjuste" }
        }
    }
    Start-Sleep -Seconds 2
    $nodo = & $cliZT -q -j info | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar el estado del nodo.' }
    $redes = & $cliZT -q -j listnetworks | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar la red solicitada.' }
    $red = $redes | Where-Object { $_.nwid -eq $redProyecto -or $_.id -eq $redProyecto } | Select-Object -First 1
    if (-not $red) { throw 'La red no aparece tras solicitar acceso.' }
    $estado = [ordered]@{
        fecha = (Get-Date).ToString('o')
        red = $redProyecto
        nodo = $nodo.address
        version = $nodo.version
        online = $nodo.online
        estado_red = $red.status
        ips = @($red.assignedAddresses)
        allowDefault = $red.allowDefault
        allowGlobal = $red.allowGlobal
        allowDNS = $red.allowDNS
        allowManaged = $red.allowManaged
        nota = 'No se modificaron otros equipos ni se solicitaron cambios en sus direcciones.'
    }
    $estado | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $archivoEstado -Encoding UTF8
} catch {
    [ordered]@{ fecha=(Get-Date).ToString('o'); red=$redProyecto; error=$_.Exception.Message } |
        ConvertTo-Json | Set-Content -LiteralPath $archivoEstado -Encoding UTF8
    exit 1
}
