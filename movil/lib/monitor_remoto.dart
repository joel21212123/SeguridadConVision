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
    final max = ruta == '/v1/imagen' ? 2000000 : 128000;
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
      final jpeg = await _get(c, host, puerto, codigo, '/v1/imagen');
      if (jpeg.length < 4 || jpeg[0] != 255 || jpeg[1] != 216) {
        throw const FormatException('Imagen inválida');
      }
      if (!mounted || gen != _generacion) return;
      setState(() {
        _datos = decoded;
        _imagen = jpeg;
        _estado = decoded['video'] == true ? 'Conectado · Cámara en directo' : 'Conectado · Sin video actual';
      });
    } on HandshakeException {
      if (mounted && gen == _generacion) _desconectar('Certificado rechazado. Verifica la huella del PC.');
    } on FormatException catch (e) {
      if (mounted && gen == _generacion) _desconectar(e.message);
    } catch (_) {
      if (mounted && gen == _generacion) setState(() {
        _imagen = null;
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

  @override
  Widget build(BuildContext context) {
    final ctx = _datos['contexto'];
    final riesgo = _datos['riesgo'];
    final eps = _datos['episodios'];
    final ultimos = _datos['ultimos'];
    return Scaffold(
      appBar: AppBar(title: const Text('Monitor en vivo')),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              const Text('Vincular PC', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
              const Text('Conecta ambos dispositivos a una red privada autorizada. Copia el código y la huella que aparecen en la PC.'),
              const SizedBox(height: 14),
              _campo(ip, 'IP de la PC'),
              _campo(port, 'Puerto HTTPS'),
              _campo(token, 'Código de sesión', clave: true),
              _campo(huella, 'Huella SHA-256 del certificado'),
              FilledButton.icon(
                onPressed: _client == null ? _conectar : () => _desconectar(),
                icon: Icon(_client == null ? Icons.lock_outline : Icons.link_off),
                label: Text(_client == null ? 'Conectar' : 'Desconectar'),
              ),
              const SizedBox(height: 8),
              Text(_estado, style: TextStyle(color: _datos['video'] == true ? Colors.tealAccent : Colors.amberAccent)),
            ]),
          ),
        ),
        const SizedBox(height: 12),
        Card(child: AspectRatio(
          aspectRatio: 16 / 9,
          child: _imagen == null
              ? const Center(child: Column(mainAxisSize: MainAxisSize.min, children: [
                  Icon(Icons.videocam_off_outlined, size: 40),
                  SizedBox(height: 8), Text('Sin fotograma reciente'),
                ]))
              : InteractiveViewer(
                  minScale: 1, maxScale: 4,
                  child: Image.memory(_imagen!, fit: BoxFit.contain, gaplessPlayback: true)),
        )),
        if (_datos.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text('Actividad · ${_datos['fps_video'] ?? 0} FPS de video', style: Theme.of(context).textTheme.titleLarge),
          if (ctx is Map) Wrap(spacing: 8, children: [
            Chip(label: Text('Personas: ${ctx['personas'] ?? 0}')),
            Chip(label: Text('Vehículos: ${ctx['vehiculos'] ?? 0}')),
            Chip(label: Text('Otros: ${ctx['otros'] ?? 0}')),
          ]),
          if (riesgo is Map) Card(child: ListTile(
            leading: Icon(Icons.warning_amber_rounded, color: _color(riesgo['nivel'])),
            title: Text('${riesgo['linea'] ?? 'Sin resultado'}'),
            subtitle: Text('${riesgo['detalle'] ?? ''}'),
          )),
          if (eps is Map) for (final e in eps.entries)
            if (e.value is Map) Card(child: ListTile(
              leading: Icon(Icons.timeline, color: _color(e.value['nivel'])),
              title: Text('${e.key.toString().toUpperCase()}: ${e.value['estado']}'),
              subtitle: Text('${e.value['detalle']}'),
            )),
          ListTile(leading: const Icon(Icons.graphic_eq), title: Text('Audio: ${_datos['audio'] ?? 'Sin audio'}')),
          if (ultimos is List && ultimos.isNotEmpty) ...[
            Text('Últimos episodios', style: Theme.of(context).textTheme.titleLarge),
            for (final r in ultimos) if (r is Map) Card(child: ListTile(
              title: Text('${r['tipo']}: ${r['accion']}'),
              subtitle: Text('Entre indicios: ${r['duracion_entre_indicios_s']} s\n${r['fin_decision_utc']}'),
            )),
          ],
        ],
        const SizedBox(height: 14),
        const Text('Experimental. Los avisos requieren revisión humana. No confirma delitos, lesiones ni emergencias. El teléfono no almacena video ni código de sesión.'),
      ]),
    );
  }
}
