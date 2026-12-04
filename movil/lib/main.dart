import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'monitor_remoto.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);

  runApp(const SeguridadVision());
}

class SeguridadVision extends StatelessWidget {
  const SeguridadVision({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Seguridad con Vision',
      theme: ThemeData(
        brightness: Brightness.dark,
        colorSchemeSeed: const Color(0xFF62D7C7),
        scaffoldBackgroundColor: const Color(0xFF0C111D),
        useMaterial3: true,
      ),
      home: const InicioSeguridad(),
    );
  }
}

class InicioSeguridad extends StatelessWidget {
  const InicioSeguridad({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Seguridad con Visión')),
    body: ListView(padding: const EdgeInsets.all(20), children: [
      Container(padding: const EdgeInsets.all(20), decoration: BoxDecoration(
        color: const Color(0xFF172437), borderRadius: BorderRadius.circular(18)),
        child: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.shield_outlined, size: 42, color: Color(0xFF62D7C7)),
          SizedBox(height: 12), Text('Centro de monitoreo', style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold)),
          Text('Seguridad con Visión • Red local', style: TextStyle(color: Colors.white60)),
        ])),
      const SizedBox(height: 6),
      const Text('Selecciona cómo deseas usar este dispositivo.'),
      const SizedBox(height: 22),
      Card(color: const Color(0xFF172437), child: ListTile(
        leading: const Icon(Icons.monitor_heart_outlined, size: 36),
        title: const Text('Ver cámara en vivo'),
        subtitle: const Text('Conéctate al monitor autorizado del PC: video, eventos y alertas.'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const MonitorRemoto())),
      )),
      const SizedBox(height: 12),
      Card(color: const Color(0xFF172437), child: ListTile(
        leading: const Icon(Icons.videocam_outlined, size: 36),
        title: const Text('Usar celular como cámara'),
        subtitle: const Text('Captura y transmisión al receptor original de la Fase 1.'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const PantallaCamara())),
      )),
      const SizedBox(height: 20),
      const Text('Los indicadores de IA requieren revisión humana.'),
    ]),
  );
}

class PantallaCamara extends StatefulWidget {
  const PantallaCamara({super.key});

  @override
  State<PantallaCamara> createState() => _PantallaCamaraState();
}

class _PantallaCamaraState extends State<PantallaCamara>
    with WidgetsBindingObserver {
  // CONFIGURACION DE CONEXION
  final ip = TextEditingController(text: '192.168.15.11');
  final clave = TextEditingController();

  // CAMARAS
  CameraController? controller;
  List<CameraDescription> camaras = [];
  int indice = 0;

  // TRANSMISION
  int enviados = 0;
  DateTime? ultimoIntento;

  // ESTADOS
  bool cargando = true;
  bool transmitiendo = false;
  bool enviandoFrame = false;
  bool tomandoFoto = false;
  bool procesando = false;
  bool cambiandoCamara = false;

  String estado = 'Preparando camara...';
  String ultimoVideo = '';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    unawaited(iniciarCamara());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    // Si Android manda la aplicacion a segundo plano,
    // intentamos detener y guardar la grabacion.
    if (state != AppLifecycleState.resumed && transmitiendo && !procesando) {
      unawaited(detenerTransmision());
    }
  }

  // ==================================================
  // CONEXION CON EL SERVIDOR PYTHON
  // ==================================================

  Uri direccion(String ruta) {
    return Uri(scheme: 'http', host: ip.text.trim(), port: 8765, path: ruta);
  }

  Map<String, String> cabeceras(String contenido) {
    return {'Content-Type': contenido, 'X-Camera-Key': clave.text.trim()};
  }

  void mostrar(String mensaje) {
    if (!mounted) return;

    setState(() {
      estado = mensaje;
    });
  }

  // ==================================================
  // INICIALIZACION DE CAMARAS
  // ==================================================

  Future<void> iniciarCamara([int nueva = 0]) async {
    if (cambiandoCamara || procesando || tomandoFoto) {
      return;
    }

    cambiandoCamara = true;

    try {
      // Si habia una grabacion, detenerla y guardarla.
      if (transmitiendo) {
        await detenerTransmision();
      }

      if (!mounted) return;

      setState(() {
        cargando = true;
      });

      final anterior = controller;
      controller = null;

      await anterior?.dispose();

      camaras = await availableCameras();

      if (camaras.isEmpty) {
        throw Exception('No se encontraron camaras');
      }

      indice = nueva % camaras.length;

      final nuevaCamara = CameraController(
        camaras[indice],
        ResolutionPreset.medium,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.yuv420,
      );

      await nuevaCamara.initialize();

      if (!mounted) {
        await nuevaCamara.dispose();
        return;
      }

      setState(() {
        controller = nuevaCamara;
        cargando = false;
        estado = 'Camara lista para transmitir';
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        cargando = false;
        estado = 'Error al abrir camara: $e';
      });
    } finally {
      cambiandoCamara = false;
    }
  }

  Future<void> cambiarCamara() async {
    if (cargando ||
        procesando ||
        tomandoFoto ||
        cambiandoCamara ||
        camaras.length < 2) {
      return;
    }

    await iniciarCamara((indice + 1) % camaras.length);
  }

  // ==================================================
  // PREPARAR FOTOGRAMAS YUV420 / NV21
  // ==================================================

  Uint8List prepararFotograma(CameraImage imagen) {
    final camara = controller!;

    final metadata = {
      'width': imagen.width,
      'height': imagen.height,
      'rotation': camara.description.sensorOrientation,
      'front': camara.description.lensDirection == CameraLensDirection.front,
      'planes': imagen.planes.map((plano) {
        return {
          'length': plano.bytes.length,
          'rowStride': plano.bytesPerRow,
          'pixelStride': plano.bytesPerPixel ?? 1,
        };
      }).toList(),
    };

    final cabecera = Uint8List.fromList(utf8.encode(jsonEncode(metadata)));

    int longitud = 4 + cabecera.length;

    for (final plano in imagen.planes) {
      longitud += plano.bytes.length;
    }

    final paquete = Uint8List(longitud);

    ByteData.sublistView(paquete).setUint32(0, cabecera.length, Endian.big);

    paquete.setRange(4, 4 + cabecera.length, cabecera);

    int posicion = 4 + cabecera.length;

    for (final plano in imagen.planes) {
      paquete.setRange(posicion, posicion + plano.bytes.length, plano.bytes);

      posicion += plano.bytes.length;
    }

    return paquete;
  }

  // ==================================================
  // RECIBIR Y ENVIAR FRAMES
  // ==================================================

  void recibirFrame(CameraImage imagen) {
    if (!transmitiendo || enviandoFrame) return;

    // Android puede entregar 3 planos YUV o 1 NV21.
    if (imagen.planes.length != 3 && imagen.planes.length != 1) {
      mostrar('Formato de imagen no compatible');
      return;
    }

    final ahora = DateTime.now();

    if (ultimoIntento != null &&
        ahora.difference(ultimoIntento!).inMilliseconds < 200) {
      return;
    }

    ultimoIntento = ahora;
    enviandoFrame = true;

    unawaited(enviarFotograma(imagen));
  }

  Future<void> enviarFotograma(CameraImage imagen) async {
    try {
      final paquete = prepararFotograma(imagen);

      final respuesta = await http
          .post(
            direccion('/frame'),
            headers: cabeceras('application/octet-stream'),
            body: paquete,
          )
          .timeout(const Duration(seconds: 4));

      if (respuesta.statusCode == 200) {
        enviados++;

        if (transmitiendo && enviados % 5 == 0) {
          mostrar(
            'Transmitiendo y grabando\n'
            'Fotogramas enviados: $enviados',
          );
        }
      } else if (transmitiendo) {
        mostrar(
          'Error HTTP ${respuesta.statusCode}\n'
          '${respuesta.body}',
        );
      }
    } catch (e) {
      if (transmitiendo) {
        mostrar('Error enviando video: $e');
      }
    } finally {
      enviandoFrame = false;
    }
  }

  // ==================================================
  // INICIAR TRANSMISION + GRABACION AUTOMATICA
  // ==================================================

  Future<void> iniciarTransmision() async {
    final camara = controller;

    if (procesando || tomandoFoto || cargando || transmitiendo) {
      return;
    }

    if (camara == null || !camara.value.isInitialized) {
      mostrar('La camara no esta lista');
      return;
    }

    if (ip.text.trim().isEmpty || clave.text.trim().isEmpty) {
      mostrar('Introduce la IP y clave del servidor');
      return;
    }

    setState(() {
      procesando = true;
      estado = 'Conectando con Python...';
    });

    bool servidorIniciado = false;

    try {
      // Verificar si el servidor esta disponible.
      final salud = await http
          .get(direccion('/health'))
          .timeout(const Duration(seconds: 5));

      if (salud.statusCode != 200) {
        throw Exception('El servidor no responde');
      }

      // Avisar a Python que debe comenzar a grabar.
      final inicio = await http
          .post(direccion('/start'), headers: cabeceras('application/json'))
          .timeout(const Duration(seconds: 10));

      if (inicio.statusCode != 200) {
        throw Exception(
          'No se pudo iniciar la grabacion: '
          '${inicio.body}',
        );
      }

      servidorIniciado = true;

      enviados = 0;
      ultimoIntento = null;

      // Habilitar la recepcion antes del primer frame.
      transmitiendo = true;

      await camara.startImageStream(recibirFrame);

      mostrar(
        'GRABACION INICIADA\n'
        'Enviando video al servidor Python',
      );
    } catch (e) {
      transmitiendo = false;

      // Si Python ya inicio una sesion, cerrarla.
      if (servidorIniciado) {
        try {
          await http
              .post(direccion('/stop'), headers: cabeceras('application/json'))
              .timeout(const Duration(seconds: 5));
        } catch (_) {
          // Python tiene un cierre por inactividad.
        }
      }

      mostrar('Error al iniciar transmision: $e');
    } finally {
      if (mounted) {
        setState(() {
          procesando = false;
        });
      }
    }
  }

  // ==================================================
  // DETENER TRANSMISION + GUARDAR MP4
  // ==================================================

  Future<void> detenerTransmision() async {
    if (!transmitiendo || procesando) return;

    setState(() {
      procesando = true;
      transmitiendo = false;
      estado = 'Deteniendo y guardando video...';
    });

    try {
      final camara = controller;

      // Detener el envio desde Android.
      if (camara != null && camara.value.isStreamingImages) {
        try {
          await camara.stopImageStream();
        } catch (e) {
          debugPrint('Error deteniendo imagenes: $e');
        }
      }

      // Esperar los ultimos paquetes en curso.
      for (int i = 0; enviandoFrame && i < 50; i++) {
        await Future.delayed(const Duration(milliseconds: 100));
      }

      // Ordenar a Python finalizar el MP4.
      final respuesta = await http
          .post(direccion('/stop'), headers: cabeceras('application/json'))
          .timeout(const Duration(seconds: 10));

      final datos = jsonDecode(respuesta.body);

      if (respuesta.statusCode == 200 && datos['guardado'] == true) {
        final nombre = datos['archivo'];
        final cantidad = datos['fotogramas'];
        final bytes = datos['bytes'];

        if (!mounted) return;

        setState(() {
          ultimoVideo = nombre.toString();
          estado =
              'VIDEO GUARDADO CORRECTAMENTE\n'
              'Archivo: $nombre\n'
              'Fotogramas: $cantidad\n'
              'Tamano: $bytes bytes';
        });
      } else {
        mostrar(
          'No se pudo confirmar el guardado:\n'
          '${datos['error'] ?? respuesta.body}',
        );
      }
    } catch (e) {
      mostrar(
        'Transmision detenida.\n'
        'No se pudo confirmar el guardado: $e',
      );
    } finally {
      if (mounted) {
        setState(() {
          procesando = false;
        });
      }
    }
  }

  // ==================================================
  // CAPTURAR Y ENVIAR FOTOGRAFIAS
  // ==================================================

  Future<void> tomarFotografia() async {
    final camara = controller;

    if (camara == null ||
        !camara.value.isInitialized ||
        tomandoFoto ||
        procesando ||
        cargando) {
      return;
    }

    if (ip.text.trim().isEmpty || clave.text.trim().isEmpty) {
      mostrar('Introduce la IP y clave del servidor');
      return;
    }

    setState(() {
      tomandoFoto = true;
      estado = 'Guardando fotografia...';
    });

    try {
      late http.Response respuesta;

      if (transmitiendo) {
        // Foto del ultimo frame recibido por Python.
        respuesta = await http
            .post(
              direccion('/snapshot'),
              headers: cabeceras('application/json'),
            )
            .timeout(const Duration(seconds: 10));
      } else {
        // Foto tomada directamente por Android.
        final foto = await camara.takePicture();
        final bytes = await foto.readAsBytes();

        respuesta = await http
            .post(
              direccion('/captura'),
              headers: cabeceras('image/jpeg'),
              body: bytes,
            )
            .timeout(const Duration(seconds: 10));
      }

      if (respuesta.statusCode == 200) {
        final datos = jsonDecode(respuesta.body);

        mostrar(
          'FOTOGRAFIA GUARDADA\n'
          '${datos['archivo'] ?? 'Captura recibida'}',
        );
      } else {
        mostrar(
          'Error HTTP ${respuesta.statusCode}\n'
          '${respuesta.body}',
        );
      }
    } catch (e) {
      mostrar('Error al guardar fotografia: $e');
    } finally {
      if (mounted) {
        setState(() {
          tomandoFoto = false;
        });
      }
    }
  }

  // ==================================================
  // CERRAR CONTROLADORES
  // ==================================================

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);

    // El servidor Python tambien cierra grabaciones
    // que dejan de recibir video por desconexion.
    transmitiendo = false;

    controller?.dispose();
    ip.dispose();
    clave.dispose();

    super.dispose();
  }

  // ==================================================
  // INTERFAZ DE USUARIO
  // ==================================================

  @override
  Widget build(BuildContext context) {
    final camara = controller;

    final ocupado = cargando || procesando || tomandoFoto || cambiandoCamara;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Seguridad con Vision'),
        centerTitle: true,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // VISTA DE CAMARA
            if (cargando)
              const SizedBox(
                height: 250,
                child: Center(child: CircularProgressIndicator()),
              )
            else if (camara != null && camara.value.isInitialized)
              ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: AspectRatio(
                  aspectRatio: camara.value.aspectRatio,
                  child: CameraPreview(camara),
                ),
              )
            else
              const Center(child: Text('Camara no disponible')),

            const SizedBox(height: 16),

            // CAMBIAR CAMARA
            OutlinedButton.icon(
              onPressed: ocupado || camaras.length < 2 ? null : cambiarCamara,
              icon: const Icon(Icons.cameraswitch),
              label: const Text('Cambiar camara'),
            ),

            const SizedBox(height: 12),

            // IP DE LA LAPTOP
            TextField(
              controller: ip,
              enabled: !transmitiendo && !procesando,
              decoration: const InputDecoration(
                labelText: 'Direccion IP de la laptop',
                prefixIcon: Icon(Icons.wifi),
                border: OutlineInputBorder(),
              ),
            ),

            const SizedBox(height: 12),

            // CLAVE DEL SERVIDOR
            TextField(
              controller: clave,
              enabled: !transmitiendo && !procesando,
              obscureText: true,
              autocorrect: false,
              enableSuggestions: false,
              decoration: const InputDecoration(
                labelText: 'Clave del servidor Python',
                prefixIcon: Icon(Icons.key),
                border: OutlineInputBorder(),
              ),
            ),

            const SizedBox(height: 16),

            // INICIAR / DETENER Y GUARDAR
            FilledButton.icon(
              onPressed: ocupado
                  ? null
                  : transmitiendo
                  ? detenerTransmision
                  : iniciarTransmision,
              icon: Icon(
                procesando
                    ? Icons.hourglass_top
                    : transmitiendo
                    ? Icons.stop_circle
                    : Icons.videocam,
              ),
              label: Text(
                procesando
                    ? 'Procesando...'
                    : transmitiendo
                    ? 'Detener y guardar video'
                    : 'Iniciar transmision y grabacion',
              ),
            ),

            const SizedBox(height: 10),

            // CAPTURAR FOTO
            FilledButton.tonalIcon(
              onPressed: ocupado || camara == null ? null : tomarFotografia,
              icon: const Icon(Icons.camera_alt),
              label: const Text('Capturar fotografia'),
            ),

            const SizedBox(height: 18),

            // INFORMACION DE ESTADO
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  children: [
                    Icon(
                      transmitiendo
                          ? Icons.fiber_manual_record
                          : Icons.videocam_off,
                      color: transmitiendo ? Colors.redAccent : Colors.grey,
                      size: 32,
                    ),

                    const SizedBox(height: 8),

                    Text(estado, textAlign: TextAlign.center),

                    if (transmitiendo) ...[
                      const SizedBox(height: 8),
                      const Text(
                        'REC - Grabando en la laptop',
                        style: TextStyle(
                          color: Colors.redAccent,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),

            // ULTIMO VIDEO GUARDADO
            if (ultimoVideo.isNotEmpty) ...[
              const SizedBox(height: 12),

              Card(
                child: ListTile(
                  leading: const Icon(
                    Icons.check_circle,
                    color: Colors.greenAccent,
                  ),
                  title: const Text('Ultimo video guardado'),
                  subtitle: Text(ultimoVideo),
                ),
              ),
            ],

            const SizedBox(height: 12),

            const Text(
              'Prueba local de video: hasta 5 FPS.\n'
              'Al detener, Python finaliza el archivo MP4.\n'
              'Limite de grabacion del servidor: 120 segundos.',
              textAlign: TextAlign.center,
              style: TextStyle(color: Colors.grey),
            ),
          ],
        ),
      ),
    );
  }
}
