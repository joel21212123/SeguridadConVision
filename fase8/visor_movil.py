"""Visor móvil local, solo lectura, opt-in HTTPS con certificado efímero y token."""
from datetime import datetime,timedelta,timezone
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import hashlib,hmac,ipaddress,json,secrets,ssl,tempfile,threading,time
from pathlib import Path

REDES=tuple(ipaddress.ip_network(x) for x in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8"))
def ip_local(host):
    ip=ipaddress.IPv4Address(host)
    if not any(ip in red for red in REDES):raise ValueError("Solo IP IPv4 privada explícita, no pública")
    return ip


def certificado(host,carpeta):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    ip=ip_local(host);key=ec.generate_private_key(ec.SECP256R1())
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"Seguridad con Vision local")])
    now=datetime.now(timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5))
          .not_valid_after(now+timedelta(days=1)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip)]),critical=False)
          .sign(key,hashes.SHA256()))
    cp=Path(carpeta)/"cert.pem";kp=Path(carpeta)/"key.pem"
    cp.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    kp.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    kp.chmod(0o600)
    return cp,kp,cert.fingerprint(hashes.SHA256()).hex()


class _Server(ThreadingHTTPServer):
    daemon_threads=True
    block_on_close=False
    allow_reuse_address=True
    def __init__(self,addr,handler,ctx):
        super().__init__(addr,handler)
        self.ctx=ctx;self.slots=threading.BoundedSemaphore(8)
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(3)
        try:return self.ctx.wrap_socket(sock,server_side=True,do_handshake_on_connect=False),addr
        except Exception:sock.close();raise
    def process_request(self,request,client_address):
        if not self.slots.acquire(False):self.shutdown_request(request);return
        try:super().process_request(request,client_address)
        except Exception:self.slots.release();raise
    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:self.slots.release()


class VisorMovil:
    def __init__(self,host,port,datos):
        ip_local(host)
        if not 0<=port<=65535:raise ValueError("Puerto inválido")
        self.host=host;self.token=secrets.token_hex(16)
        self.lock=threading.Lock();self.imagen=None;self.vivo=None;self.analizado=None;self.estado={};self.recibido=0.
        self.limite=0.;self.detener=threading.Event()
        self.tmp=tempfile.TemporaryDirectory(prefix="visor_tls_",dir=datos)
        try:
            cert,key,self.huella=certificado(host,self.tmp.name)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(str(cert),str(key))
            self.server=_Server((host,port),self._handler(),ctx)
            self.port=self.server.server_address[1]
            self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
            self.thread.start()
        except Exception:self.tmp.cleanup();raise

    def publicar(self,jpeg,estado,recibido=None,*,vivo=None,analizado=None):
        # JPEG solo en memoria. Estado producido por la misma sesión.
        if not isinstance(jpeg,bytes) or not 4<=len(jpeg)<=2_000_000 or not jpeg.startswith(b"\xff\xd8"):
            return
        recibido=time.monotonic() if recibido is None else recibido
        if not 0<=time.monotonic()-recibido<=3:return
        def valido(img):
            return img if isinstance(img,bytes) and 4<=len(img)<=2_000_000 and img.startswith(b"\xff\xd8") else None
        vivo=valido(vivo);analizado=valido(analizado)
        data=dict(estado)
        data["vista_vivo"]=vivo is not None;data["vista_analizada"]=analizado is not None
        data["actualizado_utc"]=datetime.now(timezone.utc).isoformat()
        with self.lock:self.imagen=jpeg;self.vivo=vivo;self.analizado=analizado;self.estado=data;self.recibido=recibido

    def _handler(self):
        dueño=self
        class Handler(BaseHTTPRequestHandler):
            protocol_version="HTTP/1.0"
            def log_message(self,*a):pass
            def _send(self,status,body,content):
                self.send_response(status);self.send_header("Content-Type",content)
                self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store")
                self.send_header("X-Content-Type-Options","nosniff");self.end_headers()
                self.wfile.write(body)
            def do_GET(self):
                auth=self.headers.get("Authorization","")
                if not hmac.compare_digest(auth.encode("utf8"),("Bearer "+dueño.token).encode("ascii")):
                    self._send(401,b'{"error":"no autorizado"}',"application/json");return
                if self.path not in ("/v1/estado","/v1/imagen","/v1/vivo","/v1/analizado"):
                    self._send(404,b'{"error":"no encontrado"}',"application/json");return
                with dueño.lock:
                    age=time.monotonic()-dueño.recibido
                    data=dict(dueño.estado)
                    vivo_ok=dueño.vivo is not None and age+float(data.get("edad_vivo") or 0)<=3
                    anal_ok=dueño.analizado is not None and age+float(data.get("edad_analisis") or 0)<=3
                    data["vista_vivo"]=vivo_ok;data["vista_analizada"]=anal_ok
                    if vivo_ok:data["edad_vivo"]=round(age+float(data.get("edad_vivo") or 0),2)
                    else:
                        if dueño.vivo is not None or "edad_vivo" in data:data["video"]=False
                    if anal_ok:data["edad_analisis"]=round(age+float(data.get("edad_analisis") or 0),2)
                    else:data["edad_analisis"]=None
                    img={"/v1/vivo":dueño.vivo if vivo_ok else None,
                         "/v1/analizado":dueño.analizado if anal_ok else None}.get(self.path,dueño.imagen)
                if img is None or age>3:
                    self._send(503,b'{"error":"sin datos recientes"}',"application/json");return
                if self.path=="/v1/estado":
                    body=json.dumps(data,ensure_ascii=True,allow_nan=False).encode()
                    self._send(200,body,"application/json")
                else:self._send(200,img,"image/jpeg")
        return Handler

    def cerrar(self):
        if self.detener.is_set():return
        self.detener.set();self.server.shutdown();self.server.server_close()
        self.thread.join(timeout=2);self.tmp.cleanup()
