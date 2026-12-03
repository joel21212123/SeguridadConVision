"""Registro local de cruces de zona de una sesión en vivo, sin red ni secretos."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4
import hashlib
import json
import math
import os

SCHEMA = "scv8-zona-v1"
MODELO = "YOLO26n+ByteTrack-zona-v1"
TIPO = "entrada_a_zona_restringida"
MAX_FOTO = 2 * 1024 * 1024


def instante_recepcion(recibido, ahora_mono, ahora_utc):
    """Tiempo aproximado de recepción en el equipo; no timestamp del sensor."""
    if not all(math.isfinite(t) for t in (recibido, ahora_mono)):
        raise ValueError("Reloj inválido")
    atraso = ahora_mono - recibido
    if not 0 <= atraso <= 3 or ahora_utc.tzinfo is None:
        raise ValueError("Fotograma obsoleto o sin tiempo explícito")
    return ahora_utc.astimezone(timezone.utc) - timedelta(seconds=atraso)


def id_origen(sesion, track, secuencia):
    if type(track) is not int or type(secuencia) is not int or min(track, secuencia) < 1:
        raise ValueError("ID o secuencia inválidos")
    return f"scv8:{UUID(str(sesion)).hex}:{track}:{secuencia}"


class Sesion:
    def __init__(self, carpeta, camara):
        self.camara = str(UUID(str(camara)))
        self.sesion = str(uuid4())
        self.carpeta = Path(carpeta) / self.sesion
        self.carpeta.mkdir(parents=True, exist_ok=False)
        self.archivo = self.carpeta / "eventos.jsonl"
        self.archivo.touch(exist_ok=False)
        self.total = 0

    def registrar(self, track, secuencia, fecha, foto=None):
        if fecha.tzinfo is None or fecha.utcoffset() is None:
            raise ValueError("Fecha sin zona horaria")
        ident = id_origen(self.sesion, track, secuencia)
        row = {
            "schema": SCHEMA, "origen": "camara_en_vivo", "sesion_id": self.sesion,
            "track_id_temporal": track, "secuencia": secuencia,
            "reloj": "recepcion_equipo_utc", "estado_local": "pendiente",
            "evento": {"camera_id": self.camara, "source_event_id": ident,
                       "event_type": TIPO, "observed_at": fecha.astimezone(timezone.utc).isoformat(),
                       "score": None, "model_name": MODELO},
            "evidencia": None,
        }
        if foto is not None:
            if not isinstance(foto, bytes) or not 0 < len(foto) <= MAX_FOTO:
                raise ValueError("Fotografía excede límite")
            name = f"evento_{track}_{secuencia}.jpg"
            path = self.carpeta / name
            with path.open("xb") as f:
                f.write(foto)
            row["evidencia"] = {"archivo": name, "mime": "image/jpeg",
                                "sha256": hashlib.sha256(foto).hexdigest(), "bytes": len(foto)}
        with self.archivo.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.total += 1
        return row
