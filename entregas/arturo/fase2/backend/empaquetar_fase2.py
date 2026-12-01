"""Paquete de entrega sin entorno, datasets ni imágenes/videos personales."""
import hashlib
import json
from pathlib import Path
import zipfile

RAIZ = Path(__file__).resolve().parent.parent


def main():
    salida = RAIZ.parent/'SeguridadConVision_FASE2_2026-11-30.zip'
    archivos = set()
    for p in RAIZ.iterdir():
        if p.is_file() and (p.suffix.lower() in {'.py', '.md', '.txt', '.cmd', '.ps1', '.yaml', '.yml'} or p.name == '.gitignore'):
            archivos.add(p)
    for carpeta in ['backend', 'mobile', 'movil', 'entrega_ezviz', 'docs']:
        for p in (RAIZ/carpeta).rglob('*'):
            if not p.is_file(): continue
            partes = p.relative_to(RAIZ).parts
            if any(x in {'datos', '__pycache__', '.git', '.dart_tool', 'build', '.gradle', 'node_modules'} or x.startswith('.venv') for x in partes): continue
            if p.name.startswith('.env') or p.name in {'local.properties', 'key.properties'} or p.suffix.lower() in {'.jks', '.keystore', '.pyc', '.zip'}: continue
            archivos.add(p)
    nombres = [
        'yoloe-11s-seg-pf.pt',
        'modelos/precision_fase2/perfil_evaluado.json',
        'modelos/precision_fase2/20261028_174527/weights/best.pt',
        'entrega_fase2/INFORME_FASE_2_ENTREGA.pdf',
        'entrega_fase2/INFORME_FASE_2_ENTREGA.md',
        'backend/datos/fase_02/pruebas_2026-11-30.txt',
        'backend/datos/fase_02/validacion_seguimiento_2026-11-30.json',
        'backend/datos/fase_02/evaluaciones/20261130_184820_fa682b34.json',
        'backend/datos/fase_02/evaluaciones/20261130_185142_a5928d86.json',
        'backend/datos/fase_02/evaluaciones/verificaciones/20261130_184820_fa682b34.json',
    ]
    for n in ['evaluacion_actual.json', 'evaluacion_candidato_40.json', 'evaluacion_combinado.json', 'evaluacion_privada_combinado.json']:
        nombres.append('backend/datos/fase_02/openimages/'+n)
    archivos.update(RAIZ/n for n in nombres)
    for p in archivos:
        if not p.is_file(): raise FileNotFoundError(p)
    leeme = '''SEGURIDAD CON VISION - ENTREGA LOCAL DE FASE 2 - 30/11/2026

1. Leer entrega_fase2/INFORME_FASE_2_ENTREGA.pdf (7 paginas).
2. En la laptop original, usar la carpeta de trabajo con su entorno .venv.
3. Para otra PC: extraer todo el ZIP y ejecutar INSTALAR_DEMO.cmd.
   Requiere Python 3.11 e Internet. Elegir CPU o CUDA segun el equipo.
   El instalador no fue validado en una segunda PC.
4. Ejecutar PROBAR_SEGUIMIENTO.cmd o PROBAR_PRECISION_MEJORADA.cmd.
   Q: salir; S: foto; V: MP4; F: posible error; A: captura automatica.

Incluye codigo, modelos usados, informe PDF y fuente editable Markdown,
resultados de pruebas y reportes JSON. No incluye .venv, datasets completos,
fotos ni videos personales. Los reportes mencionan evidencias originales que
permanecen en la laptop y no pueden reabrirse desde esta copia reducida.

Deteccion combinada YOLOE11s PF + especialista YOLO11n para celular/audifonos.
Seguimiento ByteTrack con IDs temporales; no identifica personas ni une camaras.
Todavia hay errores de clasificacion y omisiones: consultar el informe.
Pendiente externo: autorizar ZeroTier y validar las camaras USB/EZVIZ previstas.
Armas y violencia no se validan en esta entrega.

Los lanzadores de experimentos historicos pueden requerir pesos adicionales.
Los pesos incluidos corresponden a la demo principal. Los componentes de
terceros conservan sus licencias; Ultralytics utiliza AGPL-3.0 o licencia
comercial segun el caso: https://www.ultralytics.com/license
'''
    manifiesto = []
    with zipfile.ZipFile(salida, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr('SeguridadConVision/LEEME_ENTREGA.txt', leeme)
        for p in sorted(archivos):
            rel = p.relative_to(RAIZ).as_posix()
            z.write(p, 'SeguridadConVision/'+rel)
            manifiesto.append(dict(archivo=rel, bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
        z.writestr('SeguridadConVision/MANIFIESTO_SHA256.json', json.dumps(manifiesto, indent=2, ensure_ascii=False))
    with zipfile.ZipFile(salida) as z:
        assert z.testzip() is None
        assert not any('/.venv/' in n or n.lower().endswith(('.mp4', '.env', '.jks'))
                       or ('/backend/datos/' in n and n.lower().endswith(('.jpg', '.jpeg', '.png')))
                       for n in z.namelist())
        for f in manifiesto:
            assert hashlib.sha256(z.read('SeguridadConVision/'+f['archivo'])).hexdigest() == f['sha256']
        perfil = json.loads(z.read('SeguridadConVision/modelos/precision_fase2/perfil_evaluado.json'))
        pesos = z.read('SeguridadConVision/modelos/precision_fase2/'+perfil['modelo'].replace('\\', '/'))
        assert hashlib.sha256(pesos).hexdigest() == perfil['sha256']
    print(json.dumps(dict(zip=str(salida), archivos=len(manifiesto)+2,
                          MB=round(salida.stat().st_size/2**20, 2),
                          verificacion='CRC y todos los hashes SHA-256 correctos'), ensure_ascii=False))


if __name__ == '__main__':
    main()
