import json
from pathlib import Path
from tempfile import TemporaryDirectory
from fase4.evaluar_seguimiento import evaluar
from fase5.eventos import RegistroDemo


def ejecutar():
    filas = [(0,'cubo',1),(1,'cubo',1),(2,'cubo',None),(3,'cubo',2),
             (0,'pelota',3),(1,'pelota',3),(3,'pelota',3)]
    evento = {'camera_id':'00000000-0000-4000-8000-000000000001',
              'source_event_id':'demo-001','fecha':'2026-12-03T08:00:00-05:00',
              'estado':'pendiente','tipo':'evento_demo','origen':'simulado',
              'evidencia':{'mime':'image/png','tamano':128}}
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as carpeta:
        ruta = Path(carpeta)/'demo.sqlite'
        registro = RegistroDemo(ruta)
        alta = registro.registrar(evento)
        duplicado = not RegistroDemo(ruta).registrar(evento)
        registro.revisar(evento['camera_id'], evento['source_event_id'], 'descartado','Ejemplo ficticio')
        final = registro.consultar(evento['camera_id'], evento['source_event_id'])['estado']
        estados = [f[0] for f in registro.historial(evento['camera_id'], evento['source_event_id'])]
    return {'alcance':'simulacion offline; no detector ni tracker ejecutado',
            'seguimiento':evaluar(filas), 'eventos':{'alta':alta,'duplicado_rechazado':duplicado,'estado_final':final,'historial_estados':estados}}


if __name__ == '__main__':
    resultado = ejecutar()
    destino = Path(__file__).resolve().parent / 'resultados' / 'demo.json'
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
