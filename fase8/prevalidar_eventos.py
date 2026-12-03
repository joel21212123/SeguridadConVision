"""Offline bridge from phase-7 review-only output to phase-6 API payloads.

Does not open cameras, contact Supabase, send requests, or activate a model.
An explicit capture start and stable recording identifier are required.
"""
import argparse
import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from uuid import UUID

SINGLE = {"arma_visible", "sonido_compatible_disparo", "agresion_visible",
          "caida_visible", "cobertura_insuficiente"}
CORRELATED = {
    "posible_incidente_violento": {"arma_visible", "sonido_compatible_disparo", "agresion_visible"},
    "posible_caida_en_zona": {"caida_visible", "zona_configurada"},
}
ALLOWED = SINGLE | set(CORRELATED) | {"zona_configurada"}
CODE = re.compile(r"^[A-Za-z0-9_.:-]{1,100}$")
MODEL = re.compile(r"^[A-Za-z0-9_.-]{1,60}$")
MAX_LINES = 10000


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def parse_start(value):
    start = datetime.fromisoformat(value)
    if start.tzinfo is None or start.utcoffset() is None:
        raise ValueError("inicio debe tener zona horaria explícita")
    return start.astimezone(timezone.utc)


def convert(rows, camera_map, capture_start, recording_id):
    """Validate full batch before returning payloads; no side effects."""
    if not CODE.fullmatch(recording_id):
        raise ValueError("id de grabación inválido")
    if capture_start.tzinfo is None or capture_start.utcoffset() is None:
        raise ValueError("inicio debe tener zona horaria explícita")
    capture_start = capture_start.astimezone(timezone.utc)
    if not isinstance(camera_map, dict) or not camera_map:
        raise ValueError("mapa de cámaras vacío")
    mapped = {}
    for code, ident in camera_map.items():
        if not isinstance(code, str) or not CODE.fullmatch(code):
            raise ValueError("identificador de cámara inválido")
        mapped[code] = str(UUID(ident))
    if len(set(mapped.values())) != len(mapped):
        raise ValueError("dos cámaras no pueden compartir UUID")
    payloads, omitted, seen, clocks = [], [], {}, {}
    for line, row in enumerate(rows, 1):
        if line > MAX_LINES:
            raise ValueError("límite de registros superado")
        if not isinstance(row, dict):
            raise ValueError(f"registro {line}: objeto requerido")
        if (row.get("estado") != "experimental_revision_humana"
                or row.get("revision_humana") is not True
                or row.get("dispatch_automatico") is not False):
            raise ValueError(f"registro {line}: no es salida experimental de revisión")
        camera, kind, t = row.get("camera"), row.get("tipo"), row.get("t")
        if not isinstance(camera, str) or camera not in mapped or not isinstance(kind, str) or kind not in ALLOWED:
            raise ValueError(f"registro {line}: cámara sin vínculo o tipo no permitido")
        if not number(t) or not 0 <= t <= 7 * 24 * 3600:
            raise ValueError(f"registro {line}: tiempo inválido")
        if t < clocks.get(camera, -1):
            raise ValueError(f"registro {line}: tiempo no monótono")
        clocks[camera] = t
        signals = row.get("señales")
        if not isinstance(signals, list) or not 1 <= len(signals) <= 3:
            raise ValueError(f"registro {line}: señales inválidas")
        sig_kinds = set()
        for s in signals:
            if not isinstance(s, dict) or s.get("camera") != camera:
                raise ValueError(f"registro {line}: señal de otra cámara")
            sk, st, model, score = s.get("kind"), s.get("t"), s.get("model"), s.get("score")
            if not isinstance(sk, str) or sk not in SINGLE | {"zona_configurada"} or sk in sig_kinds:
                raise ValueError(f"registro {line}: clase de señal inválida")
            if not number(st) or not 0 <= st <= t or t-st > 5.000001:
                raise ValueError(f"registro {line}: señal fuera de ventana")
            if not isinstance(model,str) or not MODEL.fullmatch(model):
                raise ValueError(f"registro {line}: identificador de modelo inválido")
            if score is not None and (not number(score) or not 0 <= score <= 1):
                raise ValueError(f"registro {line}: score inválido")
            sig_kinds.add(sk)
        if kind in CORRELATED:
            if len(sig_kinds) < 2 or not sig_kinds <= CORRELATED[kind]:
                raise ValueError(f"registro {line}: correlación no compatible")
            score, model_name = None, "fase7_exp:correlacion_v1"
        else:
            if len(signals) != 1 or sig_kinds != {kind} or signals[0]["t"] != t:
                raise ValueError(f"registro {line}: señal individual incompatible")
            score, model_name = signals[0]["score"], "fase7_exp:" + signals[0]["model"]
        # Zone presence is context; it is NOT automatically a restricted-zone violation.
        if kind == "zona_configurada":
            omitted.append({"line": line, "kind": kind, "reason": "contexto de zona, sin equivalencia directa"})
            continue
        observed = capture_start + timedelta(seconds=t)
        if not 2000 <= observed.year <= 2100:
            raise ValueError(f"registro {line}: hora fuera de contrato")
        identity = json.dumps([recording_id, mapped[camera], kind, observed.isoformat()],
                              separators=(",", ":"), ensure_ascii=True)
        source_id = "fase7_exp:" + hashlib.sha256(identity.encode()).hexdigest()
        payload = {"camera_id": mapped[camera], "source_event_id": source_id,
                   "event_type": kind, "observed_at": observed.isoformat(),
                   "score": score, "model_name": model_name}
        if source_id in seen:
            if seen[source_id] != payload:
                raise ValueError(f"registro {line}: mismo origen con datos distintos")
            omitted.append({"line": line, "kind": kind, "reason": "duplicado exacto"})
            continue
        seen[source_id] = payload
        payloads.append(payload)
    return payloads, omitted


def load_rows(path):
    with path.open(encoding="utf-8") as f:
        for line_no, text in enumerate(f, 1):
            if line_no > MAX_LINES or len(text) > 1_000_000:
                raise ValueError("límite de entrada superado")
            if text.strip():
                yield json.loads(text)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("entrada", type=Path)
    p.add_argument("--mapa", type=Path, required=True, help="JSON: código técnico -> UUID de cámara")
    p.add_argument("--inicio", required=True, help="instante real de inicio ISO-8601 con zona horaria")
    p.add_argument("--id-grabacion", required=True, help="identificador técnico estable de la captura")
    p.add_argument("--salida", type=Path, required=True, help="nuevo JSONL local; no se sobrescribe")
    args = p.parse_args()
    try:
        payloads, omitted = convert(load_rows(args.entrada),
                                    json.loads(args.mapa.read_text(encoding="utf-8")),
                                    parse_start(args.inicio), args.id_grabacion)
        with args.salida.open("x", encoding="utf-8") as out:
            for payload in payloads:
                out.write(json.dumps(payload, ensure_ascii=False) + "\n")
        print(f"PREVALIDACION LOCAL: {len(payloads)} payloads; {len(omitted)} omisiones. NO ENVIADOS.")
    except (ValueError, TypeError, KeyError, OverflowError, OSError) as exc:
        p.exit(1, "ERROR: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
