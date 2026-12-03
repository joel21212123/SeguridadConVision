# Supabase: instalación real de Fase 6

**Estado:** migración `scv6_backend_initial` aplicada, verificada en PostgreSQL. El proyecto existente SeguridadConVision-Entrenamiento se aprovechó para evitar otro plan; no se modificaron las cinco tablas de entrenamiento ni el bucket training-private. Base, storage y autenticación reales. La API se inicia en la Dell con `scripts/iniciar.ps1` y usa las credenciales publicables del archivo config_public.json (no secret/service_role). No volver a ejecutar el SQL inicial.

## Objetos de Fase 6

- public.scv6_sites
- public.scv6_memberships
- public.scv6_cameras
- public.scv6_events
- public.scv6_evidence
- public.scv6_audit
- scv6_private: funciones de auditoría y reglas de integridad.
- bucket scv6-evidence privado, JPEG/PNG, 2 MiB.

Las tablas nuevas tienen RLS activado; anon no tiene permiso SELECT. Se aplicaron grants por columna para impedir falsificar actores y auditoría. La sede SeguridadConVision tiene un administrador con cuenta Auth confirmada, asignación verificada bajo rol autenticado. Se registra el rol en membresías, no en metadata editable por usuario. No hay alta automática de cuentas ni autoelevación de rol.

## Inicio de sesión y usuarios

Utiliza la cuenta de **Authentication → Users** del proyecto, que es distinta de la cuenta de acceso al Dashboard (pueden usar el mismo correo). El backend recibe correo/contraseña únicamente por API local para delegarlos a Auth; devuelve tokens, no persiste credenciales. Usa `scripts/verificar_conexion.py` con la API iniciada. No envíes credenciales a nadie. El cierre de sesión revoca la sesión de renovación; los JWT emitidos pueden seguir siendo válidos hasta su expiración, por eso la autorización de datos consulta las membresías actuales.

Los operadores y lectores futuros se crean desde Auth por el administrador autorizado; tras confirmar su identidad se asignan roles por SQL administrativo. Utiliza UUID reales y conserva correos fuera del repositorio:

```sql
-- Ejemplo parametrizado, no ejecutar literalmente con marcadores.
INSERT INTO public.scv6_memberships(site_id,user_id,role)
VALUES ('UUID_SEDE','UUID_USUARIO','operator');
-- Roles disponibles: admin, operator, viewer.
```

El paquete no incluye contraseña ni JWT real. La clave publishable puede estar en cliente; los permisos efectivos los decide Auth/RLS. Sobrescribe URL/clave mediante variables de entorno para otro proyecto autorizado. Nunca uses service_role o clave secret desde cliente.

## Verificación

`sql/02_verificar_instalacion.sql` inspecciona el esquema. `sql/03_pruebas_rls_transaccionales.sql` inserta fixtures transitorios, cambia roles PostgreSQL y revierte al final; no inicia sesión ni crea usuarios de aplicación persistentes. Se utilizó antes de provisionar al administrador. Se probaron operaciones y negaciones reales de PostgreSQL. No ejecutar con datos presentes sin adaptar los asertos al proyecto (el test requiere entorno limpio y no contiene usuarios reales). La prueba RLS no prueba transporte de Auth ni binarios de Storage.

Desde la Dell, después de la prueba de login y lectura, probar la creación de una cámara real identificada por código local, un evento autorizado y, si corresponde, una imagen JPEG/PNG autorizada. Probar también con otros roles/cuentas y la Data API/Storage directamente antes de exponer a Internet. La correlación o el monitor pueden generar señales, pero Fase 6 no certifica los detectores.

El almacenamiento no permite sobrescritura desde clientes. Se reserva metadata y se verifica hash y tamaño en la descarga; si la carga del objeto falla, el reintento utiliza los mismos bytes. No confiar en MIME declarado por otros clientes ni mostrar archivos directamente. RLS de Storage limita acceso por evento/sede. La función de auditoría privilegiada está en esquema privado con EXECUTE revocado a clientes y actor auth.uid().

Asesores del proyecto: una advertencia Auth por protección contra contraseñas filtradas deshabilitada. No se modificó configuración global ni plan. Revisar esta y otras medidas antes del despliegue público. Es necesario definir TLS, cuotas, límites de tasa, retención, respaldo y revisión de acceso; no es una certificación de seguridad.

Referencias oficiales: [seguridad de Data API](https://supabase.com/docs/guides/api/securing-your-api), [Storage access control](https://supabase.com/docs/guides/storage/security/access-control), [Auth getUser](https://supabase.com/docs/reference/python/auth-getuser), [password security](https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection).

## Cierre verificable 02/12/2026

El flujo Auth/REST/Storage real pasó 7/7 desde la Dell. SQL corroboró un evento técnico descartado v2, imagen PNG de 3.567 bytes con objeto existente y cuatro acciones de auditoría. Bucket privado, dos datasets de entrenamiento preservados. Ver `evidencias/flujo_windows_real.json`. La prueba no acredita uso de cámaras reales ni producción.
