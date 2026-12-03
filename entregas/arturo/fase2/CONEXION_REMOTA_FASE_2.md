# Preparacion de conexion remota — Fase 2

Actualizacion 27/10/2026: nueva consulta confirma ACCESS_DENIED y ninguna IP para
Arturo. El companero indica que su EZVIZ ya funciono con otro receptor. Reutilizar
primero ese transmisor y solicitar su protocolo/puerto/URL. Se preparo
`PAQUETE_COMPANERO_EZVIZ.zip` con instrucciones y puente MJPEG alternativo; no se
ha enviado a nadie ni probado en el equipo remoto. `VALIDAR_EZVIZ.cmd` queda listo
para una prueba de tres minutos cuando el acceso y el transmisor esten disponibles.

Fecha: 23 de octubre de 2026.

## Instalacion y solicitud realizadas

- ZeroTier One 1.16.2 instalado con winget desde el instalador oficial de ZeroTier;
  el gestor verifico su hash antes de instalar. El servicio esta en ejecucion.
- Nodo de esta laptop: **f5ef2ac278**.
- Red solicitada: **b103a835d2dd2f76**.
- El nodo puede comunicarse con ZeroTier (online), pero eso no demuestra acceso
  a la red privada ni a las camaras.
- La consulta inicial dio REQUESTING_CONFIGURATION y ninguna IP asignada.
- La ultima consulta confirmo **ACCESS_DENIED**, sin IP: falta autorizar el nodo
  en el controlador de la red. El script de consulta termino correctamente.
- Se conservaron allowDefault=false, allowGlobal=false, allowDNS=false y
  allowManaged=true para esta red en esta laptop. No se ajustaron IP de otros nodos.

Ultimo resultado de la consulta: backend/datos/fase_02/red/estado_zerotier.json.
El fichero solo contiene estado, nodo, IP y preferencias; no guarda tokens secretos.

## Accion pendiente del administrador

Cuando este disponible, abrir la red en ZeroTier Central y autorizar el miembro
**f5ef2ac278**, identificado como la laptop de Arturo. Comprobar despues la IP
administrada que le asigna el controlador; no inventar ni reutilizar la de otro equipo.

Texto para compartir manualmente:

> Ya instale ZeroTier. El nodo de mi laptop es f5ef2ac278 y solicite acceso a la
> red b103a835d2dd2f76. Autoriza ese miembro y confirmame la IP asignada. Despues
> habra que permitir esa IP en los transmisores y sus reglas de firewall existentes.

No se envio este mensaje a nadie desde Codex.

## Al volver los companeros

| Fuente | Equipo indicado por el companero | Datos todavia necesarios |
|---|---|---|
| Webcam USB | 10.250.35.49 | URL completa, puerto y protocolo del transmisor; autenticacion si corresponde |
| EZVIZ H8c Pro 2K | 10.250.35.170 | URL/puerto del puente Python; coordinar su receptor unico |

Estas IP son de equipos remotos segun el mensaje del companero, no rutas RTSP
verificadas de las camaras. No se conocen los puertos ni se hicieron escaneos.
Arturo indico que las personas con las camaras no estan disponibles actualmente.

1. Ejecutar VER_ESTADO_ZEROTIER.cmd y comprobar estado OK e IP propia asignada.
2. Confirmar que los equipos remotos estan encendidos y unidos a la misma red.
3. Los responsables permiten la nueva IP de Arturo en sus reglas actuales.
4. Probar conectividad con el puerto concreto del transmisor, sin desactivar firewall.
5. Abrir una fuente a la vez y comprobar imagen antes de activar IA y grabacion.
6. Medir FPS y latencia, verificar las fotos/MP4 y documentar la sesion remota.

Acceso preparado: `INICIAR_CAMARA_REMOTA.cmd`. Solicita la URL completa y abre
YOLOE en CUDA, con S para foto, V para MP4 y Q para salir. Primero verificar
el acceso a ZeroTier y coordinar el receptor unico de EZVIZ. Tras cerrar la
sesion, `backend/verificar_sesion_fase2.py` comprueba el informe y decodifica
todos los cuadros de los MP4. La disponibilidad de este acceso no prueba
conectividad con los dos transmisores pendientes.

## Consultas posteriores

VER_ESTADO_ZEROTIER.cmd solicita elevacion de Windows y solo consulta el estado;
no vuelve a unir redes ni cambia preferencias. CONFIGURAR_ZEROTIER.ps1 conserva
la configuracion explicita para esta red; el parametro -SoloEstado la convierte
en consulta. Ninguno lee ni muestra identidad secreta ni authtoken.

La ejecucion elevada es necesaria por los permisos del cliente CLI local. No se
cambia la politica de ejecucion de PowerShell del sistema; el indicador Bypass
solo se aplica al proceso que ejecuta estos scripts locales.

Documentacion oficial: https://docs.zerotier.com/cli/ y
https://www.zerotier.com/download/.

## Estado honesto de la Fase 2

2.4 avanzo con instalacion y solicitud de ingreso; no esta cerrada sin estado OK
e IP propia. 2.5 y 2.6 siguen pendientes de autorizacion, transmisores disponibles
y pruebas de video. No se ha demostrado conectividad remota ni deteccion remota.
