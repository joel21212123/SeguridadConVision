"""User-scoped Data API and Storage. No service-role key is used."""
from datetime import datetime
from urllib.parse import urlsplit
from uuid import UUID
import hashlib
import httpx
from .errors import APIError
from .models import MAX_EVIDENCE

class SupabaseRepository:
    def __init__(self,url,key,client=None):
        u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or not u.hostname.endswith(".supabase.co") or u.username or u.password or u.port not in (None,443) or u.path not in ("","/") or u.query or u.fragment:
            raise ValueError("Usar la URL HTTPS del proyecto Supabase")
        if not key.startswith("sb_publishable_"):
            raise ValueError("Usar una clave publishable de Supabase; nunca service_role")
        self.client=client or httpx.Client(base_url=url.rstrip("/"),timeout=15,follow_redirects=False,trust_env=False)
        self.key=key
    def _token(self,grant,payload):
        try:
            r=self.client.post("/auth/v1/token",params={"grant_type":grant},json=payload,headers={"apikey":self.key})
        except httpx.HTTPError:raise APIError(503,"Supabase Auth temporalmente no disponible")
        if r.status_code in (400,401,403):raise APIError(401,"Credenciales o sesión inválidas")
        if r.status_code==429:raise APIError(429,"Demasiados intentos; vuelve a intentar más tarde")
        if not r.is_success:raise APIError(502,"No se pudo autenticar")
        try:
            d=r.json()
            if (d.get("user") or {}).get("is_anonymous"):raise APIError(401,"Usuario autenticado requerido")
            return {"access_token":d["access_token"],"refresh_token":d["refresh_token"],
                    "expires_in":d["expires_in"],"token_type":d.get("token_type","bearer")}
        except (KeyError,ValueError,TypeError):raise APIError(502,"Respuesta de autenticación inválida")
    def login(self,email,password):return self._token("password",{"email":email,"password":password})
    def refresh(self,token):return self._token("refresh_token",{"refresh_token":token})
    def identity(self,token):
        s=SupabaseSession(self,token)
        user=s.call("GET","/auth/v1/user",auth=True)
        if user.get("is_anonymous") or not user.get("id"): raise APIError(401,"Usuario autenticado requerido")
        try: s.user_id=str(UUID(user["id"]))
        except (ValueError,TypeError): raise APIError(401,"Identidad inválida")
        rows=s.rows("memberships",{"user_id":"eq."+s.user_id,"select":"site_id,role,scv6_sites(name)","order":"site_id.asc","limit":"200"})
        s.memberships=[{"site_id":r["site_id"],"role":r["role"],"name":r.get("scv6_sites",{}).get("name","")} for r in rows]
        return s

class SupabaseSession:
    def __init__(self,repo,token):
        self.repo=repo
        self.headers={"apikey":repo.key,"Authorization":"Bearer "+token}
        self.user_id=None
        self.memberships=[]
    def call(self,method,path,*,params=None,data=None,headers=None,raw=False,auth=False,content=None):
        try:
            r=self.repo.client.request(method,path,params=params,json=data,content=content,headers={**self.headers,**(headers or {})})
        except httpx.HTTPError: raise APIError(503,"Servicio Supabase temporalmente no disponible")
        if r.is_success:
            if raw: return r
            if not r.content: return None
            try: return r.json()
            except ValueError: raise APIError(502,"Respuesta inválida del servicio")
        try: code=r.json().get("code")
        except (ValueError,AttributeError): code=None
        if auth and r.status_code in (400,401,403): raise APIError(401,"Token inválido o vencido")
        if r.status_code==401: raise APIError(401,"Token inválido o vencido")
        if r.status_code==403 or code=="42501": raise APIError(403,"Permiso insuficiente")
        if r.status_code==404: raise APIError(404,"Recurso no encontrado")
        if r.status_code==409 or code=="23505": raise APIError(409,"Conflicto de recurso")
        if code=="P0001": raise APIError(409,"Conflicto de estado o límite de evidencia")
        if r.status_code==429: raise APIError(429,"Límite de solicitudes del servicio")
        raise APIError(502,"No se pudo completar la operación en Supabase")
    def rows(self,table,params):
        rows=self.call("GET","/rest/v1/scv6_"+table,params=params)
        if not isinstance(rows,list): raise APIError(502,"Respuesta inválida del servicio")
        return rows
    def insert(self,table,d):
        rows=self.call("POST","/rest/v1/scv6_"+table,data=d,headers={"Prefer":"return=representation"})
        if not isinstance(rows,list) or len(rows)!=1: raise APIError(502,"Respuesta inválida del servicio")
        return rows[0]
    def role(self,site,allowed=None):
        m=next((m for m in self.memberships if m["site_id"]==site),None)
        if not m: raise APIError(404,"Recurso no encontrado")
        if allowed and m["role"] not in allowed: raise APIError(403,"Permiso insuficiente")
    def one(self,table,ident):
        rows=self.rows(table,{"id":"eq."+ident,"limit":"1"})
        if not rows: raise APIError(404,"Recurso no encontrado")
        return rows[0]
    def logout(self):
        self.call("POST","/auth/v1/logout",params={"scope":"local"},raw=True)
    def authorize_upload(self,event_id):
        self.role(self.get_event(event_id)["site_id"],{"admin","operator"})
    def list_cameras(self,site):
        self.role(site)
        return self.rows("cameras",{"site_id":"eq."+site,"order":"name.asc,id.asc","limit":"200"})
    def create_camera(self,d):
        self.role(d["site_id"],{"admin"})
        return self.insert("cameras",d)
    def create_event(self,d):
        cam=self.one("cameras",d["camera_id"])
        self.role(cam["site_id"],{"admin","operator"})
        def existing():
            rows=self.rows("events",{"camera_id":"eq."+d["camera_id"],"source_event_id":"eq."+d["source_event_id"],"limit":"1"})
            if not rows:return None
            e=rows[0]
            if datetime.fromisoformat(e["observed_at"])!=datetime.fromisoformat(d["observed_at"]) or any(e[k]!=d[k] for k in ["event_type","score","model_name"]): raise APIError(409,"ID de origen reutilizado con datos diferentes")
            return e
        e=existing()
        if e: return e,False
        try: return self.insert("events",{**d,"site_id":cam["site_id"]}),True
        except APIError as exc:
            if exc.status!=409:raise
            e=existing()
            if not e:raise
            return e,False
    def get_event(self,event_id): return self.one("events",event_id)
    def list_events(self,site,status,limit,offset):
        self.role(site)
        params={"site_id":"eq."+site,"order":"observed_at.desc,id.desc","limit":str(limit),"offset":str(offset)}
        if status: params["status"]="eq."+status
        return self.rows("events",params)
    def review(self,event_id,d):
        e=self.get_event(event_id)
        self.role(e["site_id"],{"admin","operator"})
        if e["status"]!="pendiente" or e["version"]!=d["expected_version"]:raise APIError(409,"Versión o estado de revisión en conflicto")
        rows=self.call("PATCH","/rest/v1/scv6_events",params={"id":"eq."+event_id,"version":"eq."+str(d["expected_version"]),"status":"eq.pendiente"},data={"status":d["status"],"review_note":d["note"]},headers={"Prefer":"return=representation"})
        if not rows:raise APIError(409,"Versión o estado de revisión en conflicto")
        return rows[0]
    def list_evidences(self,event_id):
        self.get_event(event_id)
        return [self.clean(r) for r in self.rows("evidence",{"event_id":"eq."+event_id,"order":"created_at.asc,id.asc","limit":"100"})]
    @staticmethod
    def clean(r):return {k:v for k,v in r.items() if k!="object_name"}
    def _evidence(self,event_id,digest):
        rows=self.rows("evidence",{"event_id":"eq."+event_id,"sha256":"eq."+digest,"limit":"1"})
        return rows[0] if rows else None
    def _read_blob(self,row):
        # Construct the object path from validated UUID+hex; not from untrusted filename.
        path="/storage/v1/object/authenticated/scv6-evidence/"+row["object_name"]
        try:
            with self.repo.client.stream("GET",path,headers=self.headers) as r:
                if r.status_code in (400,404):raise APIError(404,"Evidencia pendiente")
                if r.status_code in (401,403):raise APIError(r.status_code,"Permiso insuficiente")
                if not r.is_success:raise APIError(502,"No se pudo leer evidencia")
                b=bytearray()
                for chunk in r.iter_bytes():
                    b.extend(chunk)
                    if len(b)>MAX_EVIDENCE:raise APIError(502,"Tamaño de evidencia incorrecto")
        except httpx.HTTPError:raise APIError(503,"Servicio de evidencias no disponible")
        b=bytes(b)
        if len(b)!=row["size_bytes"] or hashlib.sha256(b).hexdigest()!=row["sha256"]:raise APIError(502,"Integridad de evidencia incorrecta")
        return b
    def upload(self,event_id,content,mime,digest,suffix):
        e=self.get_event(event_id)
        self.role(e["site_id"],{"admin","operator"})
        row=self._evidence(event_id,digest);created=False
        if not row:
            try:
                row=self.insert("evidence",{"event_id":event_id,"site_id":e["site_id"],"sha256":digest,"mime_type":mime,"size_bytes":len(content)})
                created=True
            except APIError as exc:
                if exc.status!=409:raise
                row=self._evidence(event_id,digest)
                if not row:raise
        if row["mime_type"]!=mime or row["size_bytes"]!=len(content) or row["object_name"]!=f"{event_id}/{digest}.{suffix}":raise APIError(409,"Evidencia en conflicto")
        try:
            self._read_blob(row)
            return self.clean(row),False
        except APIError as exc:
            if exc.status!=404:raise
        try:
            self.call("POST","/storage/v1/object/scv6-evidence/"+row["object_name"],content=content,headers={"Content-Type":mime,"x-upsert":"false"},raw=True)
        except APIError as exc:
            # Some Storage versions return 400 instead of 409 for duplicate objects.
            if exc.status not in (409,502):raise
            self._read_blob(row)
        self._read_blob(row)
        return self.clean(row),created
    def download(self,event_id,digest):
        self.get_event(event_id);row=self._evidence(event_id,digest)
        if not row:raise APIError(404,"Evidencia no encontrada")
        expected=f"{event_id}/{digest}."+("jpg" if row["mime_type"]=="image/jpeg" else "png")
        if row["object_name"]!=expected:raise APIError(502,"Ruta de evidencia incorrecta")
        return self._read_blob(row),row["mime_type"]
    def audit(self,site,limit,offset):
        self.role(site,{"admin"})
        return self.rows("audit",{"site_id":"eq."+site,"order":"created_at.desc,id.desc","limit":str(limit),"offset":str(offset)})
