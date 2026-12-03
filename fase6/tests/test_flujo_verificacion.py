"""Verify the operator's script against a temporary injected API (never Supabase)."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from scv6.main import create_app
from tests.support.local import LocalRepository
from tests.support.demo import init_demo
from scripts.verificar_flujo_real import run_flow, CAMERA_CODE


class VerificationFlowTests(unittest.TestCase):
    def test_flow_and_resume_without_duplicates(self):
        with TemporaryDirectory() as path:
            folder = Path(path)
            repo = LocalRepository(folder)
            data = init_demo(folder)
            site = data["site_id"]
            headers = {"Authorization": "Bearer " + data["users"]["admin"]["token"]}
            with TestClient(create_app(repo, "test")) as c:
                out = []
                first = run_flow(c, headers, site, out.append)
                second = run_flow(c, headers, site, out.append)
                self.assertEqual(first, second)
                self.assertEqual(len(out), 14)
                cameras = c.get("/api/v1/cameras", headers=headers, params={"site_id": site}).json()
                events = c.get("/api/v1/events", headers=headers, params={"site_id": site}).json()
                self.assertEqual(len(cameras), 1)
                self.assertEqual(cameras[0]["device_code"], CAMERA_CODE)
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]["status"], "descartado")
                evidences = c.get(f"/api/v1/events/{first['event_id']}/evidences",
                                  headers=headers).json()
                self.assertEqual(len(evidences), 1)
                audit = c.get("/api/v1/audit", headers=headers, params={"site_id": site}).json()
                self.assertEqual(len(audit), 4)
    def test_no_write_on_incompatible_camera(self):
        with TemporaryDirectory() as path:
            folder = Path(path)
            repo = LocalRepository(folder)
            data = init_demo(folder)
            site = data["site_id"]
            headers = {"Authorization": "Bearer " + data["users"]["admin"]["token"]}
            with TestClient(create_app(repo, "test")) as c:
                r = c.post("/api/v1/cameras", headers=headers,
                           json={"site_id":site,"device_code":CAMERA_CODE,"name":"Otra camara"})
                self.assertEqual(r.status_code,201)
                with self.assertRaisesRegex(RuntimeError, "incompatible"):
                    run_flow(c,headers,site,lambda _:None)
                self.assertEqual(c.get("/api/v1/events",headers=headers,params={"site_id":site}).json(),[])


if __name__ == "__main__":
    unittest.main()
