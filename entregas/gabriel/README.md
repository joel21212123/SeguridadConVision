# SeguridadConVision — aporte preliminar de Fases 4 y 5

Prototipo académico independiente para comprobar registros de IDs ficticios y el flujo de revisión de eventos simulados. No captura video, no realiza seguimiento visual ni detección de armas o violencia y no conecta con cámaras, API ni Supabase.

## Ejecución en Windows

Desde `D:\SeguridadConVision\entregas\gabriel`, con Python 3.12 ya instalado:

```powershell
py -3.12 -B -m unittest discover -s tests -v
py -3.12 -B demo.py
```

No requiere pip, entorno virtual, GPU ni modelos. `demo.py` escribe `resultados/demo.json`. Las bases SQLite temporales se crean dentro de la carpeta del aporte y se eliminan al terminar. No subir bases ni datos privados.

## Archivos

- `fase4/evaluar_seguimiento.py`: auditoría de etiquetas temporales ficticias. No ejecuta ByteTrack.
- `fase5/eventos.py`: almacén local simulado, idempotencia y revisión con historial.
- `integracion/contrato_backend.py`: validación local parcial de campos documentados; `evento_demo` no es un tipo autorizado para el importador real.
- `tests/test_demo.py`: 19 pruebas independientes.
- `resultados/`: muestra reproducible y registro de pruebas en Linux con Python 3.13.5.
- `INFORME_TECNICO.md` y `ACIERTOS_Y_ERRORES.md`: alcance, resultados y pendientes.

La reproducción del código original, la comprobación de su manifiesto SHA-256 y la ejecución en Windows/Python 3.12 siguen pendientes. No se han realizado cambios ni commits en GitHub desde el entorno de preparación del paquete.
