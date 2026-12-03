# Informe de aciertos y errores - Fases 4 y 5

## 1. Desarrollo realizado

Se desarrollo un prototipo para evaluar registros sinteticos
de seguimiento y gestionar eventos simulados mediante Python
y SQLite. Asimismo, se reprodujeron pruebas originales de
ByteTrack, procesamiento de video y verificacion de evidencias.

## 2. Aciertos

- Reproduccion satisfactoria de las nueve pruebas de ByteTrack.
- Validacion de la consistencia de identificadores sinteticos.
- Persistencia de eventos mediante SQLite.
- Control de registros duplicados y conflictos.
- Registro del historial de revision humana.
- Validacion de fechas, identificadores y estados.
- Reproduccion de cuatro pruebas originales de video.
- Reproduccion de cuatro pruebas originales de evidencias.
- Verificacion SHA-256 de los 149 archivos originales.
- Implementacion de un panel HTML de resultados.
- Validacion del prototipo en Windows y Linux.
- Trabajo independiente sin modificar archivos del equipo.

## 3. Errores y dificultades encontradas

| Dificultad | Solucion aplicada | Estado |
|---|---|---|
| Entorno remoto sin acceso al disco D | Ejecucion y validacion mediante PowerShell local | Resuelto |
| Dependencias de IA no instaladas | Creacion de entorno virtual independiente | Resuelto |
| Diferencias respecto al entorno original | Validacion con Python 3.12 y PyTorch CPU | Resuelto para las pruebas seleccionadas |
| PowerShell interpretaba la salida de unittest como error | Redireccion mediante cmd.exe | Resuelto |
| Espacios sobrantes detectados por Git | Correccion del formato de los archivos | Resuelto |
| Panel con resultados desactualizados | Actualizacion del generador HTML | Resuelto |
| Diferencias entre el contrato local y el backend | Comparacion documental de ambos contratos | Integracion pendiente |

## 4. Resultados obtenidos

| Pruebas | Aprobadas | Fallidas |
|---|---:|---:|
| Prototipo inicial | 19 | 0 |
| Revision simulada adicional | 6 | 0 |
| ByteTrack original | 9 | 0 |
| Video original | 4 | 0 |
| Evidencias originales | 4 | 0 |
| Total | 42 | 0 |

Integridad de archivos originales: 149 de 149.
Archivos faltantes: 0.
Diferencias SHA-256: 0.

## 5. Tecnologias utilizadas

Python 3.12, PyTorch 2.11.0 CPU, Ultralytics 8.4.183,
ByteTrack, OpenCV, NumPy, SQLite, unittest, HTML,
CSS, PowerShell, Git y GitHub.

## 6. Limitaciones y pendientes

Las pruebas corresponden a escenarios controlados y datos
sinteticos. No certifican precision operativa con camaras reales.

La deteccion operativa de riesgos, la integracion con el backend
y la validacion integral del sistema permanecen pendientes.

## 7. Conclusion

Los componentes evaluados superaron las 42 pruebas seleccionadas.
El aporte se encuentra documentado y publicado en una rama
independiente, disponible para revision y consolidacion
con las entregas de los demas integrantes.
