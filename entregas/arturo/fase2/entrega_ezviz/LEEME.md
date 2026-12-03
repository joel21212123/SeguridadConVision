# Prueba de EZVIZ con Arturo

Preparado el 27/10/2026. Ruta prevista: EZVIZ -> PC del propietario -> ZeroTier -> laptop de Arturo con IA.
Este paquete esta preparado para Windows. La PC del propietario debe estar en
la misma red local que la EZVIZ y conectada a ZeroTier. No se necesita YOLO ni GPU
en esa PC; la deteccion se ejecuta en la laptop de Arturo.

## Primero: reutilizar lo que ya funcionaba

Si ya existe un transmisor Python que funciono con otro companero, ejecuta ese
mismo script. No es necesario instalar este puente adicional. Indica a Arturo:

- Nombre del transmisor y protocolo: HTTP/MJPEG, RTSP o socket TCP propio.
- IP ZeroTier actual de la PC, puerto y ruta exactos; por ejemplo, la URL completa
  del emisor si dispone de ella. No compartir claves de la camara ni de la cuenta.
- Si acepta un receptor a la vez, coordinar el cierre del receptor anterior.
- Autorizar la nueva IP de Arturo en las restricciones del transmisor y en la
  regla de firewall existente, conservando las IP permitidas de otros companeros.

El monitor de Arturo acepta HTTP/MJPEG y RTSP. Un transmisor de sockets con
cabeceras propias requiere adaptar el receptor a su formato; su IP y puerto por
si solos no bastan. No se debe usar la IP ZeroTier de la PC como si fuera la IP
LAN de la camara.

## ZeroTier: requisito antes de conectar

Red del proyecto: `b103a835d2dd2f76`.
El administrador debe autorizar la laptop de Arturo, nodo **f5ef2ac278**.
La consulta del 27/10 aun devuelve **ACCESS_DENIED**, sin IP asignada.
Arturo ejecuta `VER_ESTADO_ZEROTIER.cmd` y comunica su IP cuando aparezca estado OK.
No reutilizar ni cambiar las IP de otros integrantes.

La IP historica de la PC de la EZVIZ es **10.250.35.170**; el propietario debe
confirmar que sigue asignada. La IP local de la EZVIZ es distinta y se conoce en
su casa: no esta incluida en este paquete.

## Alternativa: puente incluido, solo si se necesita

1. Descomprimir el ZIP en una carpeta. Tener Python 3.11 para Windows disponible
   con el lanzador `py`. Ejecutar `1_INSTALAR.cmd`: crea un entorno propio e instala
   OpenCV y NumPy desde PyPI. No altera el entorno del transmisor anterior.
2. Obtener la **URL RTSP que funcione localmente** para esa EZVIZ y firmware.
   Si el transmisor anterior ya abre la camara, usar su ruta real. No resetear la
   camara, no abrir puertos del router y no desactivar su seguridad para esta prueba.
   EZVIZ documenta Vista en directo LAN y rutas RTSP para modelos compatibles;
   no se ha verificado desde aqui la disponibilidad ni la ruta de esta H8c Pro 2K.
   El usuario local debe comprobarlo en la app/configuracion o su transmisor anterior.
3. Desde PowerShell **como administrador**, entrar a esta carpeta y ejecutar:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2_FIREWALL.ps1
   ```

   Introducir la IP ZeroTier de su PC y la IP ya asignada a Arturo. Crea una regla
   nueva exclusivamente para TCP **8766**, esas dos IP y la interfaz ZeroTier.
   8766 es el puerto elegido para este puente nuevo, no el puerto conocido del
   transmisor anterior. No modifica sus reglas ni abre la camara a Internet.
4. Ejecutar `3_TRANSMITIR.cmd`. Introducir las mismas dos IP y la URL RTSP completa.
   Esta ultima se pide sin mostrarla y no se guarda en un archivo. Puede contener
   el usuario y la clave local de la camara; escribirlos solo en la propia PC.
   Esperar el mensaje **VIDEO PARA ARTURO**. Si no llega imagen en 30 segundos,
   revisar primero la conexion local a la EZVIZ.
5. Compartir con Arturo unicamente la URL de salida. Si la PC conserva su IP
   anterior, sera `http://10.250.35.170:8766/video`. Solo es valida si el puente
   esta ejecutandose correctamente. Mantener esa consola abierta.

Este puente admite un receptor de video simultaneo y rechaza otras IP a nivel
de aplicacion, ademas de la regla de firewall. Lee solo el ultimo cuadro, transmite
sin audio a un maximo de 10 FPS por defecto y reduce el ancho a 1280 si es mayor.
No graba ni ejecuta IA en el equipo emisor. HTTP circula por la red privada ZeroTier;
no usar este programa como servidor publico ni configurar reenvio de puertos.
Ctrl+C detiene el puente. Para retirar solamente su regla al terminar:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2_FIREWALL.ps1 -Quitar
```

No ejecutar dos transmisores simultaneos si la camara o el puente anterior limita
las conexiones. Cerrar el receptor del otro companero antes de empezar esta prueba.

## En la laptop de Arturo

1. Comprobar ZeroTier en estado OK y obtener IP propia.
2. Ejecutar `INICIAR_CAMARA_REMOTA.cmd` e introducir la URL real de video.
3. Comprobar imagen, detecciones con CUDA, S para foto y V para MP4. Q cierra.
4. Para prueba acotada de tres minutos con foto y clip de 15 segundos, Arturo
   ejecuta `VALIDAR_EZVIZ.cmd` en su proyecto con la URL remota.
5. Revisar el informe y las evidencias. Estar preparado no demuestra conexion:
   la prueba con la EZVIZ real sigue pendiente.

## Validacion realizada aqui

Pasaron seis pruebas locales: contenido MJPEG, decodificacion por OpenCV, estado
sin credenciales, restriccion de IP, receptor unico y rechazo de escucha global
en la configuracion. No se ha ejecutado este
paquete en la PC del companero ni conectado con su EZVIZ. La regla de firewall
esta preparada para ejecutar alli y no se aplico en la laptop de Arturo.

Fuentes oficiales:
- https://m-support.ezviz.com/faq/article/How-to-use-LAN-Live-View
- https://support.ezviz.com/product/c6n%2B2k%2B/9046 (ejemplo de RTSP de otro modelo; no confirma la ruta de H8c)
- https://docs.zerotier.com/cli/
