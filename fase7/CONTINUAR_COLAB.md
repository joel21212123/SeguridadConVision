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
