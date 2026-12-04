# Seguridad con Visión — visor Android local

La app ahora ofrece dos modos: ver el monitor de la PC y usar el teléfono como cámara (captura de Fase 1 conservada). El visor es de solo lectura y usa un código efímero + huella de certificado HTTPS. No requiere cuenta Supabase, no cambia la API de Fase 6 y no envía comandos al monitor.

## Preparar el PC

Desde la raíz de main tras instalar el entorno de visión y los pesos:

~~~powershell
$py = (Resolve-Path .\fase8\.venv-vision\Scripts\python.exe).Path
& $py -m pip install -r .\fase8\requirements-movil.txt
ipconfig
~~~

Identificar la IPv4 privada real de la PC en la misma red autorizada que el teléfono. **No** copiar las IP del ejemplo sin sustituirlas. Para webcam/OBS:

~~~powershell
$pc = Read-Host "IPv4 privada de esta PC"
& $py .\fase8\monitor_integral.py --source 0 --device auto --perfil ligero --movil-host $pc --movil-port 8766 --duracion 1800 --guardar-resultados
~~~

Para cámara IP, sustituir `--source 0` por `--source-env SCV_CAMARA_URL`; configurar URL privada como explica [la guía](../fase8/GUIA_CAMARAS_REALES.md). Agregar opcionalmente audio o acceso. La consola muestra IP:puerto, código aleatorio de sesión de 32 caracteres y huella SHA-256 de 64 caracteres; copiarlos directamente desde la PC al móvil. El certificado y el código cambian al reiniciar. No compartirlos públicamente.

Si el firewall pregunta, permitir **solo** redes privadas autorizadas y el puerto explícito en la interfaz local. No abrir puertos del router, no enlazar 0.0.0.0, no desactivar el firewall ni instalar el certificado como raíz global. No usar fuera de la red sin una solución de acceso remoto autenticado evaluada.

## Compilar el APK (Flutter)

Desde un clon completo (si se hizo clone disperso, ejecutar `git sparse-checkout add '/movil/'`):

~~~powershell
cd movil
flutter doctor
flutter pub get
flutter analyze
flutter test
flutter build apk --release
~~~

El APK generado por Flutter queda en `build/app/outputs/flutter-apk/app-release.apk`. Instalar solo tu compilación local autorizada o usar `flutter run` con el dispositivo conectado. El código de la app está en `lib/main.dart` y `lib/monitor_remoto.dart`. La captura histórica conserva HTTP local; el **nuevo visor** usa exclusivamente HTTPS con pin de huella. No se ha compilado el APK en este entorno sin SDK Flutter.

## Vincular y ver

1. Conectar PC y teléfono a una red privada autorizada.
2. En Seguridad con Visión, elegir **Ver cámara en vivo**.
3. Ingresar IP de PC, puerto 8766, código de sesión y huella exacta de la consola. Conectar.
4. Ver la misma imagen del monitor, estados de episodios, recuento de personas/vehículos, audio clasificado y últimos episodios. La imagen móvil se actualiza hasta 2 FPS, sin grabación. Si la señal vence, no presenta el último cuadro como directo.
5. Desconectar al terminar. El móvil no conserva el código ni el video de la sesión.

Una instancia del monitor sirve una cámara. Para otra fuente autorizada, seleccionar la IP/puerto de otra instancia que esté en ejecución (puertos distintos), sin prometer rendimiento multicámara. El emparejamiento no sustituye un sistema multiusuario ni roles de Supabase. La interfaz no permite revisar evidencias en la nube ni notificaciones push.

**Verificado localmente:** servidor HTTPS real en loopback, pin de huella, token exigido, lectura de estado e imagen, rechazo de datos vencidos. Pendiente: compilación Flutter, enlace real Android–Windows, uso de cámara real y medición de latencia y estabilidad.

## Vistas y notificaciones del cliente renovado

Seleccionar Directo, Análisis o Comparar sin cambiar la vista del PC. Pulsar el icono Ampliar o tocar dos veces la imagen para abrirla en grande; el botón Atrás vuelve al panel. Los estados de cada detector y el historial de hasta cien notificaciones se reciben del monitor. Los avisos nuevos se muestran dentro de la app mientras se encuentra abierta y conectada; no hay push en segundo plano. El canal HTTPS y emparejamiento se mantienen; los endpoints de lectura de las dos vistas rechazan imágenes sin cobertura reciente. Recompilar APK tras actualizar main.
