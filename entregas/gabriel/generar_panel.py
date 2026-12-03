import json
import re
from pathlib import Path
from html import escape

base = Path(__file__).resolve().parent
resultados = base / "resultados"

demo = json.loads(
    (resultados / "demo_windows.json").read_text(encoding="utf-8-sig")
)
integridad = json.loads(
    (resultados / "integridad_arturo.json").read_text(encoding="utf-8-sig")
)
pruebas = (resultados / "pruebas_windows.txt").read_text(
    encoding="utf-8-sig"
)

pruebas_ok = len(re.findall(r"\.\.\. ok\s*$", pruebas, re.M))
seguimiento = demo["seguimiento"]
eventos = demo["eventos"]

def fila(nombre, valor):
    return f"<tr><td>{escape(str(nombre))}</td><td>{escape(str(valor))}</td></tr>"


def contar(nombre):
    registro = (resultados / nombre).read_text(
        encoding="utf-8-sig"
    )
    cantidad = len(re.findall(
        r"\.\.\. ok\s*$", registro, re.M
    ))
    if not re.search(r"^OK\s*$", registro, re.M):
        raise ValueError("Suite no aprobada: " + nombre)
    return cantidad


metricas = [
    ("Pruebas propias", pruebas_ok + contar("pruebas_revision_simulada.txt")),
    ("Pruebas originales", contar("pruebas_bytetrack.txt") + contar("pruebas_video_arturo.txt") + contar("pruebas_evidencias_arturo.txt")),
    ("Total de pruebas", pruebas_ok + sum(contar(n) for n in (
        "pruebas_revision_simulada.txt",
        "pruebas_bytetrack.txt",
        "pruebas_video_arturo.txt",
        "pruebas_evidencias_arturo.txt"
    ))),
    ("Archivos integr os".replace(" ", ""), integridad["correctos"]),
    ("Archivos faltantes", len(integridad["faltantes"])),
    ("Diferencias SHA-256", len(integridad["diferencias"]))
]

tarjetas = "".join(
    f"<article><small>{escape(n)}</small><strong>{v}</strong></article>"
    for n, v in metricas
)

tabla = "".join([
    fila("Observaciones", seguimiento["registros"]),
    fila("Objetos ficticios", seguimiento["objetos_ficticios"]),
    fila("Observaciones sin ID", seguimiento["sin_id"]),
    fila("Cambios de ID", seguimiento["cambios_id_entre_observaciones"]),
    fila("IDs compartidos", seguimiento["ids_compartidos_entre_objetos"])
])

historial = " &rarr; ".join(
    escape(e) for e in eventos["historial_estados"]
)

html = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SeguridadConVision | Validacion</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f4f6f8;color:#203044;
font-family:Segoe UI,Arial,sans-serif}
header{background:#142e40;color:white;padding:28px}
main{max-width:1100px;margin:auto;padding:30px}
h1{margin:0;font-size:26px}
h2{font-size:19px}
small{color:#64748b}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:16px}
article,section{background:white;border:1px solid #dde4eb;
border-radius:12px;padding:24px}
strong{display:block;font-size:32px;margin-top:12px;color:#176b62}
section{margin-top:22px}
table{width:100%;border-collapse:collapse}
td{padding:14px;border-bottom:1px solid #e5e7eb}
td:last-child{text-align:right}
footer{padding:22px;color:#64748b;text-align:center}
</style>
</head>
<body>
<header>
<h1>SeguridadConVision</h1>
<p>Fases 4 y 5 | Panel de validacion tecnica</p>
</header>
<main>
<p>Demostracion offline con datos sinteticos.</p>
<div class="grid">__TARJETAS__</div>
<section>
<h2>Evaluacion de registros sinteticos</h2>
<table>__TABLA__</table>
</section>
<section>
<h2>Historial del evento simulado</h2>
<p>__HISTORIAL__</p>
<p>Duplicado rechazado: __DUPLICADO__</p>
</section>
<section>
<h2>Alcance y limitaciones</h2>
<p>Se reprodujeron pruebas sinteticas de ByteTrack. No se ejecutaron detectores.
La conexion con el backend real sigue pendiente.
La integridad SHA-256 no certifica el rendimiento de los modelos.</p>
</section>
</main>
<footer>SeguridadConVision | Informe de validacion local</footer>
</body>
</html>"""

html = html.replace("__TARJETAS__", tarjetas)
html = html.replace("__TABLA__", tabla)
html = html.replace("__HISTORIAL__", historial)
html = html.replace(
    "__DUPLICADO__",
    "Si" if eventos["duplicado_rechazado"] else "No"
)

destino = resultados / "panel_validacion.html"
destino.write_text(html, encoding="utf-8")
print("Panel generado:", destino)
