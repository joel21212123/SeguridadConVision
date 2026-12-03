from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "fase6"))
from fase8.prevalidar_eventos import convert, load_rows, parse_start
from scv6.models import EventCreate
from scv6.main import create_app
# Import support explicitly from phase6 because the phase8 tests also use unittest.
from tests.support.local import LocalRepository
from tests.support.demo import init_demo
from fastapi.testclient import TestClient

FIXTURE = ROOT / "fase7/evidencias_fase7/correlacion_eventos_sinteticos.jsonl"


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(load_rows(FIXTURE))
        self.map = {"hogar_simulado": str(uuid4()), "trabajo_simulado": str(uuid4())}
        self.start = parse_start("2026-12-02T12:00:00-05:00")

    def test_fixture_matches_api(self):
        out, skipped = convert(self.rows, self.map, self.start, "prueba01")
        self.assertEqual((len(out), len(skipped)), (8, 1))
        self.assertTrue(all(EventCreate.model_validate(p) for p in out))
        self.assertEqual(out[0]["observed_at"],"2026-12-02T17:00:01+00:00")
        self.assertEqual(out[0]["score"], 0.3)
        self.assertIsNone(next(p for p in out if p["event_type"]=="posible_caida_en_zona")["score"])
        self.assertNotIn("entrada_a_zona_restringida", [p["event_type"] for p in out])

    def test_no_unknown_camera(self):
        with self.assertRaises(ValueError):
            convert(self.rows, {"hogar_simulado": self.map["hogar_simulado"]}, self.start, "prueba01")

    def test_no_dispatch(self):
        rows = deepcopy(self.rows)
        rows[0]["dispatch_automatico"] = True
        with self.assertRaises(ValueError):
            convert(rows,self.map,self.start,"prueba01")

    def test_incompatible_signals(self):
        rows = deepcopy(self.rows)
        rows[3]["señales"][0]["camera"] = "trabajo_simulado"
        with self.assertRaises(ValueError):
            convert(rows,self.map,self.start,"prueba01")

    def test_absolute_time_required(self):
        with self.assertRaises(ValueError):
            parse_start("2026-12-02T12:00:00")

    def test_duplicate_uuid_rejected(self):
        with self.assertRaises(ValueError):
            convert(self.rows,dict.fromkeys(self.map,str(uuid4())),self.start,"prueba01")

    def test_stable_ids_retry(self):
        a,_ = convert(self.rows,self.map,self.start,"grab01")
        b,_ = convert(self.rows,self.map,self.start,"grab01")
        c,_ = convert(self.rows,self.map,self.start,"grab02")
        self.assertEqual(a,b)
        self.assertNotEqual(a[0]["source_event_id"],c[0]["source_event_id"])

    def test_real_api_contract_with_isolated_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            repo=LocalRepository(folder)
            fixture=init_demo(folder)
            site=fixture["site_id"]
            headers={"Authorization":"Bearer "+fixture["users"]["admin"]["token"]}
            with TestClient(create_app(repo,"test")) as client:
                mapping={}
                for camera in self.map:
                    resp=client.post("/api/v1/cameras",headers=headers,
                                     json={"site_id":site,"name":camera,"device_code":camera})
                    self.assertEqual(resp.status_code,201)
                    mapping[camera]=resp.json()["id"]
                out,_=convert(self.rows,mapping,self.start,"prueba_aislada")
                for p in out:
                    self.assertEqual(client.post("/api/v1/events",headers=headers,json=p).status_code,201)
                for p in out:
                    self.assertEqual(client.post("/api/v1/events",headers=headers,json=p).status_code,200)
                data=client.get("/api/v1/events",headers=headers,params={"site_id":site}).json()
                self.assertEqual(len(data),8)
                self.assertTrue(all(e["status"]=="pendiente" for e in data))
