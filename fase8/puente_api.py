"""Puente de revisión para sesiones de cámara real. Previsualiza por defecto; sin alertas automáticas."""
import argparse
from datetime import datetime, timezone, timedelta
from getpass import getpass
import hashlib
import json
from pathlib import Path
import re
import sys
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "fase6"))
from fase8.sesion_camara import SCHEMA, MODELO, TIPO, MAX_FOTO, id_origen
from scv6.models import CameraCreate, EventCreate, ReviewCreate
from scv6.main import validate_image
import httpx

URL = "http://127.0.0.1:8086"
MAX_EVENTS = 100
MAX_TOTAL_PHOTOS = 20 * 1024 * 1024


def validate_batch(path, camera, photos=False, now=None):
    """Valida todo antes de cualquier escritura. No admite datos de demo ni salidas de Fase 7."""
    path = Path(path)
    camera = str(UUID(str(camera)))
    now = now or datetime.now(timezone.utc)
    expected = {"schema", "origen", "sesion_id", "track_id_temporal", "secuencia",
                "reloj", "estado_local", "evento", "evidencia"}
    rows = []
    seen = set()
    session = None
    last_seq = 0
    last_time = None
    total = 0
    if path.name != "eventos.jsonl" or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError("Seleccione eventos.jsonl de una sesión local válida")
    with path.open(encoding="utf-8") as source:
        for i, line in enumerate(source, 1):
            if i > MAX_EVENTS or len(line) > 12000:
                raise ValueError("Límite de lote superado")
            row = json.loads(line)
            if not isinstance(row, dict) or set(row) != expected:
                raise ValueError("Formato de sesión no admitido")
            if (row["schema"], row["origen"], row["reloj"], row["estado_local"]) != (
                    SCHEMA, "camara_en_vivo", "recepcion_equipo_utc", "pendiente"):
                raise ValueError("Se rechazan demostraciones y salidas experimentales")
            sid = str(UUID(row["sesion_id"]))
            if path.parent.name != sid:
                raise ValueError("La carpeta no coincide con el identificador de sesión")
            if session is None:
                session = sid
            if sid != session:
                raise ValueError("Lote con sesiones mezcladas")
            track, seq = row["track_id_temporal"], row["secuencia"]
            event_id = id_origen(sid, track, seq)
            if seq < last_seq:
                raise ValueError("Secuencia fuera de orden")
            last_seq = seq
            d = EventCreate.model_validate(row["evento"])
            if (str(d.camera_id), d.source_event_id, d.event_type.value, d.model_name, d.score) != (
                    camera, event_id, TIPO, MODELO, None):
                raise ValueError("Cámara, evento, modelo o score no admitido")
            if d.observed_at > now + timedelta(minutes=5) or (last_time is not None and d.observed_at < last_time):
                raise ValueError("Reloj de la sesión incoherente")
            last_time = d.observed_at
            if event_id in seen:
                raise ValueError("Evento repetido en el archivo")
            seen.add(event_id)
            e = row["evidencia"]
            data = None
            if e is not None:
                if (not isinstance(e, dict) or set(e) != {"archivo", "mime", "sha256", "bytes"}
                        or e["archivo"] != f"evento_{track}_{seq}.jpg" or e["mime"] != "image/jpeg"
                        or type(e["bytes"]) is not int or not 0 < e["bytes"] <= MAX_FOTO
                        or not isinstance(e["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", e["sha256"])):
                    raise ValueError("Metadatos de foto inválidos")
                if photos:
                    ep = path.parent / e["archivo"]
                    if ep.is_symlink() or not ep.is_file() or ep.resolve().parent != path.parent.resolve():
                        raise ValueError("Foto fuera de la carpeta de sesión")
                    if ep.stat().st_size != e["bytes"]:
                        raise ValueError("Tamaño de foto no coincide")
                    total += e["bytes"]
                    if total > MAX_TOTAL_PHOTOS:
                        raise ValueError("Límite de fotos por lote")
                    data = ep.read_bytes()
                    if hashlib.sha256(data).hexdigest() != e["sha256"]:
                        raise ValueError("Hash de foto no coincide")
                    # Usa la misma validación de binario que Fase 6.
                    validate_image(data, "image/jpeg")
            rows.append((d.model_dump(mode="json"), data))
    return rows


def checked(response, codes=(200,)):
    if response.status_code not in codes:
        raise RuntimeError(f"HTTP {response.status_code}")
    return response.json()


def camera_access(client, headers, site, camera, write=False):
    site, camera = str(UUID(str(site))), str(UUID(str(camera)))
    me = checked(client.get("/api/v1/me", headers=headers))
    memberships = me["memberships"]
    roles = {m["role"] for m in memberships if m["site_id"] == site}
    if not roles or (write and not roles.intersection({"admin", "operator"})):
        raise RuntimeError("Sede o rol no autorizado")
    cams = checked(client.get("/api/v1/cameras", headers=headers, params={"site_id": site}))
    if not any(c["id"] == camera and c["site_id"] == site for c in cams):
        raise RuntimeError("Cámara no registrada en esa sede")


def enviar(client, headers, rows):
    """Cliente inyectable para prueba aislada; todos los payloads ya fueron validados."""
    counters = {"creados": 0, "reutilizados": 0, "fotos": 0, "errores": 0}
    for payload, image in rows:
        try:
            res = client.post("/api/v1/events", headers=headers, json=payload)
            event = checked(res, (200, 201))
            if event["camera_id"] != payload["camera_id"] or event["source_event_id"] != payload["source_event_id"]:
                raise RuntimeError("Respuesta no coincide")
            ident = str(UUID(event["id"]))
            counters["creados" if res.status_code == 201 else "reutilizados"] += 1
            if image is not None:
                # No modificar evidencias de eventos ya cerrados; el evento existente se conserva.
                if event["status"] != "pendiente":
                    raise RuntimeError("Evento cerrado: no se agrega foto")
                r = client.post(f"/api/v1/events/{ident}/evidences",
                                headers={**headers, "Content-Type": "image/jpeg"}, content=image)
                checked(r, (200, 201))
                counters["fotos"] += 1
        except (httpx.HTTPError, RuntimeError, KeyError, ValueError, TypeError):
            counters["errores"] += 1
            # Detener el lote ante el primer error; un reintento conserva los IDs.
            break
    return counters


def confirm(text):
    print(text)
    return input("Escribe CONFIRMAR para autorizar: ").strip() == "CONFIRMAR"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="accion", required=True)
    sub.add_parser("camaras", help="Consulta de sedes y cámaras sin escrituras")
    reg = sub.add_parser("registrar", help="Alta de cámara (admin; confirmación)")
    reg.add_argument("--sede", type=UUID, required=True)
    reg.add_argument("--nombre", required=True)
    reg.add_argument("--codigo", required=True)
    imp = sub.add_parser("importar", help="Prevalidación local; envío solo con --enviar")
    imp.add_argument("archivo", type=Path)
    imp.add_argument("--camara", type=UUID, required=True)
    imp.add_argument("--sede", type=UUID)
    imp.add_argument("--enviar", action="store_true")
    imp.add_argument("--fotografias", action="store_true", help="Opt-in explícito de fotos autorizadas")
    ev = sub.add_parser("eventos")
    ev.add_argument("--sede", type=UUID, required=True)
    rev = sub.add_parser("revisar", help="Revisión humana con control de versión")
    rev.add_argument("--evento", type=UUID, required=True)
    rev.add_argument("--estado", choices=["revisado", "descartado"], required=True)
    args = p.parse_args()
    rows = None
    try:
        if args.accion == "importar":
            rows = validate_batch(args.archivo, args.camara, args.fotografias)
            print(f"PREVALIDACION: {len(rows)} eventos; {sum(x[1] is not None for x in rows)} fotos. Sin escriturar aún.")
            if not args.enviar or not rows:
                return 0
            if args.sede is None:
                p.error("--sede es obligatorio al enviar")
        with httpx.Client(base_url=URL, timeout=30, trust_env=False, follow_redirects=False) as c:
            health = checked(c.get("/health"))
            if health.get("mode") != "supabase" or health.get("revision_only") is not True:
                raise RuntimeError("La API no está en modo Supabase/revisión")
            email = input("Correo de la aplicación: ").strip()
            password = getpass("Contraseña (no visible): ")
            auth = checked(c.post("/api/v1/auth/login", json={"email": email, "password": password}))
            del password
            headers = {"Authorization": "Bearer " + auth["access_token"]}
            try:
                if args.accion == "camaras":
                    me = checked(c.get("/api/v1/me", headers=headers))
                    for m in me["memberships"]:
                        print("SEDE:", m["site_id"], "|", m["name"], "|", m["role"])
                        cams = checked(c.get("/api/v1/cameras", headers=headers, params={"site_id": m["site_id"]}))
                        for x in cams:
                            print("  CAMARA:", x["id"], "|", x["device_code"], "|", x["name"])
                elif args.accion == "registrar":
                    data = CameraCreate(site_id=args.sede, name=args.nombre, device_code=args.codigo).model_dump(mode="json")
                    me = checked(c.get("/api/v1/me", headers=headers))
                    if not any(m["site_id"] == str(args.sede) and m["role"] == "admin" for m in me["memberships"]):
                        raise RuntimeError("Se requiere admin de la sede")
                    cams = checked(c.get("/api/v1/cameras", headers=headers, params={"site_id": str(args.sede)}))
                    existing = [x for x in cams if x["device_code"] == data["device_code"]]
                    if existing:
                        if existing[0]["name"] != data["name"]:
                            raise RuntimeError("Código existente con otro nombre")
                        print("CAMARA EXISTENTE:", existing[0]["id"])
                    elif confirm("Alta de cámara autorizada en Supabase real. No abre la cámara."):
                        cam = checked(c.post("/api/v1/cameras", headers=headers, json=data), (201,))
                        print("CAMARA REGISTRADA:", cam["id"])
                    else:
                        print("Cancelado sin escrituras.")
                elif args.accion == "importar":
                    camera_access(c, headers, args.sede, args.camara, write=True)
                    if not confirm(f"Se registrarán {len(rows)} indicios en Supabase real, pendientes de revisión humana. No son delitos confirmados."):
                        print("Cancelado sin escrituras.")
                        return 0
                    summary = enviar(c, headers, rows)
                    print(json.dumps(summary))
                    if summary["errores"]:
                        print("Lote interrumpido. Reintentar conserva el ID; revisar el estado antes de repetir.")
                        return 1
                elif args.accion == "eventos":
                    es = checked(c.get("/api/v1/events", headers=headers, params={"site_id": str(args.sede), "limit": 50}))
                    for e in es:
                        print(e["id"], "|", e["event_type"], "|", e["status"], "| versión", e["version"], "|", e["observed_at"])
                else:
                    e = checked(c.get(f"/api/v1/events/{args.evento}", headers=headers))
                    print("Evento:", e["event_type"], "|", e["status"], "| versión", e["version"])
                    if e["status"] != "pendiente":
                        raise RuntimeError("Evento ya revisado")
                    note = input("Nota de revisión humana: ").strip()
                    d = ReviewCreate(status=args.estado, expected_version=e["version"], note=note).model_dump(mode="json")
                    if confirm("Se registrará una decisión de revisión en la base real."):
                        result = checked(c.patch(f"/api/v1/events/{args.evento}/review", json=d, headers=headers))
                        print("REVISION:", result["status"], "| versión", result["version"])
                    else:
                        print("Cancelado sin escrituras.")
            finally:
                try:
                    c.post("/api/v1/auth/logout", headers=headers)
                except httpx.HTTPError:
                    pass
        return 0
    except (ValueError, RuntimeError, httpx.HTTPError, KeyError, TypeError, OSError):
        print("ERROR de validación, acceso o conexión. No se muestran datos ni credenciales.", file=sys.stderr)
        return 1
    except Exception as exc:
        # Incluye APIError de imagen inválida; nunca se imprime contenido de entrada.
        print("ERROR:", type(exc).__name__, "| No se muestran datos privados.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
