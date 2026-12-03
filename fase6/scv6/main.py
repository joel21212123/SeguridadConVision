"""FastAPI backend for review-only security events; Supabase in production."""
from typing import Annotated
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID
from io import BytesIO
import hashlib, os, warnings, json
from fastapi import FastAPI, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.concurrency import run_in_threadpool
from PIL import Image, UnidentifiedImageError
from .models import CameraCreate,EventCreate,ReviewCreate,ReviewStatus,MAX_EVIDENCE,MIME_SUFFIX,LoginCreate,RefreshCreate
from .errors import APIError

security=HTTPBearer(auto_error=False)
MAX_PIXELS=4_000_000

def validate_image(data,mime):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error",Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as im:
                if im.format != ("JPEG" if mime=="image/jpeg" else "PNG"): raise APIError(415,"Formato de imagen no coincide")
                if im.width*im.height>MAX_PIXELS or getattr(im,"n_frames",1)!=1:raise APIError(413,"Imagen demasiado grande o animada")
                im.verify()
            with Image.open(BytesIO(data)) as im: im.load()
    except APIError:raise
    except (UnidentifiedImageError,OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning,SyntaxError):
        raise APIError(415,"Imagen inválida o dañada")
    return hashlib.sha256(data).hexdigest()

def create_app(repo=None,mode=None):
    # The deployed application is always Supabase. Tests may inject a repository.
    if repo is None:
        from .supabase_repo import SupabaseRepository
        config=json.loads((Path(__file__).resolve().parents[1]/"config_public.json").read_text())
        repo=SupabaseRepository(os.environ.get("SCV6_SUPABASE_URL",config["supabase_url"]),
                                os.environ.get("SCV6_SUPABASE_PUBLISHABLE_KEY",config["supabase_publishable_key"]))
        mode="supabase"
    else:
        mode=mode or "test"
    @asynccontextmanager
    async def lifespan(app):
        yield
        if hasattr(repo,"client"):
            repo.client.close()
    app=FastAPI(lifespan=lifespan,title="Seguridad con Visión — Fase 6",version="1.0.0",description="Registro y revisión humana de señales experimentales. No despacha emergencias.")
    @app.exception_handler(APIError)
    async def failure(request,exc):
        headers={"Cache-Control":"no-store"}
        if exc.status==401:headers["WWW-Authenticate"]="Bearer"
        return JSONResponse(status_code=exc.status,content={"detail":exc.detail},headers=headers)
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request,exc):
        return JSONResponse(status_code=422,content={"detail":[{"loc":list(e["loc"]),"msg":e["msg"],"type":e["type"]} for e in exc.errors()]},headers={"Cache-Control":"no-store"})
    @app.middleware("http")
    async def privacy(request,call_next):
        response=await call_next(request)
        response.headers["Cache-Control"]="no-store"
        response.headers["X-Content-Type-Options"]="nosniff"
        return response
    def session(creds:Annotated[HTTPAuthorizationCredentials|None,Depends(security)]):
        if not creds or creds.scheme.lower()!="bearer" or len(creds.credentials)>8192:raise APIError(401,"Autenticación requerida")
        return repo.identity(creds.credentials)
    @app.get("/health")
    def health():return {"status":"ok","mode":mode or "test","revision_only":True}
    @app.post("/api/v1/auth/login")
    def login(d:LoginCreate):
        if not hasattr(repo,"login"):raise APIError(503,"Auth disponible solo con Supabase")
        return repo.login(d.email,d.password.get_secret_value())
    @app.post("/api/v1/auth/refresh")
    def refresh(d:RefreshCreate):
        if not hasattr(repo,"refresh"):raise APIError(503,"Auth disponible solo con Supabase")
        return repo.refresh(d.refresh_token.get_secret_value())
    @app.post("/api/v1/auth/logout",status_code=204)
    def logout(s=Depends(session)):
        if not hasattr(s,"logout"):raise APIError(503,"Auth disponible solo con Supabase")
        s.logout()
        return Response(status_code=204)
    @app.get("/api/v1/me")
    def me(s=Depends(session)):return {"user_id":s.user_id,"memberships":s.memberships}
    @app.get("/api/v1/cameras")
    def cameras(site_id:UUID,s=Depends(session)):return s.list_cameras(str(site_id))
    @app.post("/api/v1/cameras",status_code=201)
    def camera(d:CameraCreate,s=Depends(session)):return s.create_camera(d.model_dump(mode="json"))
    @app.post("/api/v1/events",status_code=201)
    def event(d:EventCreate,response:Response,s=Depends(session)):
        data=d.model_dump(mode="json")
        data["observed_at"]=d.observed_at.isoformat()
        e,created=s.create_event(data)
        response.status_code=201 if created else 200
        return e
    @app.get("/api/v1/events")
    def events(site_id:UUID,status:ReviewStatus|None=None,limit:Annotated[int,Query(ge=1,le=100)]=50,offset:Annotated[int,Query(ge=0,le=10000)]=0,s=Depends(session)):
        return s.list_events(str(site_id),status.value if status else None,limit,offset)
    @app.get("/api/v1/events/{event_id}")
    def get(event_id:UUID,s=Depends(session)):return s.get_event(str(event_id))
    @app.patch("/api/v1/events/{event_id}/review")
    def review(event_id:UUID,d:ReviewCreate,s=Depends(session)):return s.review(str(event_id),d.model_dump(mode="json"))
    @app.get("/api/v1/events/{event_id}/evidences")
    def evidences(event_id:UUID,s=Depends(session)):return s.list_evidences(str(event_id))
    @app.post("/api/v1/events/{event_id}/evidences",status_code=201,openapi_extra={"requestBody":{"required":True,"content":{"image/jpeg":{"schema":{"type":"string","format":"binary"}},"image/png":{"schema":{"type":"string","format":"binary"}}}}})
    async def upload(event_id:UUID,request:Request,response:Response,s=Depends(session)):
        if hasattr(s,"authorize_upload"):
            await run_in_threadpool(s.authorize_upload,str(event_id))
        mime=request.headers.get("content-type","").lower().split(";")[0]
        if mime not in MIME_SUFFIX:raise APIError(415,"Solo JPEG o PNG")
        n=request.headers.get("content-length")
        if n:
            try:
                if int(n)<0 or int(n)>MAX_EVIDENCE:raise APIError(413,"Máximo 2 MiB")
            except ValueError:raise APIError(400,"Content-Length inválido")
        data=bytearray()
        async for chunk in request.stream():
            if len(chunk)+len(data)>MAX_EVIDENCE:raise APIError(413,"Máximo 2 MiB")
            data.extend(chunk)
        if not data:raise APIError(400,"Imagen vacía")
        b=bytes(data)
        digest=await run_in_threadpool(validate_image,b,mime)
        item,created=await run_in_threadpool(s.upload,str(event_id),b,mime,digest,MIME_SUFFIX[mime])
        response.status_code=201 if created else 200
        return item
    @app.get("/api/v1/events/{event_id}/evidences/{sha256}")
    def download(event_id:UUID,sha256:str,s=Depends(session)):
        if len(sha256)!=64 or any(c not in "0123456789abcdef" for c in sha256):raise APIError(404,"Evidencia no encontrada")
        b,mime=s.download(str(event_id),sha256)
        return Response(content=b,media_type=mime,headers={"Content-Disposition":f'attachment; filename="{sha256}.{MIME_SUFFIX[mime]}"',"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})
    @app.get("/api/v1/audit")
    def audit(site_id:UUID,limit:Annotated[int,Query(ge=1,le=100)]=50,offset:Annotated[int,Query(ge=0,le=10000)]=0,s=Depends(session)):
        return s.audit(str(site_id),limit,offset)
    return app

if __name__=="__main__":
    import uvicorn
    uvicorn.run(create_app(),host="127.0.0.1",port=8086,access_log=False)
