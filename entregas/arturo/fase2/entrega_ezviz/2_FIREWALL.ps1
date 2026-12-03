param([switch]$Quitar)
$ErrorActionPreference = 'Stop'
$nombreRegla = 'SeguridadConVision-EZVIZ-Prueba-Arturo-8766'
$identidadActual = [Security.Principal.WindowsIdentity]::GetCurrent()
$principalActual = New-Object Security.Principal.WindowsPrincipal($identidadActual)
if (-not $principalActual.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Ejecuta este archivo desde PowerShell como administrador.'
}
if ($Quitar) {
    Get-NetFirewallRule -Name $nombreRegla -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Write-Host 'Retirada solo la regla de esta prueba.'
    exit
}
$ipLocalZT = Read-Host 'IP ZeroTier de esta computadora (antes era 10.250.35.170)'
$ipArturoZT = Read-Host 'IP ZeroTier asignada a Arturo, despues de autorizar su nodo'
foreach ($textoIP in @($ipLocalZT,$ipArturoZT)) {
    $ipValidada = $null
    if (-not [Net.IPAddress]::TryParse($textoIP,[ref]$ipValidada) -or $ipValidada.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or $textoIP -notmatch '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)') {
        throw 'Se requiere una IPv4 privada real de ZeroTier.'
    }
}
$direccionLocal = Get-NetIPAddress -IPAddress $ipLocalZT -AddressFamily IPv4 -ErrorAction Stop
$adaptadorLocal = Get-NetAdapter -InterfaceIndex $direccionLocal.InterfaceIndex -ErrorAction Stop
if ($adaptadorLocal.InterfaceDescription -notlike '*ZeroTier*') {
    throw 'La IP local seleccionada no pertenece al adaptador ZeroTier.'
}
if (Get-NetFirewallRule -Name $nombreRegla -ErrorAction SilentlyContinue) {
    throw 'Esta regla ya existe. Revisa sus direcciones o retirala con -Quitar antes de configurarla otra vez.'
}
New-NetFirewallRule -Name $nombreRegla -DisplayName 'SeguridadConVision EZVIZ - solo Arturo' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8766 -LocalAddress $ipLocalZT -RemoteAddress $ipArturoZT -InterfaceAlias $direccionLocal.InterfaceAlias -Profile Any | Out-Null
Write-Host 'Regla creada: solo TCP 8766 por ZeroTier y desde la IP indicada de Arturo.'
Write-Host 'No se desactivo el firewall ni se modificaron reglas existentes.'
