import 'package:flutter_test/flutter_test.dart';
import 'package:seguridad_vision_movil/main.dart';

void main() {
  test('Seguridad con Vision se puede crear correctamente', () {
    const aplicacion = SeguridadVision();

    expect(aplicacion, isA<SeguridadVision>());
  });
}
