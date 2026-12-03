# Aciertos, errores y pendientes

| Aspecto | Resultado | Límite |
|---|---|---|
| IDs ficticios | Pruebas de cambios, ausencia, orden, colisiones y filas inválidas aprobadas | No evalúa ByteTrack ni identidades reales |
| Persistencia | Alta y lectura tras reabrir SQLite aprobadas | No se probó carga concurrente intensiva |
| Idempotencia | Reintento idéntico no crea otro registro; contenido distinto con misma clave se rechaza | No equivale a deduplicación semántica de incidentes |
| Revisión | Transiciones a revisado o descartado y su historial aprobados | No hay autenticación ni auditoría inmutable |
| Campos | UUID, fecha con zona horaria y estados probados | No se validó API real |
| Evidencia | Formato y tamaño declarados comprobados | No se leen archivos reales |
| Entorno | 19 pruebas aprobadas en Linux/Python 3.13.5 | Windows/Python 3.12 pendiente |
| Base original | No ejecutada en esta sesión | Integridad SHA-256 y reproducción pendientes |

No hubo fallos en la última ejecución de las pruebas incluidas. Los límites anteriores no se presentan como corregidos. Los datos de demostración son ficticios.
