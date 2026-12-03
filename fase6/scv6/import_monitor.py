"""Importador explícito de JSONL de etapa 03. Sin imágenes por defecto."""
import argparse, hashlib, json, os
from pathlib import Path
from uuid import UUID
from datetime import datetime
import httpx
from .models import EventCreate,MAX_EVIDENCE,MIME_SUFFIX

def transform(raw,camera):
    if raw.get("tipo")!="entrada_a_zona_restringida":raise ValueError("Tipo no soportado")
    if not isinstance(raw.get("id"),str) or not raw["id"]:raise ValueError("Falta id de origen")
    return EventCreate(camera_id=camera,source_event_id=raw["id"],event_type=raw["tipo"],observed_at=raw["fecha"],model_name="monitor-etapa03").model_dump(mode="json")

def evidence_path(directory,relative):
    if not isinstance(relative,str):raise ValueError("Ruta de evidencia inválida")
    directory=directory.resolve();p=(directory/relative).resolve()
    if directory not in p.parents or not p.is_file():raise ValueError("Evidencia fuera de carpeta autorizada o inexistente")
    if p.stat().st_size>MAX_EVIDENCE:raise ValueError("Evidencia excede 2 MiB")
    if p.suffix.lower() not in {".jpg",".jpeg",".png"}:raise ValueError("Tipo de archivo no soportado")
    return p,"image/png" if p.suffix.lower()==".png" else "image/jpeg"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archivo",type=Path)
    p.add_argument("--camera-id",required=True,type=UUID)
    p.add_argument("--url",default="http://127.0.0.1:8086")
    p.add_argument("--send",action="store_true",help="Sin este flag solo previsualiza conteos; no transmite.")
    p.add_argument("--evidence-dir",type=Path,help="Opt-in explícito; solo archivos de esta carpeta.")
    args=p.parse_args()
    if args.send and not os.environ.get("SCV6_TOKEN"):p.error("Falta SCV6_TOKEN")
    # HTTPS except local loopback. No token in CLI or URL.
    if args.send and not (args.url.startswith("https://") or args.url.rstrip("/")=="http://127.0.0.1:8086"):p.error("Solo HTTPS o la API demo local")
    errors=0;created=0;reused=0;valid=0;uploaded=0
    with httpx.Client(base_url=args.url.rstrip("/"),headers={"Authorization":"Bearer "+os.environ.get("SCV6_TOKEN","")},timeout=20,follow_redirects=False,trust_env=False) as client:
        with args.archivo.open(encoding="utf-8") as f:
            for i,line in enumerate(f,1):
                if not line.strip():continue
                try:
                    raw=json.loads(line);payload=transform(raw,args.camera_id);valid+=1
                    if not args.send:continue
                    r=client.post("/api/v1/events",json=payload)
                    if r.status_code not in (200,201):raise RuntimeError(f"HTTP evento {r.status_code}")
                    created+=r.status_code==201;reused+=r.status_code==200
                    if args.evidence_dir and raw.get("evidencia"):
                        path,mime=evidence_path(args.evidence_dir,raw["evidencia"])
                        e=client.post(f"/api/v1/events/{r.json()['id']}/evidences",content=path.read_bytes(),headers={"Content-Type":mime})
                        if e.status_code not in (200,201):raise RuntimeError(f"HTTP evidencia {e.status_code}")
                        uploaded+=1
                except (ValueError,KeyError,TypeError,RuntimeError,httpx.HTTPError,OSError) as exc:
                    errors+=1;print(f"Línea {i}: {type(exc).__name__}; no se imprimen datos personales.")
    print(json.dumps({"modo":"envio" if args.send else "previsualizacion","validos":valid,"creados":created,"reutilizados":reused,"evidencias":uploaded,"errores":errors},ensure_ascii=False))
    raise SystemExit(1 if errors else 0)

if __name__=="__main__":main()
