# Fase 8 — Preintegración de Fase 6 y Fase 7

**Estado:** unión de código y contrato local experimental; no es despliegue, no activa IA ni alertas reales. Ambas ramas originales conservan sus archivos e historiales. Fase 6 terminó las siete pruebas funcionales en la Dell con Supabase real. Fase 7 concluyó su entrenamiento y evaluación académica, pero sus candidatos no están autorizados para vigilancia operativa. No se modifica main, las ramas de compañeros ni los datasets.

## Componentes y pruebas

- `fase6/`: FastAPI y Supabase Auth/REST/Storage reales, informes y evidencia 7/7.
- `fase7/`: entrenamiento, métricas y 32 figuras, correlador experimental, artefactos privados fuera de Git.
- `fase8/prevalidar_eventos.py`: adapta la salida JSONL del correlador a los campos de `POST /api/v1/events`. Solo genera un archivo local (sin llamadas HTTP). Exige UUIDs de cámara explícitos, hora de captura auténtica con zona horaria e identificador estable de grabación. No interpreta zona general como intrusión, ni suma probabilidades, ni inventa diagnósticos. Los scores correlacionados son null. Todos los nombres de modelos se marcan fase7_exp. No ignora entradas incoherentes: rechaza todo el lote antes de escribir. Los mensajes/señales originales siguen en el JSONL de origen y no se pasan como campos no soportados por la API.
- `fase8/tests/test_prevalidar_eventos.py`: 8 pruebas aprobadas; una prueba usa el contrato real de FastAPI con repositorio temporal aislado: 8 payloads válidos, 8 reintentos HTTP 200, 8 eventos únicos pendientes; no toca Supabase. La fila de presencia en zona configurada se omite porque no tiene equivalencia directa justificada.

## Ejecución de pruebas en Windows

Desde la raíz de la rama integrada. Usar Python 3.11 ya instalado en fase6:

```powershell
cd fase6
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
.\fase6\.venv\Scripts\python.exe -m unittest discover -s fase8/tests -v
$env:PYTHONPATH = "$PWD\fase7\backend"
.\fase6\.venv\Scripts\python.exe -m unittest discover -s fase7/backend/tests -p test_correlacion_riesgos.py -v
Remove-Item Env:PYTHONPATH
```

El entorno IA y el entrenamiento de Fase 7 siguen documentados por separado; no instalar Torch ni YOLO para realizar estas pruebas de unión. Los notebooks y datasets de entrenamiento no se reprocesaron.

La herramienta offline acepta `entrada.jsonl --mapa mapa.json --inicio ISO_CON_ZONA --id-grabacion ID_ESTABLE --salida salida_nueva.jsonl`. El mapa es un objeto JSON de códigos técnicos a UUIDs de cámaras; no inventar UUIDs de una cámara real ni hora de captura. Para datos sintéticos de prueba, utilizar identificadores de prueba aislados y hora explícitamente sintética. No importar el resultado al servicio real sin autorización y validación independiente. No hay opción de envío a la nube en esta herramienta.

## Bloqueos para operación real

1. Criterios de aceptación y evaluación externa de cada detector antes de habilitarlo. Las métricas históricas no certifican la seguridad.
2. Adquisición de cámaras autorizadas, reloj común, reconexión, pruebas prolongadas, latencia/memoria/FPS medida; privacidad y retención de evidencias.
3. Validación de roles multiusuario por HTTP y seguridad de despliegue (HTTPS, límites, respaldo, protección de contraseñas). Fase 6 ya verificó su flujo admin y aislamiento RLS por SQL.
4. Coordinar código de otras fases y la aplicación móvil con sus responsables. Revisar contratos y dependencias antes de unir más ramas.
5. Consolidar documentación general y revisar por equipo antes de fusionar con main. La rama integrada es de trabajo y reversible.
