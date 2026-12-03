"""Read-only live verification through the real API. Password hidden; no tokens are printed."""
from getpass import getpass
import sys
import httpx

def main():
    email=input("Correo de la aplicación: ").strip()
    password=getpass("Contraseña de la aplicación (no visible): ")
    with httpx.Client(base_url="http://127.0.0.1:8086",timeout=30,trust_env=False) as c:
        try:
            health=c.get("/health")
            if health.status_code!=200 or health.json().get("mode")!="supabase":
                print("ERROR: la API no está en modo Supabase.");return 1
            login=c.post("/api/v1/auth/login",json={"email":email,"password":password})
            del password
            if login.status_code!=200:
                print("Login no completado; código HTTP",login.status_code);return 1
            access_token=login.json()["access_token"]
            headers={"Authorization":"Bearer "+access_token}
            try:
                me=c.get("/api/v1/me",headers=headers);me.raise_for_status()
                memberships=me.json()["memberships"]
                admins=[m for m in memberships if m["role"]=="admin"]
                if not admins:
                    print("Login válido, pero no tiene sede con rol administrador.");return 1
                for m in admins:
                    site=m["site_id"]
                    cams=c.get("/api/v1/cameras",headers=headers,params={"site_id":site});cams.raise_for_status()
                    events=c.get("/api/v1/events",headers=headers,params={"site_id":site,"limit":100});events.raise_for_status()
                    audit=c.get("/api/v1/audit",headers=headers,params={"site_id":site,"limit":100});audit.raise_for_status()
                    print(f"Sede: {m['name']} | Rol: admin | Cámaras consultadas: {len(cams.json())} | Eventos consultados: {len(events.json())} | Auditoría consultada: {len(audit.json())}")
                print("CONEXIÓN REAL VERIFICADA. No se crearon registros.")
                return 0
            finally:
                c.post("/api/v1/auth/logout",headers=headers)
        except (httpx.HTTPError,KeyError,ValueError):
            print("ERROR: no se pudo completar la conexión. Comprueba que la API está iniciada y que tienes conexión a Internet.");return 1
if __name__=="__main__":sys.exit(main())
