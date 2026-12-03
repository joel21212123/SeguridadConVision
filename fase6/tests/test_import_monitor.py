import tempfile,unittest
from pathlib import Path
from uuid import uuid4
from scv6.import_monitor import transform,evidence_path

class ImportTests(unittest.TestCase):
    def test_legacy_event(self):
        camera=uuid4();d=transform({"id":"20261202_01","tipo":"entrada_a_zona_restringida","fecha":"2026-12-02T10:00:00-05:00","fuente":"ignore"},camera)
        self.assertEqual(d["camera_id"],str(camera));self.assertEqual(d["source_event_id"],"20261202_01");self.assertNotIn("fuente",d)
    def test_unsupported_type(self):
        with self.assertRaises(ValueError):transform({"id":"x","tipo":"otro","fecha":"2026-12-02T10:00:00Z"},uuid4())
    def test_evidence_path(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/"ok.png").write_bytes(b"png")
            self.assertEqual(evidence_path(d,"ok.png")[1],"image/png")
            with self.assertRaises(ValueError):evidence_path(d,"../out.png")
if __name__=="__main__":unittest.main()
