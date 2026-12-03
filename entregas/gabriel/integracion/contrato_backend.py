"""Local mock contract; does not communicate with any service."""
from datetime import datetime
from uuid import UUID

ESTADOS = {'pendiente', 'revisado', 'descartado'}
MAX_BYTES = 2 * 1024 * 1024


def validar_evento(datos):
    if datos.get('origen') != 'simulado':
        raise ValueError('Solo datos simulados')
    UUID(datos['camera_id'])
    clave = datos['source_event_id']
    if not isinstance(clave, str) or not clave.strip():
        raise ValueError('source_event_id vacío')
    fecha = datetime.fromisoformat(datos['fecha'])
    if fecha.utcoffset() is None:
        raise ValueError('Fecha sin zona horaria')
    if datos['estado'] not in ESTADOS:
        raise ValueError('Estado inválido')
    if datos.get('tipo') != 'evento_demo':
        raise ValueError('Solo tipo ficticio evento_demo')


def validar_metadatos_evidencia(mime, tamano):
    if mime not in {'image/jpeg', 'image/png'}:
        raise ValueError('Formato declarado inválido')
    if type(tamano) is not int or not 0 < tamano <= MAX_BYTES:
        raise ValueError('Tamaño declarado inválido')
    # No se reciben archivos ni se certifica su contenido.
