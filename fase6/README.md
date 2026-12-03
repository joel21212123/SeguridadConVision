# Fase 6 — Backend, API, PostgreSQL/Supabase, roles y evidencias

**Estado:** backend funcional y esquema PostgreSQL/Supabase real instalado. La sede SeguridadConVision tiene un administrador confirmado. El arranque usa Supabase Auth, Data API y Storage siempre; no existe modo de demostración en la aplicación. Los datos de entrenamiento de Fase 7 están separados y no se han modificado. Las señales se registran para revisión humana, sin confirmar delitos ni diagnósticos ni despachar emergencias automáticamente.

## 1. Ejecutar en Windows (Dell)

Requisitos: Python 3.11 de 64 bits, PowerShell, Git e Internet. No se necesita GPU, Docker, PyTorch ni YOLO. Descarga la rama `Joel/fase6-backend` de tu repositorio privado y entra a `fase6`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\iniciar.ps1
```

El script crea un entorno virtual si no existe, instala dependencias fijadas y arranca la API en `http://127.0.0.1:8086/docs`. Mantén esa terminal abierta. El archivo `config_public.json` contiene únicamente la URL y la clave **publicable** del proyecto, no una clave secreta ni contraseña. La API usa el JWT de cada usuario; sin autenticación no accede a los datos.

En otra terminal desde `fase6`:

```powershell
.\.venv\Scripts\python.exe scripts\verificar_conexion.py
```

Introduce tu correo y contraseña de **Supabase Authentication → Users** (la contraseña no aparece ni se almacena). La prueba usa la API real: inicio de sesión, consulta sede y rol, cámaras, eventos y auditoría, y cierra sesión. No crea registros. Si se confirma la conexión, puedes usar Swagger en `/docs`: abre POST /api/v1/auth/login, inicia sesión, copia el access_token al botón Authorize (sin escribir Bearer), consulta GET /api/v1/me y utiliza el site_id para registrar cámaras y revisar eventos. No compartas tokens, no guardes contraseñas en archivos, no pegues la respuesta de login en chat.

**Arranque en la Dell (confirmado el 02/12/2026, hora de Perú):** repositorio clonado en `D:\Proyectos\SeguridadConVision-Fase6\fase6`, dependencias instaladas con éxito y Uvicorn escuchando en `http://127.0.0.1:8086`. No es todavía comprobación de autenticación o almacenamiento remoto. Véase [evidencia de arranque](evidencias/arranque_windows.json).

La migración y pruebas RLS ya se ejecutaron en Supabase. No hace falta crear otra base ni volver a ejecutar `01_schema.sql`. La API se ejecuta localmente en tu Dell; la persistencia es remota. La comprobación HTTP de inicio de sesión y consultas ya pasó en la Dell (02/12/2026, Perú); la sede SeguridadConVision devolvió rol admin y cero cámaras/eventos/auditoría. La prueba de escritura y evidencia real concluyó también con 7/7 (véase sección 8).

Pruebas de código (solo desarrolladores; no conectan a la base real):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 2. API HTTP (v1)

Autenticación Bearer para todas las rutas de datos; /health es prueba de proceso, no prueba de conectividad remota. Login y renovación son públicos y delegan credenciales a Supabase Auth; el resultado contiene tokens sensibles, nunca compartirlos. La sede se valida con membresías persistentes, no se confía en campos de rol del cliente. `operator` registra y revisa señales; `viewer` consulta; `admin` también registra cámaras y consulta auditoría. No hay altas automáticas de cuentas o membresías.

| Método | Ruta | Rol |
|---|---|---|
| GET | `/health` | Público |
| POST | `/api/v1/auth/login` | Correo y contraseña de aplicación |
| POST | `/api/v1/auth/refresh` | Refresh token válido |
| POST | `/api/v1/auth/logout` | Bearer válido |
| GET | `/api/v1/me` | Autenticado |
| GET | `/api/v1/cameras?site_id=...` | Miembro |
| POST | `/api/v1/cameras` | Admin de sede |
| GET | `/api/v1/events?site_id=...&status=pendiente&limit=50&offset=0` | Miembro |
| POST | `/api/v1/events` | Admin/operador de sede |
| GET | `/api/v1/events/{event_id}` | Miembro |
| PATCH | `/api/v1/events/{event_id}/review` | Admin/operador |
| GET | `/api/v1/events/{event_id}/evidences` | Miembro |
| POST | `/api/v1/events/{event_id}/evidences` | Admin/operador |
| GET | `/api/v1/events/{event_id}/evidences/{sha256}` | Miembro |
| GET | `/api/v1/audit?site_id=...&limit=50&offset=0` | Admin de sede |

Cámara: `{"site_id":"UUID","name":"Entrada","device_code":"cam_01"}`. No envíes credenciales RTSP ni URL de streaming.

Evento (UUID de cámara creado previamente):

```json
{
  "camera_id": "00000000-0000-0000-0000-000000000001",
  "source_event_id": "evento_001",
  "event_type": "caida_visible",
  "observed_at": "2026-12-02T18:30:00-05:00",
  "score": 0.8,
  "model_name": "experimental"
}
```

La sede se deriva de la cámara; estado inicial `pendiente`, versión 1. Reintento idéntico por cámara+identificador de origen devuelve HTTP 200, no duplica; distinto contenido devuelve 409. Fecha obligatoriamente con zona horaria, normalizada UTC. `score` es opcional y no representa probabilidad clínica o jurídica. Tipos y campos válidos en Swagger y `scv6/models.py`. Sin persona identificada, edad ni datos biométricos.

Revisión: `{"status":"revisado","note":"Revisión humana del indicio","expected_version":1}`. También `descartado`. No reabre ni reemplaza una revisión: conflicto 409. El servidor registra actor y hora; la categoría del evento es inmutable.

Evidencia: cuerpo binario JPEG/PNG, `Content-Type: image/jpeg` o `image/png`; 2 MiB máx., 4 millones de píxeles, sin animaciones, hasta 10 reservas por evento. Validación de imagen y SHA256, no sobrescritura, autorización antes de acceso y descarga como adjunto, sin caché. Los metadatos incluyen SHA, tamaño, MIME, evento y autor; el nombre de almacenamiento es derivado de UUID+SHA, no del nombre cliente. En Supabase se reserva metadata y posteriormente se sube el objeto; una interrupción puede dejar una reserva sin objeto: reintentar los mismos bytes, GET devuelve 404 hasta estar disponible. La auditoría registra la reserva, no afirma que toda reserva tenga un archivo subido.

Respuestas 401 sin token válido, 403 permiso insuficiente, 404 recurso invisible/inexistente, 409 conflicto, 413 archivo excesivo, 415 tipo inválido, 422 validación, 502/503 dependencia o integridad. Esquema final en `/openapi.json`.

## 3. Conectar al monitor (etapa 03)

Importador independiente, no modifica el monitor. Primero crear cámara y obtener UUID. Desde `fase6`:

```powershell
.\.venv\Scripts\python.exe -m scv6.import_monitor ..\backend\datos\eventos.jsonl --camera-id UUID_REAL
```

Sin `--send` solo cuenta y valida los eventos. Para importar, configura el token autorizado como variable local `SCV6_TOKEN` y agrega `--send`. El importador no transmite evidencia salvo que también indiques `--evidence-dir ..\backend\datos`; habilitarlo solo con permiso de las personas y espacios involucrados. Sustituye UUID_REAL por ID obtenido del POST de cámara. Usa una cámara explícita por archivo coherente; descarta campos de fuente/credenciales del registro original. Fase 8 podrá enviar nuevas señales siguiendo el mismo contrato, sin activar candidatos no validados.

## 4. Supabase — instalación real

[Guía de instalación y seguridad](SUPABASE.md). La migración `scv6_backend_initial` se aplicó exitosamente en el proyecto SeguridadConVision-Entrenamiento; se añadieron seis tablas con prefijo scv6_, esquema privado para funciones, 20 políticas RLS, índices, disparadores y bucket privado scv6-evidence (2 MiB por objeto). El responsable tiene el rol admin en la sede SeguridadConVision. La API verifica el usuario con Supabase Auth antes de cada solicitud, y usa su JWT para Data API y Storage, no service_role.

Las pruebas transaccionales sobre PostgreSQL real comprobaron creación y revisión, auditoría obligatoria, bloqueo de actores falsificados, permisos por rol y aislamiento de sedes; los datos de prueba se revirtieron. La membresía real del administrador también se verificó bajo el rol autenticado, sin acceder a su contraseña. La autenticación HTTP y consultas con JWT real se verificaron desde la Dell. La escritura y transferencia real de archivos se verificaron posteriormente; no confundir con pruebas aisladas del adaptador.

## 5. Evidencias y límites

- `evidencias/resultados_pruebas.json`: 56 pruebas automatizadas del código (34 API, 19 adaptador, 3 importador).
- `evidencias/prueba_http_local.json`: 16 comprobaciones HTTP contra servidor de prueba local inyectado, no modo de la aplicación.
- `evidencias/supabase_real.json`: verificación de esquema, rol, RLS y asesores del proyecto real.
- `sql/01_schema.sql`: instalación aplicada, no ejecutar de nuevo.
- `sql/02_verificar_instalacion.sql`: inspección estructural posterior, solo lectura.
- `sql/03_pruebas_rls_transaccionales.sql`: pruebas en una transacción con rollback; utilizar solo entorno autorizado.
- `INFORME_TECNICO_FASE6.md`: arquitectura, resultados, problemas resueltos, límites y siguiente prueba.

El backend todavía no está autorizado para Internet/producción: aplicar TLS, límites de tasa/tamaño, revisión de autorización de fotos, retención/borrado, respaldo, verificación multiusuario por HTTP y pruebas de carga. El asesor Auth advierte que la protección contra contraseñas filtradas está deshabilitada; revisar configuración y disponibilidad del plan. No se cambió la configuración general de Auth. No hay notificaciones push ni activación de modelos reales.

## 6. Plan de unión con Fase 7 y otras fases

[Plan de integración](PLAN_INTEGRACION.md). Las ramas originales se conservan; la unión se hará en una rama separada tras verificar el flujo real de Fase 6 y respetar los límites de los modelos de Fase 7. No fusionar automáticamente con main.

## 7. Verificación de escritura y Storage real

Con Uvicorn abierto, actualiza esta rama (`git pull --ff-only`) y ejecuta `scripts/verificar_flujo_real.py` con el Python de `.venv`. Requiere confirmar las escrituras escribiendo CONFIRMAR y usar la cuenta administradora. Crea o reutiliza una cámara técnica, un evento marcado `PRUEBA_TECNICA_SIN_IA`, una imagen PNG sintética sin datos personales, la revisión `descartado` y sus registros de auditoría. No activa modelos, cámaras físicas ni alarmas. Comprueba reintentos, SHA256, descarga, bloqueo anónimo y versión. No duplica el registro al reanudar; las filas y auditoría permanecen en la base real, identificadas como prueba. Enviar solo salida final sin credenciales. La prueba de código del verificador (2 pruebas nuevas aisladas) pasó; el resultado real se registró en la Dell (sección 8).

## 8. Cierre funcional en Supabase real — 02/12/2026

**7/7 aprobadas** desde la Dell con el administrador real: cámara, evento, reintento sin duplicado, Storage privado con SHA256 de bytes descargados, bloqueo sin token, revisión versionada y auditoría. Se contrastó el evento con SQL remoto: un registro, un PNG de 3.567 bytes (objeto existe), bucket privado, estado descartado, versión 2 y cuatro acciones de auditoría. Dos datasets de entrenamiento siguen presentes; no se modificaron. La imagen técnica no contiene personas y no fue una alerta operativa. Evidencia: `evidencias/flujo_windows_real.json`. Se cierra la Fase 6 funcional según este alcance; queda pendiente seguridad de despliegue público, multiusuario por HTTP y rendimiento bajo carga. La integración con IA permanece experimental.
