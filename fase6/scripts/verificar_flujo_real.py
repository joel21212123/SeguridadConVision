"""Verify Auth / Data API / Storage end-to-end via the local FastAPI service.

One explicitly tagged technical record will remain in the real database.
No camera stream, personal photograph or automatic alert is used.
Safe to resume: reuse the fixed camera and source event id, do not duplicate.
"""
import hashlib
import io
import sys
from datetime import datetime, timezone
from getpass import getpass

import httpx
from PIL import Image, ImageDraw

CAMERA_CODE = "PRUEBA_TECNICA_SCV6"
CAMERA_NAME = "PRUEBA TECNICA - NO ES CAMARA OPERATIVA"
SOURCE_ID = "scv6.verificacion.backend.v1"
MODEL = "PRUEBA_TECNICA_SIN_IA"
NOTE = "Verificacion tecnica del backend y Storage; sin camara ni deteccion real."


def request(client, method, path, expected, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.status_code not in expected:
        # Do not print request contents, headers or tokens.
        raise RuntimeError(f"{method} {path}: HTTP {response.status_code}; esperado {expected}")
    return response


def rows(client, path, headers, site):
    for offset in range(0, 10001, 100):
        page = request(client, "GET", path, (200,), headers=headers,
                       params={"site_id": site, "limit": 100, "offset": offset}).json()
        if not isinstance(page, list):
            raise RuntimeError("Respuesta de listado invalida")
        yield from page
        if len(page) < 100:
            return
    raise RuntimeError("Listado supera el limite de verificacion; revisar manualmente.")


def test_png():
    # Deterministic image with no personal data, labels identify it as a test.
    image = Image.new("RGB", (400, 160), (237, 241, 244))
    draw = ImageDraw.Draw(image)
    draw.rectangle((12, 12, 388, 148), outline=(30, 56, 78), width=3)
    draw.text((28, 45), "PRUEBA TECNICA DE STORAGE", fill=(30, 56, 78))
    draw.text((28, 77), "SIN DETECCION REAL - NO ALERTA", fill=(30, 56, 78))
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def run_flow(client, headers, site, say=print):
    # Camera belongs to the explicitly selected site; no streaming URL.
    cameras = request(client, "GET", "/api/v1/cameras", (200,), headers=headers,
                      params={"site_id": site}).json()
    cam = next((x for x in cameras if x["device_code"] == CAMERA_CODE), None)
    if cam is None:
        cam = request(client, "POST", "/api/v1/cameras", (201,), headers=headers,
                      json={"site_id": site, "name": CAMERA_NAME, "device_code": CAMERA_CODE}).json()
    if cam["name"] != CAMERA_NAME or cam["site_id"] != site:
        raise RuntimeError("Existe un codigo de prueba incompatible; no se modifica.")
    camera_id = cam["id"]
    say("1/7 CAMARA TECNICA: OK")
    event = next((e for e in rows(client, "/api/v1/events", headers, site)
                  if e["camera_id"] == camera_id and e["source_event_id"] == SOURCE_ID), None)
    when = event["observed_at"] if event else datetime.now(timezone.utc).isoformat()
    payload = {"camera_id": camera_id, "source_event_id": SOURCE_ID,
               "event_type": "cobertura_insuficiente", "observed_at": when,
               "score": None, "model_name": MODEL}
    if event and (event["model_name"] != MODEL or event["event_type"] != payload["event_type"]):
        raise RuntimeError("Existe un evento incompatible; no se modifica.")
    event = request(client, "POST", "/api/v1/events", (200, 201),
                    headers=headers, json=payload).json()
    eid = event["id"]
    path = f"/api/v1/events/{eid}"
    # Report only non-secret identifiers to allow verification/diagnosis.
    say(f"2/7 EVENTO TECNICO: OK | ID: {eid}")
    idem = request(client, "POST", "/api/v1/events", (200,), headers=headers,
                   json=payload).json()
    if idem["id"] != eid:
        raise RuntimeError("El reintento cambio el identificador.")
    say("3/7 REINTENTO SIN DUPLICADO: OK")
    data = test_png()
    digest = hashlib.sha256(data).hexdigest()
    upload_headers = {**headers, "Content-Type": "image/png"}
    evidence = request(client, "POST", f"{path}/evidences", (200, 201),
                       headers=upload_headers, content=data).json()
    repeat = request(client, "POST", f"{path}/evidences", (200,),
                     headers=upload_headers, content=data).json()
    if evidence["sha256"] != digest or repeat["id"] != evidence["id"]:
        raise RuntimeError("Evidencia o idempotencia incorrecta.")
    saved = request(client, "GET", f"{path}/evidences/{digest}", (200,), headers=headers)
    if hashlib.sha256(saved.content).hexdigest() != digest or saved.content != data:
        raise RuntimeError("La evidencia recuperada no coincide.")
    say(f"4/7 STORAGE PRIVADO: OK | SHA256: {digest}")
    request(client, "GET", path, (401,))
    request(client, "GET", f"{path}/evidences/{digest}", (401,))
    say("5/7 BLOQUEO SIN AUTENTICACION: OK")
    current = request(client, "GET", path, (200,), headers=headers).json()
    if current["status"] == "pendiente":
        reviewed = request(client, "PATCH", f"{path}/review", (200,), headers=headers,
                           json={"status": "descartado", "note": NOTE,
                                 "expected_version": current["version"]}).json()
    else:
        reviewed = current
    if reviewed["status"] != "descartado" or reviewed["version"] != 2 or reviewed.get("review_note") != NOTE:
        raise RuntimeError("La revision de prueba no coincide; no se sobrescribe.")
    request(client, "PATCH", f"{path}/review", (409,), headers=headers,
            json={"status": "descartado", "note": NOTE, "expected_version": 1})
    say("6/7 REVISION HUMANA Y VERSION: OK | descartado")
    expected = {("camera_created", camera_id), ("event_created", eid),
                ("evidence_reserved", evidence["id"]), ("event_reviewed", eid)}
    found = {(row["action"], row["entity_id"])
             for row in rows(client, "/api/v1/audit", headers, site)}
    if not expected.issubset(found):
        raise RuntimeError("No se encontraron las cuatro acciones de auditoria esperadas.")
    say("7/7 AUDITORIA: OK | camara, evento, evidencia y revision")
    return {"camera_id": camera_id, "event_id": eid, "sha256": digest}


def main():
    print("VERIFICACION REAL DE FASE 6 (no activa modelos ni alarmas).")
    print("Crea o reutiliza una camara tecnica, un evento marcado como prueba,")
    print("una imagen sintetica y su revision descartada en Supabase real.")
    print("Los registros de auditoria permanecen; no hay borrado automatico.")
    if input("Para autorizar estas escrituras, escribe CONFIRMAR: ").strip() != "CONFIRMAR":
        print("Cancelado sin escrituras.")
        return 0
    email = input("Correo de la aplicacion: ").strip()
    password = getpass("Contrasena de la aplicacion (no visible): ")
    headers = None
    try:
        with httpx.Client(base_url="http://127.0.0.1:8086", timeout=45, trust_env=False) as c:
            health = request(c, "GET", "/health", (200,)).json()
            if health.get("mode") != "supabase":
                raise RuntimeError("La API no esta en modo Supabase real.")
            login = request(c, "POST", "/api/v1/auth/login", (200,),
                            json={"email": email, "password": password}).json()
            del password
            headers = {"Authorization": "Bearer " + login["access_token"]}
            del login
            try:
                me = request(c, "GET", "/api/v1/me", (200,), headers=headers).json()
                admins = [m for m in me["memberships"] if m["role"] == "admin"]
                if len(admins) != 1:
                    raise RuntimeError("Se requiere una sola sede administrada para esta prueba; no se escribe.")
                run_flow(c, headers, admins[0]["site_id"])
            finally:
                try:
                    request(c, "POST", "/api/v1/auth/logout", (204,), headers=headers)
                except (httpx.HTTPError, RuntimeError):
                    print("Aviso: no se confirmo cierre de sesion; no se guardaron tokens.")
            print("FLUJO REAL VERIFICADO: 7/7. Registros tecnicos, no alertas operativas.")
            return 0
    except (RuntimeError, httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        if isinstance(exc, RuntimeError):
            print("ERROR:", str(exc))
        else:
            print("ERROR: no se pudo completar la prueba; comprueba la API y la conexion.")
        print("Si hubo escrituras parciales, vuelve a ejecutar este mismo script para reanudar.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
