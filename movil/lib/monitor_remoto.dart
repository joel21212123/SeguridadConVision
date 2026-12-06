import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';

bool esIpLocal(String valor) {
  final ip = InternetAddress.tryParse(valor);
  if (ip == null || ip.type != InternetAddressType.IPv4) return false;
  final a = ip.rawAddress;
  return a[0] == 10 ||
      (a[0] == 172 && a[1] >= 16 && a[1] <= 31) ||
      (a[0] == 192 && a[1] == 168) ||
      a[0] == 127;
}

String normalizarHuella(String value) =>
    value.replaceAll(RegExp(r'[\s:]'), '').toLowerCase();

class MonitorRemoto extends StatefulWidget {
  const MonitorRemoto({super.key});

  @override
  State<MonitorRemoto> createState() => _MonitorRemotoState();
}

class _MonitorRemotoState extends State<MonitorRemoto>
    with WidgetsBindingObserver {
  final ip = TextEditingController();
  final port = TextEditingController(text: '8766');
  final token = TextEditingController();
  final huella = TextEditingController();
  HttpClient? _client;
  Timer? _timer;
  int _generacion = 0;
  bool _ocupado = false;
  String _estado = 'Sin conexión';
  Uint8List? _imagen;
  Uint8List? _imagen2;
  String _modo = 'vivo';
  bool _ampliado = false;
  String _vistaAmpliada = 'vivo';
  final Set<String> _avisosVistos = {};
  bool _primeraLectura = true;
  Map<String, dynamic> _datos = {};

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed) _desconectar('Sesión pausada');
  }

  void _desconectar([String mensaje = 'Desconectado']) {
    _generacion++;
    _timer?.cancel();
    _timer = null;
    _client?.close(force: true);
    _client = null;
    _ocupado = false;
    if (mounted) setState(() {
      _imagen = null;
      _imagen2 = null;
      _ampliado = false;
      _avisosVistos.clear();
      _primeraLectura = true;
      _datos = {};
      _estado = mensaje;
    });
  }

  void _conectar() {
    final host = ip.text.trim();
    final puerto = int.tryParse(port.text.trim());
    final codigo = token.text.trim().toLowerCase();
    final certificado = normalizarHuella(huella.text);
    if (!esIpLocal(host) || puerto == null || puerto < 1024 || puerto > 65535 ||
        !RegExp(r'^[a-f0-9]{32}$').hasMatch(codigo) ||
        !RegExp(r'^[a-f0-9]{64}$').hasMatch(certificado)) {
      setState(() => _estado = 'Revisa la IP privada, el puerto, el código y la huella.');
      return;
    }
    _desconectar('Conectando de forma segura...');
    // Sin raíces públicas: aceptar únicamente la huella obtenida directamente del PC.
    final client = HttpClient(context: SecurityContext(withTrustedRoots: false))
      ..connectionTimeout = const Duration(seconds: 4)
      ..findProxy = ((_) => 'DIRECT')
      ..badCertificateCallback = ((cert, h, p) =>
          h == host && p == puerto && sha256.convert(cert.der).toString() == certificado);
    _client = client;
    final gen = _generacion;
    Future<void> ciclo() => _actualizar(client, host, puerto, codigo, gen);
    unawaited(ciclo());
    _timer = Timer.periodic(const Duration(milliseconds: 650), (_) {
      unawaited(ciclo());
    });
  }

  Future<Uint8List> _get(HttpClient c, String host, int puerto, String codigo,
      String ruta) async {
    final req = await c.getUrl(Uri(scheme: 'https', host: host, port: puerto, path: ruta))
        .timeout(const Duration(seconds: 5));
    req.followRedirects = false;
    req.headers.set(HttpHeaders.authorizationHeader, 'Bearer $codigo');
    final res = await req.close().timeout(const Duration(seconds: 5));
    if (res.statusCode != 200) {
      await res.drain<void>();
      if (res.statusCode == 401) throw const FormatException('Código de sesión incorrecto.');
      throw const SocketException('Sin datos recientes');
    }
    final max = ruta == '/v1/estado' ? 128000 : 2000000;
    final out = BytesBuilder(copy: false);
    await for (final bytes in res.timeout(const Duration(seconds: 5))) {
      if (out.length + bytes.length > max) throw const FormatException('Respuesta demasiado grande.');
      out.add(bytes);
    }
    return out.takeBytes();
  }

  Future<void> _actualizar(HttpClient c, String host, int puerto, String codigo, int gen) async {
    if (_ocupado || _generacion != gen) return;
    _ocupado = true;
    try {
      final s = await _get(c, host, puerto, codigo, '/v1/estado');
      final decoded = jsonDecode(utf8.decode(s));
      if (decoded is! Map<String, dynamic>) throw const FormatException('Estado inválido');
      final modo = _modo;
      Future<Uint8List?> vista(String view) async {
        final key = view == 'vivo' ? 'vista_vivo' : 'vista_analizada';
        if (decoded.containsKey(key) && decoded[key] != true) return null;
        final ruta = decoded.containsKey(key)
            ? (view == 'vivo' ? '/v1/vivo' : '/v1/analizado')
            : (view == 'vivo' ? '/v1/imagen' : null);
        if (ruta == null) return null;
        try {
          final jpeg = await _get(c, host, puerto, codigo, ruta);
          if (jpeg.length < 4 || jpeg[0] != 255 || jpeg[1] != 216) {
            throw const FormatException('Imagen inválida');
          }
          return jpeg;
        } on SocketException { return null; }
      }
      final jpeg = await vista(modo == 'analizado' ? 'analizado' : 'vivo');
      final segunda = modo == 'comparar' ? await vista('analizado') : null;
      if (!mounted || gen != _generacion || modo != _modo) return;
      final avisos = decoded['notificaciones'];
      final nuevos = <Map>[];
      if (avisos is List) {
        for (final aviso in avisos.reversed) {
          if (aviso is Map && aviso['id'] is String && _avisosVistos.add(aviso['id'])) {
            if (!_primeraLectura) nuevos.add(aviso);
          }
        }
      }
      while (_avisosVistos.length > 200) {_avisosVistos.remove(_avisosVistos.first);}
      _primeraLectura = false;
      setState(() {
        _datos = decoded;
        _imagen = jpeg;
        _imagen2 = segunda;
        _estado = decoded['video'] == true ? 'Cámara en directo' : 'Sin video actual';
      });
      if (nuevos.isNotEmpty) {
        final aviso = nuevos.last;
        final cantidad = nuevos.length;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          behavior: SnackBarBehavior.floating,
          backgroundColor: const Color(0xFF24364B),
          content: Text(cantidad == 1 ? '${aviso['titulo']}: ${aviso['detalle']}' : '$cantidad avisos nuevos · ${aviso['titulo']}'),
          duration: const Duration(seconds: 5),
        ));
      }
    } on HandshakeException {
      if (mounted && gen == _generacion) _desconectar('Certificado rechazado. Verifica la huella del PC.');
    } on FormatException catch (e) {
      if (mounted && gen == _generacion) _desconectar(e.message);
    } catch (_) {
      if (mounted && gen == _generacion) setState(() {
        _imagen = null;
        _imagen2 = null;
        _datos = {};
        _estado = 'Sin señal reciente. Comprobando conexión...';
      });
    } finally {
      if (gen == _generacion) _ocupado = false;
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _client?.close(force: true);
    ip.dispose();
    port.dispose();
    token.dispose();
    huella.dispose();
    super.dispose();
  }

  Widget _campo(TextEditingController c, String label, {bool clave = false}) =>
      Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: TextField(
          controller: c, enabled: _client == null, obscureText: clave,
          autocorrect: false, enableSuggestions: false,
          decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
        ),
      );

  Color _color(dynamic nivel) {
    if (nivel == 'alto') return Colors.redAccent;
    if (nivel == 'aviso') return Colors.amberAccent;
    return Colors.tealAccent;
  }

  void _cambiarModo(String v) {
    setState(() {
      _modo = v;
      _imagen = null;
      _imagen2 = null;
    });
  }

  String _hora(dynamic valor) {
    final d = DateTime.tryParse('$valor')?.toLocal();
    if (d == null) return '--:--';
    return '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}:${d.second.toString().padLeft(2, '0')}';
  }

  Widget _video(Uint8List? bytes, String label, String modo) => Container(
    clipBehavior: Clip.antiAlias,
    decoration: BoxDecoration(color: const Color(0xFF080E18), borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFF2A3B51))),
    child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Padding(padding: const EdgeInsets.fromLTRB(12, 6, 5, 6), child: Row(children: [
        Icon(modo == 'vivo' ? Icons.videocam_outlined : Icons.center_focus_strong,
          size: 18, color: const Color(0xFF62D7C7)),
        const SizedBox(width: 8), Expanded(child: Text(label, style: const TextStyle(fontWeight: FontWeight.w600))),
        IconButton(tooltip: 'Ampliar', icon: const Icon(Icons.fullscreen), onPressed: () {
          setState(() {_ampliado = true; _vistaAmpliada = modo;});
        }),
      ])),
      AspectRatio(aspectRatio: 16 / 9, child: bytes == null
        ? const Center(child: Text('Sin fotograma reciente', style: TextStyle(color: Colors.white54)))
        : GestureDetector(onDoubleTap: () => setState(() {_ampliado = true; _vistaAmpliada = modo;}),
            child: Image.memory(bytes, fit: BoxFit.contain, gaplessPlayback: true))),
    ]),
  );

  Widget _aviso(Map aviso) => Container(
    margin: const EdgeInsets.only(bottom: 10),
    decoration: BoxDecoration(color: const Color(0xFF172437), borderRadius: BorderRadius.circular(12),
      border: Border(left: BorderSide(color: _color(aviso['nivel']), width: 4))),
    child: ListTile(
      title: Text('${aviso['titulo'] ?? 'Indicio'}', style: TextStyle(color: _color(aviso['nivel']), fontWeight: FontWeight.w600)),
      subtitle: Text('${_hora(aviso['hora_utc'])}  ·  ${aviso['detalle'] ?? ''}'),
      trailing: const Icon(Icons.notifications_none, size: 18),
    ),
  );

  @override
  Widget build(BuildContext context) {
    final ctx = _datos['contexto'];
    final cards = _datos['cards'];
    final avisos = _datos['notificaciones'];
    final edad = _datos['edad_analisis'];
    final rendimiento = _datos['rendimiento'];
    final edadEtiqueta = edad is num ? 'Analizado hace ${edad.toStringAsFixed(1)} s' : 'Análisis sin cobertura';
    if (_ampliado) {
      final bytes = _vistaAmpliada == 'analizado' && _modo == 'comparar' ? _imagen2 : _imagen;
      return PopScope(canPop: false, onPopInvokedWithResult: (didPop, _) {
        if (!didPop) setState(() => _ampliado = false);
      }, child: Scaffold(
        backgroundColor: const Color(0xFF080E18),
        appBar: AppBar(leading: BackButton(onPressed: () => setState(() => _ampliado = false)),
          title: Text(_vistaAmpliada == 'analizado' ? edadEtiqueta : 'Vista en directo')),
        body: Center(child: bytes == null
          ? const Text('Sin fotograma reciente')
          : InteractiveViewer(minScale: 1, maxScale: 5, child: Image.memory(bytes, fit: BoxFit.contain, gaplessPlayback: true))),
      ));
    }
    return Scaffold(
      backgroundColor: const Color(0xFF0C111D),
      appBar: AppBar(backgroundColor: const Color(0xFF0C111D), title: const Text('Centro de monitoreo'),
        actions: [IconButton(tooltip: 'Desconectar', onPressed: _client == null ? null : () => _desconectar(), icon: const Icon(Icons.link_off))]),
      body: ListView(padding: const EdgeInsets.fromLTRB(16, 4, 16, 20), children: [
        Container(padding: const EdgeInsets.all(16), decoration: BoxDecoration(color: const Color(0xFF172437),
          borderRadius: BorderRadius.circular(16), border: Border.all(color: const Color(0xFF2A3B51))),
          child: Row(children: [
            Icon(Icons.circle, size: 12, color: _datos['video'] == true ? const Color(0xFF62D7C7) : Colors.amberAccent),
            const SizedBox(width: 10), Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(_estado, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
              Text('Video ${_datos['fps_video'] ?? 0} FPS  ·  IA ${_datos['fps_ia'] ?? 0} FPS', style: const TextStyle(color: Colors.white60)),
              if (rendimiento is Map && rendimiento['inferencia_ms'] is num && rendimiento['latencia_s'] is num)
                Text('IA ${(rendimiento['inferencia_ms'] as num).toStringAsFixed(0)} ms · recepción→resultado ${(rendimiento['latencia_s'] as num).toStringAsFixed(2)} s', style: const TextStyle(color: Colors.white60)),
            ])),
            const Icon(Icons.shield_outlined, color: Color(0xFF62D7C7)),
          ])),
        if (_client == null) ...[
          const SizedBox(height: 12),
          Card(color: const Color(0xFF172437), child: Padding(padding: const EdgeInsets.all(16), child:
            Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              const Text('Vincular PC', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
              const SizedBox(height: 6),
              const Text('Usa una red privada autorizada; copia código y huella directamente desde la PC.'),
              const SizedBox(height: 16),
              _campo(ip, 'IP privada de la PC'), _campo(port, 'Puerto HTTPS'),
              _campo(token, 'Código de sesión', clave: true), _campo(huella, 'Huella SHA-256 del certificado'),
              FilledButton.icon(onPressed: _conectar, icon: const Icon(Icons.lock_outline), label: const Text('Conectar')),
            ]))),
        ],
        const SizedBox(height: 14),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'vivo', label: Text('Directo'), icon: Icon(Icons.videocam_outlined)),
            ButtonSegment(value: 'analizado', label: Text('Análisis'), icon: Icon(Icons.center_focus_strong)),
            ButtonSegment(value: 'comparar', label: Text('Comparar'), icon: Icon(Icons.view_week_outlined)),
          ],
          selected: {_modo}, onSelectionChanged: (s) => _cambiarModo(s.first),
        ),
        const SizedBox(height: 12),
        _video(_imagen, _modo == 'analizado' ? edadEtiqueta : 'En directo', _modo == 'analizado' ? 'analizado' : 'vivo'),
        if (_modo == 'comparar') ...[const SizedBox(height: 10), _video(_imagen2, edadEtiqueta, 'analizado')],
        if (_datos.isNotEmpty) ...[
          const SizedBox(height: 16),
          const Text('Actividad de la escena', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          if (ctx is Map) Wrap(spacing: 8, children: [
            Chip(label: Text('Personas: ${ctx['personas'] ?? 0}')),
            Chip(label: Text('Vehículos: ${ctx['vehiculos'] ?? 0}')),
            Chip(label: Text('Otros: ${ctx['otros'] ?? 0}')),
          ]),
          const SizedBox(height: 14),
          const Text('Notificaciones de la sesión', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (avisos is List && avisos.isNotEmpty) ...[
            for (final a in avisos) if (a is Map) _aviso(a),
          ] else const Text('Aún no hay avisos.'),
          const SizedBox(height: 14),
          const Text('Estado de detección', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          if (cards is List) for (final c in cards) if (c is Map)
            Card(color: const Color(0xFF172437), child: ListTile(
              leading: Icon(Icons.circle, size: 12, color: _color(c['nivel'])),
              title: Text('${c['titulo']}'),
              subtitle: Text('${c['estado']}\n${c['detalle']}'),
            )),
        ],
        const SizedBox(height: 16),
        const Text('Experimental · Los indicios requieren revisión humana. Avisos locales mientras la app está abierta, sin despachar emergencias.'),
      ]),
    );
  }
}
