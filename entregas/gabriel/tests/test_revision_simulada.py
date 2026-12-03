import tempfile
import unittest
from pathlib import Path
from fase5.eventos import RegistroDemo


class RevisionSimuladaTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(
            dir=Path(__file__).resolve().parents[1]
        )
        self.addCleanup(self.tmp.cleanup)

        self.ruta = Path(self.tmp.name) / "revision.sqlite"
        self.reg = RegistroDemo(self.ruta)

        self.datos = {
            "camera_id": "00000000-0000-4000-8000-000000000001",
            "source_event_id": "revision-demo-001",
            "fecha": "2026-12-03T10:00:00-05:00",
            "estado": "pendiente",
            "tipo": "evento_demo",
            "origen": "simulado"
        }

        self.clave = (
            self.datos["camera_id"],
            self.datos["source_event_id"]
        )

        self.reg.registrar(self.datos)

    def test_f5020_justificacion_obligatoria(self):
        for motivo in ("", "   "):
            with self.subTest(motivo=motivo):
                with self.assertRaises(ValueError):
                    self.reg.revisar(
                        *self.clave, "revisado", motivo
                    )

        self.assertEqual(
            self.reg.consultar(*self.clave)["estado"],
            "pendiente"
        )
        self.assertEqual(
            len(self.reg.historial(*self.clave)), 1
        )

    def test_f5021_estado_no_admitido(self):
        with self.assertRaises(ValueError):
            self.reg.revisar(
                *self.clave, "desconocido", "Prueba"
            )

        self.assertEqual(
            self.reg.consultar(*self.clave)["estado"],
            "pendiente"
        )
        self.assertEqual(
            len(self.reg.historial(*self.clave)), 1
        )

    def test_f5022_duplicado_despues_revision(self):
        self.reg.revisar(
            *self.clave, "revisado", "Revision ficticia"
        )

        self.assertFalse(
            self.reg.registrar(self.datos)
        )

        self.assertEqual(
            self.reg.consultar(*self.clave)["estado"],
            "revisado"
        )

        self.assertEqual(
            len(self.reg.historial(*self.clave)), 2
        )

    def test_f5023_conflicto_despues_revision(self):
        self.reg.revisar(
            *self.clave, "descartado", "Prueba ficticia"
        )

        alterado = dict(
            self.datos,
            fecha="2026-12-03T11:00:00-05:00"
        )

        with self.assertRaises(ValueError):
            self.reg.registrar(alterado)

        actual = self.reg.consultar(*self.clave)

        self.assertEqual(actual["estado"], "descartado")
        self.assertEqual(
            actual["fecha"], self.datos["fecha"]
        )
        self.assertEqual(
            len(self.reg.historial(*self.clave)), 2
        )

    def test_f5024_independencia_eventos(self):
        segundo = dict(
            self.datos,
            source_event_id="revision-demo-002"
        )

        self.reg.registrar(segundo)

        self.reg.revisar(
            *self.clave, "descartado", "Prueba ficticia"
        )

        otra_clave = (
            segundo["camera_id"],
            segundo["source_event_id"]
        )

        self.assertEqual(
            self.reg.consultar(*otra_clave)["estado"],
            "pendiente"
        )

        self.assertEqual(
            len(self.reg.historial(*otra_clave)), 1
        )

    def test_f5025_revision_persistente(self):
        self.reg.revisar(
            *self.clave, "revisado", "Revision persistente"
        )

        reabierto = RegistroDemo(self.ruta)

        self.assertEqual(
            reabierto.consultar(*self.clave)["estado"],
            "revisado"
        )

        historial = reabierto.historial(*self.clave)

        self.assertEqual(
            [fila[0] for fila in historial],
            ["pendiente", "revisado"]
        )

        self.assertEqual(
            historial[-1][2], "Revision persistente"
        )


if __name__ == "__main__":
    unittest.main()
