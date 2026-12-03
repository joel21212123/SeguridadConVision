import hashlib, json, unittest
from uuid import uuid4
from datetime import datetime
import httpx
from scv6.supabase_repo import SupabaseRepository
from scv6.errors import APIError

class SupabaseAdapterTests(unittest.TestCase):
    def setUp(self):
        self.user=str(uuid4());self.site=str(uuid4());self.camera=str(uuid4());self.event=str(uuid4());self.requests=[]
        self.record={"id":self.event,"site_id":self.site,"camera_id":self.camera,"source_event_id":"s1","event_type":"caida_visible","observed_at":"2026-12-02T20:00:00+00:00","score":.8,"model_name":"m","status":"pendiente","version":1}
        self.payload={k:v for k,v in self.record.items() if k in {"camera_id","source_event_id","event_type","observed_at","score","model_name"}}
        self.role="operator";self.existing=None;self.evidence=None;self.blob=None;self.auth_status=200;self.anonymous=False;self.network=False
        self.client=httpx.Client(base_url="https://test.supabase.co",transport=httpx.MockTransport(self.handler))
        self.repo=SupabaseRepository("https://test.supabase.co","sb_publishable_demo",self.client)
    def tearDown(self):self.client.close()
    def handler(self,r):
        self.requests.append(r)
        assert r.headers["apikey"]=="sb_publishable_demo"
        if r.url.path=="/auth/v1/token":
            self.assertNotIn("authorization",r.headers)
            if self.auth_status!=200:return httpx.Response(self.auth_status,json={"message":"invalid"})
            grant=r.url.params["grant_type"]
            body=json.loads(r.content)
            if grant=="password":
                self.assertEqual(body,{"email":"test@example.invalid","password":"test-pwd"})
            else:
                self.assertEqual(grant,"refresh_token");self.assertEqual(body,{"refresh_token":"r1"})
            return httpx.Response(200,json={"access_token":"a1","refresh_token":"r2","expires_in":3600,"token_type":"bearer","user":{"is_anonymous":False}})
        assert r.headers["Authorization"]=="Bearer user-token"
        if r.url.path=="/auth/v1/logout":
            self.assertEqual(r.url.params["scope"],"local")
            return httpx.Response(204)
        if self.network: raise httpx.ConnectError("offline")
        path=r.url.path
        if path=="/auth/v1/user":
            return httpx.Response(self.auth_status,json={"id":self.user,"is_anonymous":self.anonymous})
        if path=="/rest/v1/scv6_memberships":return httpx.Response(200,json=[{"site_id":self.site,"role":self.role,"scv6_sites":{"name":"Sede"}}])
        if path=="/rest/v1/scv6_cameras":
            if r.method=="POST":return httpx.Response(201,json=[{"id":self.camera,**json.loads(r.content)}])
            return httpx.Response(200,json=[{"id":self.camera,"site_id":self.site}])
        if path=="/rest/v1/scv6_events":
            if r.method=="POST":return httpx.Response(201,json=[self.record])
            if r.method=="PATCH":
                self.assertEqual(r.url.params["version"],"eq.1")
                self.assertEqual(json.loads(r.content),{"status":"revisado","review_note":"x"})
                return httpx.Response(200,json=[{**self.record,"status":"revisado","version":2}])
            if "source_event_id" in r.url.params:return httpx.Response(200,json=[self.existing] if self.existing else [])
            return httpx.Response(200,json=[self.record])
        if path=="/rest/v1/scv6_evidence":
            if r.method=="POST":
                data=json.loads(r.content);self.evidence={**data,"id":str(uuid4()),"object_name":self.event+"/"+data["sha256"]+".png"}
                return httpx.Response(201,json=[self.evidence])
            return httpx.Response(200,json=[self.evidence] if self.evidence else [])
        if path.startswith("/storage/v1/object/authenticated/scv6-evidence/"):
            return httpx.Response(200,content=self.blob) if self.blob is not None else httpx.Response(404,json={"error":"not found"})
        if path.startswith("/storage/v1/object/scv6-evidence/"):
            self.assertEqual(r.headers["x-upsert"],"false");self.blob=r.content;return httpx.Response(200,json={"Key":path})
        if path=="/rest/v1/scv6_audit":return httpx.Response(200,json=[])
        return httpx.Response(404)
    def s(self):return self.repo.identity("user-token")
    def test_login_forwards_password_only_to_auth(self):
        r=self.repo.login("test@example.invalid","test-pwd")
        self.assertEqual(r,{"access_token":"a1","refresh_token":"r2","expires_in":3600,"token_type":"bearer"})
    def test_login_invalid_credentials(self):
        self.auth_status=400
        with self.assertRaises(APIError) as e:self.repo.login("test@example.invalid","test-pwd")
        self.assertEqual(e.exception.status,401)
        self.assertNotIn("test-pwd",str(e.exception))
    def test_refresh(self):
        self.assertEqual(self.repo.refresh("r1")["refresh_token"],"r2")
    def test_logout(self):
        self.s().logout()
        self.assertEqual(self.requests[-1].url.path,"/auth/v1/logout")
    def test_forwards_token_and_role(self):self.assertEqual(self.s().memberships,[{"site_id":self.site,"role":"operator","name":"Sede"}])
    def test_auth_fail(self):
        self.auth_status=401
        with self.assertRaises(APIError) as e:self.s()
        self.assertEqual(e.exception.status,401)
    def test_anonymous_rejected(self):
        self.anonymous=True
        with self.assertRaises(APIError) as e:self.s()
        self.assertEqual(e.exception.status,401)
    def test_invalid_key(self):
        with self.assertRaises(ValueError):SupabaseRepository("https://test.supabase.co","sb_secret_demo",self.client)
    def test_invalid_url(self):
        with self.assertRaises(ValueError):SupabaseRepository("https://example.com","sb_publishable_demo",self.client)
    def test_timeout_closed(self):
        self.network=True
        with self.assertRaises(APIError) as e:self.s()
        self.assertEqual(e.exception.status,503)
    def test_reject_wrong_site(self):
        with self.assertRaises(APIError) as e:self.s().list_events(str(uuid4()),None,10,0)
        self.assertEqual(e.exception.status,404)
    def test_operator_cannot_create_camera(self):
        with self.assertRaises(APIError) as e:self.s().create_camera({"site_id":self.site,"name":"a","device_code":"x"})
        self.assertEqual(e.exception.status,403)
    def test_create_event_derived_site(self):
        e,created=self.s().create_event(self.payload);self.assertTrue(created)
        r=next(r for r in self.requests if r.method=="POST")
        self.assertEqual(json.loads(r.content)["site_id"],self.site)
        self.assertNotIn("created_by",json.loads(r.content))
    def test_retry_idempotent(self):
        self.existing=self.record
        e,created=self.s().create_event(self.payload);self.assertFalse(created)
    def test_retry_conflict(self):
        self.existing={**self.record,"score":0.1}
        with self.assertRaises(APIError) as e:self.s().create_event(self.payload)
        self.assertEqual(e.exception.status,409)
    def test_review_optimistic(self):
        e=self.s().review(self.event,{"status":"revisado","note":"x","expected_version":1});self.assertEqual(e["version"],2)
    def test_evidence_roundtrip(self):
        b=b"demo bytes";h=hashlib.sha256(b).hexdigest();s=self.s()
        e,created=s.upload(self.event,b,"image/png",h,"png");self.assertTrue(created);self.assertNotIn("object_name",e)
        self.assertEqual(s.download(self.event,h),(b,"image/png"))
        self.assertFalse(s.upload(self.event,b,"image/png",h,"png")[1])
    def test_evidence_corruption(self):
        b=b"demo";h=hashlib.sha256(b).hexdigest();s=self.s();s.upload(self.event,b,"image/png",h,"png");self.blob=b"corrupt"
        with self.assertRaises(APIError) as e:s.download(self.event,h)
        self.assertEqual(e.exception.status,502)
    def test_audit_admin_only(self):
        with self.assertRaises(APIError) as e:self.s().audit(self.site,20,0)
        self.assertEqual(e.exception.status,403)

if __name__=="__main__":unittest.main()
