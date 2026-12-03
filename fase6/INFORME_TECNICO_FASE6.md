# Seguridad con Visión — Informe técnico Fase 6

**Fecha:** 2 de diciembre de 2026 (Perú).  
**Rama:** Joel/fase6-backend; base main, commit 54becb951985bd2114412f012db0ee587de07b69.  
**Estado:** backend funcional con PostgreSQL y Storage reales instalados en Supabase. Validación del transporte HTTP real con la cuenta del responsable pendiente desde su Dell.

## Alcance

API FastAPI con Auth real, cámaras, eventos, revisiones, evidencias y auditoría. Roles admin, operator, viewer; aislamiento por sede, actor obtenido de la identidad autenticada. No necesita cómputo IA. El backend conserva indicios y revisión humana; no altera Fase 7 ni activa modelos experimentales. Compatible con el registro JSONL de etapa 03 mediante importación explícita. El arranque normal no tiene SQLite ni modo demo.

## Arquitectura

```mermaid
flowchart LR
 A[Monitor o cliente autorizado] --> B[FastAPI local /api/v1]
 B --> C[Supabase Auth: login y JWT]
 B --> D[Data API / PostgreSQL con RLS]
 B --> E[Storage privado]
 D --> F[Auditoría inmutable para clientes]
 D --> G[Metadatos de archivos]
```

- Postgres: seis tablas scv6_*, 20 políticas RLS, claves compuestas que impiden referencias entre sedes, índices por sede/fecha, grants por columna y funciones privadas de integridad y auditoría.
- Autenticación: login, renovación y cierre de sesión mediante Supabase Auth, JWT del usuario en las peticiones de la API. No service_role ni credenciales de administrador de base en clientes. La cuenta del responsable se confirmó y asignó al rol admin de la sede SeguridadConVision.
- Integridad: idempotencia por cámara + origen, revisión versionada terminal, SHA256, límite de imagen, no sobrescritura. Se informa conflicto si un origen se reutiliza con contenido distinto.
- Evidencias: bucket scv6-evidence privado con 2 MiB por objeto JPEG/PNG; límite de 10 reservas por evento. La reserva puede quedar pendiente si la subida falla; la reanudación verifica SHA256. Auditoría de reserva, no de carga completada.
- Privacidad: no guardar URL RTSP ni credenciales ni datos identificadores de personas; API en loopback por defecto. La clave publicable de Supabase está en config_public.json; no es clave privada y el acceso depende de JWT y RLS.

## Pruebas ejecutadas

| Grupo | Cantidad | Método | Resultado |
|---|---:|---|---|
| API (código) | 34 | FastAPI TestClient con repositorio de pruebas aislado | 34 aprobadas |
| Adaptador Supabase | 19 | httpx MockTransport | 19 aprobadas |
| Importador monitor | 3 | Validación de eventos y rutas | 3 aprobadas |
| HTTP extremo a extremo local | 16 | Uvicorn loopback, repositorio de pruebas inyectado | 16 aprobadas |
| Supabase PostgreSQL real | 6 tablas / 20 políticas | Aplicación de migración, inspección de esquema | Confirmadas |
| RLS real | conjunto de asertos | Roles y JWT claims de prueba transaccionales con rollback | Aprobado |
| Admin real | 1 cuenta | Membresía y visibilidad bajo rol authenticated simulado | Aprobado |

La ejecución de migración agregó objetos aislados, no modificó el almacenamiento ni datos del entrenamiento. El test real de RLS no prueba autenticación HTTP ni transferencia binaria; desde este entorno la URL pública de Supabase no respondió y no se tiene la contraseña del usuario. Se requiere comprobación de extremo a extremo desde Windows, con script de inicio de sesión y lectura que no imprime tokens. La cuenta y la infraestructura remota ya están preparadas. En las pruebas de código no se compartieron credenciales reales.

## Incidencias y decisiones

- Primera consulta Supabase interrumpida; se retomó y completó migración real tras aclarar el requisito del responsable. Solo el código de pruebas usa SQLite inyectado, no el arranque operativo.
- HTTP local heredaba proxy SOCKS sin dependencia; los clientes de prueba y el adaptador usan conexión explícita sin proxy ambiental. Las 16 comprobaciones locales concluyeron.
- El entorno de desarrollo no tiene acceso HTTP directo al dominio del proyecto (timeout); la verificación real se completó por SQL y queda pendiente el flujo Auth/REST/Storage con credenciales del responsable en su Dell.
- Asesor Auth: protección contra contraseñas filtradas deshabilitada. No modificar ajustes globales sin revisar disponibilidad/plan; no equivale a auditoría de seguridad completa.
- Starlette informó advertencia por deprecación del transporte TestClient; pruebas y servidor local concluyeron sin fallos.

## Entrega y siguiente verificación

Código, pruebas, Swagger, SQL aplicado, adaptador Auth/REST/Storage, inicio PowerShell y script de verificación. La API se ejecuta en Dell, sin GPU ni Docker, con datos reales en Supabase. El archivo `evidencias/supabase_real.json` documenta comprobaciones remotas. Para cierre del flujo real se requiere iniciar el servicio, verificar credenciales y registrar una cámara/evento/evidencia autorizados; no presentar prueba SQL como prueba de transferencia de archivos. El despliegue público queda fuera de este cierre: HTTPS, rate limiting, retención, autorización de imágenes, evaluación con usuarios de distintas sedes y pruebas de carga.
