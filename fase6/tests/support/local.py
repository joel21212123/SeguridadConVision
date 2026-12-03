from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import hashlib, sqlite3, os
from uuid import uuid4
from .demo import connect, init_demo
from scv6.errors import APIError

def now(): return datetime.now(timezone.utc).isoformat()
def row(r): return dict(r) if r is not None else None
def clean(r):
    d=row(r)
    if d and "object_name" in d: d.pop("object_name")
    return d

class LocalRepository:
    def __init__(self,directory:Path):
        self.directory=directory
        init_demo(directory)
        self.path=directory/"demo.sqlite3"
        self.blobs=directory/"evidence"
        self.blobs.mkdir(exist_ok=True)

    @contextmanager
    def db(self,write=False):
        db=connect(self.path)
        try:
            if write: db.execute("BEGIN IMMEDIATE")
            yield db
            if write: db.execute("COMMIT")
        except Exception:
            if write and db.in_transaction: db.execute("ROLLBACK")
            raise
        finally: db.close()
    def identity(self,token):
        digest=hashlib.sha256(token.encode()).hexdigest()
        with self.db() as db:
            user=db.execute("SELECT id FROM users WHERE token_hash=?",(digest,)).fetchone()
            if not user: raise APIError(401,"Token inválido")
            memberships=[dict(r) for r in db.execute("SELECT m.site_id,m.role,s.name FROM memberships m JOIN sites s ON s.id=m.site_id WHERE m.user_id=? ORDER BY m.site_id",(user["id"],))]
        return LocalSession(self,user["id"],memberships)

class LocalSession:
    def __init__(self,repo,user_id,memberships):
        self.repo,self.user_id,self.memberships=repo,user_id,memberships
    def _role(self,db,site,roles=None):
        q=db.execute("SELECT role FROM memberships WHERE user_id=? AND site_id=?",(self.user_id,site)).fetchone()
        if not q: raise APIError(404,"Recurso no encontrado")
        if roles and q["role"] not in roles: raise APIError(403,"Permiso insuficiente")
    def _event(self,db,event_id,roles=None):
        e=db.execute("SELECT * FROM events WHERE id=?",(event_id,)).fetchone()
        if not e: raise APIError(404,"Evento no encontrado")
        self._role(db,e["site_id"],roles)
        return e
    def _audit(self,db,site,action,entity):
        db.execute("INSERT INTO audit VALUES(?,?,?,?,?,?)",(str(uuid4()),site,self.user_id,action,entity,now()))
    def list_cameras(self,site):
        with self.repo.db() as db:
            self._role(db,site)
            return [dict(r) for r in db.execute("SELECT * FROM cameras WHERE site_id=? ORDER BY name,id LIMIT 200",(site,))]
    def create_camera(self,d):
        with self.repo.db(True) as db:
            self._role(db,d["site_id"],{"admin"})
            ident=str(uuid4())
            try: db.execute("INSERT INTO cameras VALUES(?,?,?,?,?,?)",(ident,d["site_id"],d["name"],d["device_code"],self.user_id,now()))
            except sqlite3.IntegrityError: raise APIError(409,"Código de cámara ya registrado")
            self._audit(db,d["site_id"],"camera_created",ident)
            return row(db.execute("SELECT * FROM cameras WHERE id=?",(ident,)).fetchone())
    def create_event(self,d):
        with self.repo.db(True) as db:
            cam=db.execute("SELECT * FROM cameras WHERE id=?",(d["camera_id"],)).fetchone()
            if not cam: raise APIError(404,"Cámara no encontrada")
            self._role(db,cam["site_id"],{"admin","operator"})
            old=db.execute("SELECT * FROM events WHERE camera_id=? AND source_event_id=?",(d["camera_id"],d["source_event_id"])).fetchone()
            if old:
                if any(old[k]!=d[k] for k in ["event_type","observed_at","score","model_name"]): raise APIError(409,"ID de origen reutilizado con datos diferentes")
                return dict(old),False
            ident=str(uuid4())
            db.execute("INSERT INTO events(id,site_id,camera_id,source_event_id,event_type,observed_at,score,model_name,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(ident,cam["site_id"],d["camera_id"],d["source_event_id"],d["event_type"],d["observed_at"],d["score"],d["model_name"],self.user_id,now()))
            self._audit(db,cam["site_id"],"event_created",ident)
            return row(db.execute("SELECT * FROM events WHERE id=?",(ident,)).fetchone()),True
    def get_event(self,event_id):
        with self.repo.db() as db: return dict(self._event(db,event_id))
    def list_events(self,site,status,limit,offset):
        with self.repo.db() as db:
            self._role(db,site)
            sql="SELECT * FROM events WHERE site_id=?"; args=[site]
            if status: sql+=" AND status=?";args.append(status)
            sql+=" ORDER BY observed_at DESC,id DESC LIMIT ? OFFSET ?";args.extend([limit,offset])
            return [dict(r) for r in db.execute(sql,args)]
    def review(self,event_id,d):
        with self.repo.db(True) as db:
            e=self._event(db,event_id,{"admin","operator"})
            if e["status"]!="pendiente" or e["version"]!=d["expected_version"]: raise APIError(409,"Versión o estado de revisión en conflicto")
            db.execute("UPDATE events SET status=?,review_note=?,reviewed_by=?,reviewed_at=?,version=version+1 WHERE id=?",(d["status"],d["note"],self.user_id,now(),event_id))
            self._audit(db,e["site_id"],"event_reviewed",event_id)
            return row(db.execute("SELECT * FROM events WHERE id=?",(event_id,)).fetchone())
    def list_evidences(self,event_id):
        with self.repo.db() as db:
            self._event(db,event_id)
            return [clean(r) for r in db.execute("SELECT * FROM evidence WHERE event_id=? ORDER BY created_at,id LIMIT 100",(event_id,))]
    def upload(self,event_id,content,mime,digest,suffix):
        with self.repo.db(True) as db:
            e=self._event(db,event_id,{"admin","operator"})
            old=db.execute("SELECT * FROM evidence WHERE event_id=? AND sha256=?",(event_id,digest)).fetchone()
            location=f"{event_id}/{digest}.{suffix}"
            f=self.repo.blobs/event_id/f"{digest}.{suffix}"
            f.parent.mkdir(exist_ok=True)
            if old:
                if old["mime_type"]!=mime or old["size_bytes"]!=len(content): raise APIError(409,"Evidencia en conflicto")
                if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==digest: return clean(old),False
            elif db.execute("SELECT count(*) FROM evidence WHERE event_id=?",(event_id,)).fetchone()[0]>=10: raise APIError(409,"Máximo 10 evidencias por evento")
            if f.exists() and hashlib.sha256(f.read_bytes()).hexdigest()!=digest: raise APIError(409,"Evidencia existente no coincide")
            if not f.exists():
                temp=f.with_name(f.name+"."+uuid4().hex+".tmp")
                try:
                    temp.write_bytes(content)
                    os.replace(temp,f)
                finally: temp.unlink(missing_ok=True)
            if old: return clean(old),False
            ident=str(uuid4())
            db.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?)",(ident,event_id,e["site_id"],digest,mime,len(content),location,self.user_id,now()))
            self._audit(db,e["site_id"],"evidence_reserved",ident)
            return clean(db.execute("SELECT * FROM evidence WHERE id=?",(ident,)).fetchone()),True
    def download(self,event_id,digest):
        with self.repo.db() as db:
            self._event(db,event_id)
            e=db.execute("SELECT * FROM evidence WHERE event_id=? AND sha256=?",(event_id,digest)).fetchone()
            if not e: raise APIError(404,"Evidencia no encontrada")
            f=self.repo.blobs/e["object_name"]
            if not f.is_file(): raise APIError(404,"Evidencia pendiente")
            b=f.read_bytes()
            if len(b)!=e["size_bytes"] or hashlib.sha256(b).hexdigest()!=digest: raise APIError(502,"Integridad de evidencia incorrecta")
            return b,e["mime_type"]
    def audit(self,site,limit,offset):
        with self.repo.db() as db:
            self._role(db,site,{"admin"})
            return [dict(r) for r in db.execute("SELECT * FROM audit WHERE site_id=? ORDER BY created_at DESC,id DESC LIMIT ? OFFSET ?",(site,limit,offset))]
