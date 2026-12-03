import io, json, tempfile, unittest, hashlib
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from fastapi.testclient import TestClient
from tests.support.local import LocalRepository
from scv6.main import create_app
from tests.support.demo import init_demo
from scv6.models import MAX_EVIDENCE

class APITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)
        self.d=init_demo(self.path)
        self.repo=LocalRepository(self.path)
        self.client=TestClient(create_app(self.repo,"test"))
        self.site=self.d["site_id"]
        self.other_site=self.d["other_site_id"]
        self.camera=self.new_camera().json()
        self.payload={"camera_id":self.camera["id"],"source_event_id":"clip_A_01","event_type":"caida_visible","observed_at":"2026-12-02T15:00:00-05:00","score":.8,"model_name":"experimental"}
    def tearDown(self):
        self.client.close();self.temp.cleanup()
    def headers(self,who):return {"Authorization":"Bearer "+self.d["users"][who]["token"]}
    def req(self,m,path,who="admin",**kwargs):
        headers={**self.headers(who),**kwargs.pop("headers",{})} if who else kwargs.pop("headers",{})
        return self.client.request(m,path,headers=headers,**kwargs)
    def new_camera(self,who="admin",site=None,device="cam01"):
        return self.req("POST","/api/v1/cameras",who,json={"site_id":site or self.site,"name":"Cámara demo","device_code":device})
    def event(self,who="operator",**updates):return self.req("POST","/api/v1/events",who,json={**self.payload,**updates})
    def image(self,format="PNG",size=(20,20)):
        f=io.BytesIO();Image.new("RGB",size,(25,35,60)).save(f,format);return f.getvalue()
    def upload(self,e,who="operator",b=None,mime="image/png"):
        return self.req("POST",f"/api/v1/events/{e}/evidences",who,content=self.image() if b is None else b,headers={"Content-Type":mime})
    def test_login_validation_redacts_secret(self):
        r=self.client.post("/api/v1/auth/login",json={"email":"incorrect","password":"top-secret-password"})
        self.assertEqual(r.status_code,422);self.assertNotIn("top-secret-password",r.text)
    def test_refresh_validation_redacts_secret(self):
        r=self.client.post("/api/v1/auth/refresh",json={"refresh_token":42,"extra":"secret-input"})
        self.assertEqual(r.status_code,422);self.assertNotIn("secret-input",r.text)
    def test_health_no_auth(self):
        self.assertEqual(self.client.get("/health").json(),{"status":"ok","mode":"test","revision_only":True})
    def test_missing_credentials(self):
        r=self.client.get("/api/v1/me");self.assertEqual(r.status_code,401);self.assertEqual(r.headers["www-authenticate"],"Bearer")
    def test_invalid_token(self):
        self.assertEqual(self.client.get("/api/v1/me",headers={"Authorization":"Bearer not_valid"}).status_code,401)
    def test_identity_roles(self):
        for role in ("admin","operator","viewer"):
            r=self.req("GET","/api/v1/me",role);self.assertEqual(r.json()["memberships"][0]["role"],role)
    def test_camera_admin_only(self):
        self.assertEqual(self.new_camera("viewer",device="a").status_code,403)
        self.assertEqual(self.new_camera("operator",device="b").status_code,403)
    def test_camera_site_isolation(self):
        self.assertEqual(self.new_camera("other",device="x").status_code,404)
        self.assertEqual(self.req("GET","/api/v1/cameras", "other",params={"site_id":self.site}).status_code,404)
    def test_duplicate_camera(self):self.assertEqual(self.new_camera().status_code,409)
    def test_camera_no_secrets(self):
        self.assertEqual(self.req("POST","/api/v1/cameras",json={"site_id":self.site,"name":"1","device_code":"rtsp://u:p@ip"}).status_code,422)
    def test_create_event_normalized(self):
        r=self.event();self.assertEqual(r.status_code,201);self.assertEqual(r.json()["observed_at"],"2026-12-02T20:00:00+00:00");self.assertEqual(r.json()["status"],"pendiente")
    def test_event_viewer_denied(self):self.assertEqual(self.event("viewer").status_code,403)
    def test_event_cross_site_denied(self):self.assertEqual(self.event("other").status_code,404)
    def test_idempotent(self):
        r1=self.event();r2=self.event();self.assertEqual(r2.status_code,200);self.assertEqual(r1.json(),r2.json())
    def test_conflicting_replay(self):
        self.event();self.assertEqual(self.event(score=.3).status_code,409)
    def test_no_fake_status_or_actor(self):
        self.assertEqual(self.event(status="revisado",created_by=str(uuid4())).status_code,422)
    def test_invalid_score(self):
        self.assertEqual(self.event(score=1.01).status_code,422)
    def test_naive_date(self):
        self.assertEqual(self.event(observed_at="2026-12-02T10:00:00").status_code,422)
    def test_invalid_kind(self):self.assertEqual(self.event(event_type="infarto_confirmado").status_code,422)
    def test_filter_and_limit(self):
        self.event();self.event(source_event_id="2")
        r=self.req("GET","/api/v1/events","viewer",params={"site_id":self.site,"status":"pendiente","limit":1});self.assertEqual(len(r.json()),1)
        self.assertEqual(self.req("GET","/api/v1/events",params={"site_id":self.site,"limit":101}).status_code,422)
    def test_read_cross_site(self):
        e=self.event().json()["id"];self.assertEqual(self.req("GET",f"/api/v1/events/{e}","other").status_code,404)
    def test_review_role_and_conflict(self):
        e=self.event().json()["id"];url=f"/api/v1/events/{e}/review";payload={"status":"revisado","note":"Revisión humana del indicio","expected_version":1}
        self.assertEqual(self.req("PATCH",url,"viewer",json=payload).status_code,403)
        self.assertEqual(self.req("PATCH",url,"other",json=payload).status_code,404)
        self.assertEqual(self.req("PATCH",url,"operator",json={**payload,"expected_version":2}).status_code,409)
        r=self.req("PATCH",url,"operator",json=payload);self.assertEqual(r.json()["version"],2);self.assertEqual(r.json()["reviewed_by"],self.d["users"]["operator"]["user_id"])
        self.assertEqual(self.req("PATCH",url,"operator",json=payload).status_code,409)
    def test_review_cannot_reopen(self):
        e=self.event().json()["id"];self.assertEqual(self.req("PATCH",f"/api/v1/events/{e}/review",json={"status":"pendiente","note":"x","expected_version":1}).status_code,422)
    def test_evidence_roundtrip(self):
        e=self.event().json()["id"];b=self.image();r=self.upload(e,b=b);self.assertEqual(r.status_code,201)
        digest=hashlib.sha256(b).hexdigest();self.assertEqual(r.json()["sha256"],digest);self.assertNotIn("object_name",r.json())
        r=self.req("GET",f"/api/v1/events/{e}/evidences/{digest}","viewer");self.assertEqual(r.content,b);self.assertEqual(r.headers["cache-control"],"no-store");self.assertIn("attachment",r.headers["content-disposition"])
        self.assertEqual(self.upload(e,b=b).status_code,200)
        self.assertEqual(len(self.req("GET",f"/api/v1/events/{e}/evidences").json()),1)
    def test_evidence_viewer_denied(self):
        e=self.event().json()["id"];self.assertEqual(self.upload(e,"viewer").status_code,403)
    def test_evidence_cross_site(self):
        e=self.event().json()["id"];r=self.upload(e);h=r.json()["sha256"]
        self.assertEqual(self.upload(e,"other").status_code,404)
        self.assertEqual(self.req("GET",f"/api/v1/events/{e}/evidences/{h}","other").status_code,404)
    def test_evidence_invalid_format(self):
        e=self.event().json()["id"]
        self.assertEqual(self.upload(e,b=b"not png").status_code,415)
        self.assertEqual(self.upload(e,mime="image/jpeg").status_code,415)
        self.assertEqual(self.upload(e,b=b"<script>",mime="text/html").status_code,415)
    def test_evidence_empty_and_size(self):
        e=self.event().json()["id"];self.assertEqual(self.upload(e,b=b"").status_code,400);self.assertEqual(self.upload(e,b=b"a"*(MAX_EVIDENCE+1)).status_code,413)
    def test_evidence_decompression_limit(self):
        e=self.event().json()["id"];self.assertEqual(self.upload(e,b=self.image(size=(2100,2100))).status_code,413)
    def test_evidence_limit(self):
        e=self.event().json()["id"]
        for i in range(10):
            self.assertEqual(self.upload(e,b=self.image(size=(10+i,10))).status_code,201)
        self.assertEqual(self.upload(e,b=self.image(size=(50,50))).status_code,409)
    def test_evidence_tamper_detected(self):
        e=self.event().json()["id"];r=self.upload(e);h=r.json()["sha256"]
        (self.path/"evidence"/e/f"{h}.png").write_bytes(b"changed")
        self.assertEqual(self.req("GET",f"/api/v1/events/{e}/evidences/{h}").status_code,502)
    def test_audit(self):
        r=self.event();e=r.json()["id"];self.upload(e)
        self.req("PATCH",f"/api/v1/events/{e}/review",json={"status":"descartado","note":"x","expected_version":1})
        r=self.req("GET","/api/v1/audit", params={"site_id":self.site});self.assertEqual({x["action"] for x in r.json()},{"camera_created","event_created","event_reviewed","evidence_reserved"})
        self.assertEqual(self.req("GET","/api/v1/audit","viewer",params={"site_id":self.site}).status_code,403)
        self.assertEqual(self.req("GET","/api/v1/audit","other",params={"site_id":self.site}).status_code,404)
    def test_concurrent_idempotency(self):
        with ThreadPoolExecutor(4) as pool:rs=list(pool.map(lambda _:self.event(),range(4)))
        self.assertEqual(sorted(r.status_code for r in rs),[200,200,200,201]);self.assertEqual(len({r.json()["id"] for r in rs}),1)
    def test_persistence_and_tokens_hash_only(self):
        repo2=LocalRepository(self.path)
        token=self.d["users"]["admin"]["token"]
        self.assertEqual(repo2.identity(token).user_id,self.d["users"]["admin"]["user_id"])
        self.assertNotIn(token.encode(),(self.path/"demo.sqlite3").read_bytes())

if __name__=="__main__":unittest.main()
