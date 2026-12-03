"""SQLite sandbox for fictional workflow events, with no external actions."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from integracion.contrato_backend import validar_evento, validar_metadatos_evidencia


class RegistroDemo:
    def __init__(self, ruta):
        self.ruta = ruta
        with closing(sqlite3.connect(ruta)) as db, db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS eventos(
                  camera_id TEXT NOT NULL, source_event_id TEXT NOT NULL,
                  datos TEXT NOT NULL, estado TEXT NOT NULL,
                  PRIMARY KEY(camera_id, source_event_id));
                CREATE TABLE IF NOT EXISTS historial(
                  id INTEGER PRIMARY KEY, camera_id TEXT NOT NULL,
                  source_event_id TEXT NOT NULL, estado TEXT NOT NULL,
                  fecha TEXT NOT NULL, motivo TEXT NOT NULL);
            ''')

    @staticmethod
    def _historial(db, camara, clave, estado, motivo):
        db.execute('INSERT INTO historial(camera_id,source_event_id,estado,fecha,motivo) VALUES(?,?,?,?,?)',
                   (camara, clave, estado, datetime.now(timezone.utc).isoformat(), motivo))

    def registrar(self, datos):
        validar_evento(datos)
        if datos['estado'] != 'pendiente':
            raise ValueError('El estado inicial debe ser pendiente')
        permitidos = {'camera_id', 'source_event_id', 'fecha', 'estado', 'tipo', 'origen', 'evidencia'}
        if set(datos) - permitidos:
            raise ValueError('Campos adicionales no admitidos')
        if 'evidencia' in datos:
            e = datos['evidencia']
            if set(e) != {'mime', 'tamano'}:
                raise ValueError('Solo metadatos ficticios de evidencia')
            validar_metadatos_evidencia(e['mime'], e['tamano'])
        contenido = json.dumps(datos, sort_keys=True, ensure_ascii=False)
        camara, clave = datos['camera_id'], datos['source_event_id']
        with closing(sqlite3.connect(self.ruta)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            fila = db.execute('SELECT datos FROM eventos WHERE camera_id=? AND source_event_id=?', (camara, clave)).fetchone()
            if fila:
                if fila[0] != contenido:
                    raise ValueError('Conflicto: misma clave, contenido distinto')
                return False
            db.execute('INSERT INTO eventos VALUES(?,?,?,?)', (camara, clave, contenido, 'pendiente'))
            self._historial(db, camara, clave, 'pendiente', 'Alta simulada')
            return True

    def revisar(self, camara, clave, estado, motivo):
        if estado not in {'revisado', 'descartado'} or not isinstance(motivo, str) or not motivo.strip():
            raise ValueError('Revisión inválida')
        with closing(sqlite3.connect(self.ruta)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            cursor = db.execute("UPDATE eventos SET estado=? WHERE camera_id=? AND source_event_id=? AND estado='pendiente'", (estado, camara, clave))
            if cursor.rowcount != 1:
                raise ValueError('Evento inexistente o revisión ya cerrada')
            self._historial(db, camara, clave, estado, motivo)

    def consultar(self, camara, clave):
        with closing(sqlite3.connect(self.ruta)) as db:
            fila = db.execute('SELECT datos,estado FROM eventos WHERE camera_id=? AND source_event_id=?', (camara, clave)).fetchone()
            if not fila:
                return None
            datos = json.loads(fila[0])
            datos['estado'] = fila[1]
            return datos

    def historial(self, camara, clave):
        with closing(sqlite3.connect(self.ruta)) as db:
            return db.execute('SELECT estado,fecha,motivo FROM historial WHERE camera_id=? AND source_event_id=? ORDER BY id', (camara, clave)).fetchall()
