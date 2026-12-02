# Continuar en el mismo Colab: seguridad integral

Después de concluir V2, no repetirlo. Agregar una celda nueva al cuaderno operativo. No publicar tokens ni cambiar ramas de otros miembros. El usuario conserva el cuaderno existente; el paquete de scripts está en su Drive privado.

```python
from google.colab import drive
from pathlib import Path
import sys, subprocess, hashlib, zipfile

drive.mount("/content/drive")
base = Path("/content/drive/MyDrive/SeguridadConVision_Entrenamiento/fase7")
paquete = base / "scv_seguridad_integral_v1.zip"
assert hashlib.sha256(paquete.read_bytes()).hexdigest() == "f71e75e65733030c4d5d1691d7b3e0bc30ea4f6e6a08595f4eeeae1c9de1fb87", "Paquete incorrecto"
codigo = Path("/content/scv_integral_codigo_v1")
codigo.mkdir(exist_ok=True)
with zipfile.ZipFile(paquete) as z:
    z.extractall(codigo)

subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                "ultralytics==8.4.225"], check=True)
subprocess.run([sys.executable, str(codigo / "colab_seguridad_integral.py"),
                str(base), "--etapas", "audio", "caidas", "armas"], check=True)
```

- Audio: reproducción del clasificador experimental SESA.
- Caídas: YOLO26n-pose + regresión logística, rasgos persistidos en Drive después de cada clip.
- Armas: YOLO26n, 15 épocas, pesos de cada época en Drive. Si se interrumpe, conservar la carpeta previa; ejecutar de nuevo sólo la etapa no completada (salida nueva). No se promete reanudación automática del ajuste YOLO.
- El script utiliza GPU si está disponible o CPU. No requiere nuevas credenciales de Supabase. Los pilotos nuevos están en Drive privado; lotes anteriores en Supabase privado.
- Informes, pesos y predicciones bajo resultados_seguridad_integral/<fecha>/. Si alguna etapa falla, las demás continúan y estado.json indica el error. Para volver a ejecutar solamente una etapa, cambiar la lista después de "--etapas".
- No utilizar test para ajustar. Falta evaluar cámaras, micrófonos, video continuo y escenarios autorizados.

## Siguiente celda después de la ejecución integral de audio, caída y armas

No repetir la primera celda: se ha registrado el resultado de 02/12/2026. El nuevo candidato utiliza 272 cuadros de grabaciones académicas UCLM, con participantes separados. Mantiene la ejecución en el mismo cuaderno y resultados en una carpeta nueva. La licencia de datos es CC BY-NC 3.0.

```python
from google.colab import drive
from pathlib import Path
import sys, subprocess, hashlib
drive.mount("/content/drive")
base = Path("/content/drive/MyDrive/SeguridadConVision_Entrenamiento/fase7")
script = base / "entrenar_armas_uclm_v1.py"
assert hashlib.sha256(script.read_bytes()).hexdigest() == "081310cf181ab0d73bc797d79f302b4d1b8c5ffa172f7d53612b89c1c084f896"
cmd = [sys.executable, "-u", str(script), str(base / "armas_uclm_v1.zip"),
       str(base), "0e0b7627fe99dbce746259a82f84735f6a2860b6f904356486f08f9d8fff8d19"]
p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, bufsize=1)
for line in p.stdout:
    print(line, end="", flush=True)
if p.wait() != 0:
    raise RuntimeError("El entrenamiento no terminó correctamente")
```

Se ejecutan 15 épocas en CPU o 20 en GPU. Si el entorno se reinició, instalar Ultralytics 8.4.225 antes de la celda. En CPU será más lento que el piloto de 36 cuadros de entrenamiento; conserva checkpoints y no sobrescribe resultados anteriores. La salida está en resultados_armas_reales/. No se promete cumplimiento del umbral de sensibilidad.

## Después de UCLM: caída visible V2

No repetir UCLM; sus resultados están en sección 19 y se conservan como experimento no integrable. Ejecutar en una nueva celda del mismo cuaderno. Datos CAUCAFall con sujetos separados; resultados y caché privados. La celda instala Ultralytics 8.4.225 y las dependencias del clasificador con el mismo intérprete que ejecuta el entrenamiento; no es necesario repetir descargas de datos.

```python
from google.colab import drive
from pathlib import Path
import hashlib, zipfile, subprocess, sys

# Colab puede reiniciar el entorno y perder las dependencias instaladas.
subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                "ultralytics==8.4.225", "scikit-learn", "joblib"], check=True)

drive.mount("/content/drive")
base = Path("/content/drive/MyDrive/SeguridadConVision_Entrenamiento/fase7")
paquete = base / "scv_caidas_cauca_v2.zip"
assert hashlib.sha256(paquete.read_bytes()).hexdigest() == "2058f4bedfa75e5f8a68dbfa45cf0b48353ff3ebea0f3a13b723c73edf824f48"
codigo = Path("/content/scv_caidas_cauca_codigo_v2")
codigo.mkdir(exist_ok=True)
with zipfile.ZipFile(paquete) as z:
    z.extractall(codigo)

cmd = [
    sys.executable, "-u", str(codigo / "entrenar_caidas_cauca.py"),
    str(base / "caucafall_v2.zip"), str(base),
    "6f2d61d4c36e0999263ea403e54d5c8d012ec8adfa52ae869d59458f9c1c5cf9"
]
p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, bufsize=1)
for line in p.stdout:
    print(line, end="", flush=True)
if p.wait() != 0:
    raise RuntimeError("El entrenamiento no terminó correctamente")
```

Salida en resultados_caidas_cauca/. Si la sesión se interrumpe, la celda reutiliza rasgos ya guardados con la misma firma de entorno, versión y dispositivo; no sobrescribe resultados anteriores.

## Evaluación final de candidatos congelados

Tras completar CAUCAFall V2, no repetir entrenamientos. En el mismo cuaderno de Colab, con GPU si está disponible, ejecute una nueva celda. Verifica los paquetes y pesos existentes, evalúa audio por ventanas, caída por ventanas y transferencia a GMDCSA, y arma sobre las 26 grabaciones UCLM completas. Los tres diagnósticos reutilizan corpus consultados, no son pruebas ciegas. Se instala la versión de scikit-learn del entrenamiento para cargar los candidatos.

```python
from google.colab import drive
from pathlib import Path
import hashlib, zipfile, subprocess, sys

subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                "ultralytics==8.4.225", "scikit-learn==1.6.1", "joblib"], check=True)
drive.mount("/content/drive")

base = Path("/content/drive/MyDrive/SeguridadConVision_Entrenamiento/fase7")
paquete = base / "scv_cierre_fase7_v1.zip"
assert hashlib.sha256(paquete.read_bytes()).hexdigest() == "f4285da3304781fe22e79a69e0d15ff23097459b8ef94c391217eabfb78cf1f3"
codigo = Path("/content/scv_cierre_codigo_v1")
codigo.mkdir(exist_ok=True)
with zipfile.ZipFile(paquete) as z:
    z.extractall(codigo)

cmd = [sys.executable, "-u", str(codigo / "validar_cierre_fase7.py"),
       str(base), str(codigo / "uclm_continuo_config.json")]
p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, bufsize=1)
for line in p.stdout:
    print(line, end="", flush=True)
if p.wait() != 0:
    raise RuntimeError("Alguna etapa falló; revisar informe_cierre.json")
```

Los resultados y predicciones se guardan en `resultados_cierre_fase7/<ejecución>/`. El informe se actualiza por etapa; la celda continúa si una etapa produce error y devuelve estado no exitoso al final. Si hay que repetir únicamente una etapa, agregar a `cmd` antes de ejecutarlo `["--etapas", "audio"]`, `["--etapas", "caidas"]` o `["--etapas", "armas"]`. No sobrescribe informes o pesos anteriores. En CPU puede tardar más.

## Cierre registrado (02/12/2026)

La celda anterior finalizó en GPU y se verificaron los cuatro archivos de la ejecución `20261202_204841_363793`. No hace falta repetirla. Consulte [el resultado final](INFORME_TECNICO_FASE7.md#23-resultados-finales-y-decisión-de-cierre-02122026) y el [contrato experimental](CONTRATO_INTEGRACION_FASE8.md). Para la siguiente fase, no activar candidatos experimentales en producción sin validación independiente.
