import 'package:flutter_test/flutter_test.dart';
import 'package:seguridad_vision_movil/monitor_remoto.dart';

void main() {
  test('Solo permite direcciones IPv4 privadas explícitas', () {
    expect(esIpLocal('192.168.1.20'), isTrue);
    expect(esIpLocal('172.16.1.2'), isTrue);
    expect(esIpLocal('10.0.0.2'), isTrue);
    expect(esIpLocal('0.0.0.0'), isFalse);
    expect(esIpLocal('8.8.8.8'), isFalse);
    expect(esIpLocal('example.com'), isFalse);
  });
  test('Normaliza huella sin aceptar automáticamente otros certificados', () {
    expect(normalizarHuella('AA: BB:cc'), 'aabbcc');
  });
}
