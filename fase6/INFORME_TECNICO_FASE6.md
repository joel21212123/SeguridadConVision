# Seguridad con Visión — Informe técnico Fase 6

**Fecha:** 2 de diciembre de 2026 (Perú).  
**Rama:** Joel/fase6-backend; base main, commit 54becb951985bd2114412f012db0ee587de07b69.  
**Estado:** backend funcional con PostgreSQL y Storage reales instalados en Supabase. **Cierre funcional en la Dell:** Auth/REST/Storage real y flujo de escritura/revisión verificados (7/7).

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
- El entorno de desarrollo no tiene acceso HTTP directo al dominio del proyecto (timeout); la verificación real se completó por SQL y posteriormente se completó el flujo Auth/REST/Storage desde la Dell.
- Asesor Auth: protección contra contraseñas filtradas deshabilitada. No modificar ajustes globales sin revisar disponibilidad/plan; no equivale a auditoría de seguridad completa.
- Starlette informó advertencia por deprecación del transporte TestClient; pruebas y servidor local concluyeron sin fallos.

## Entrega y siguiente verificación

Código, pruebas, Swagger, SQL aplicado, adaptador Auth/REST/Storage, inicio PowerShell y script de verificación. La API se ejecuta en Dell, sin GPU ni Docker, con datos reales en Supabase. El archivo `evidencias/supabase_real.json` documenta comprobaciones remotas. La escritura de cámara técnica/evento/evidencia y la descarga se completaron desde la Dell; la consulta SQL independiente corroboró la existencia del objeto y metadatos. El despliegue público queda fuera de este cierre: HTTPS, rate limiting, retención, autorización de imágenes, evaluación con usuarios de distintas sedes y pruebas de carga.

## Arranque verificado en la Dell (02/12/2026, hora de Perú)

El responsable compartió la salida de PowerShell 5.1: clonación de `Joel/fase6-backend` terminada, instalación de dependencias exitosa dentro de `D:\Proyectos\SeguridadConVision-Fase6\fase6\.venv`, y Uvicorn con `Application startup complete` y escucha local `127.0.0.1:8086`. El aviso de actualización de pip no es un fallo. El entorno virtual está en D:; caché o temporales gestionados por Windows/pip pueden residir en C:. No se registraron credenciales. Esta evidencia confirma arranque del proceso en Windows; la sesión autenticada se confirmó posteriormente (véase el nuevo apartado). Siguiente: ejecutar `scripts/verificar_conexion.py` en otra terminal sin cerrar Uvicorn y registrar el resumen sin tokens. Evidencia: `evidencias/arranque_windows.json`.

## Integración posterior de las fases

Se preparó `PLAN_INTEGRACION.md` para unir Fase 6 y Fase 7 en una rama separada, preservar el historial de ambos trabajos y planificar adaptadores y pruebas de extremo a extremo. La unión depende de validar el flujo Auth/REST/Storage, de no activar detectores experimentales como alertas reales, y de coordinar las demás ramas con sus responsables. No se ha ejecutado ninguna fusión.

## Conexión Auth/REST real verificada (02/12/2026, Perú)

El responsable ejecutó `scripts/verificar_conexion.py` desde la Dell en D:. La salida confirma `Sede: SeguridadConVision | Rol: admin | Cámaras consultadas: 0 | Eventos consultados: 0 | Auditoría consultada: 0` y `CONEXIÓN REAL VERIFICADA. No se crearon registros.` Por tanto se verificaron login, identificación de membresía y consultas autorizadas por HTTP con la cuenta real. No se guardaron correo, contraseña ni JWT en esta evidencia. Véase `evidencias/conexion_windows_real.json`. No prueba creación ni Storage binario todavía.

Se añadió `scripts/verificar_flujo_real.py`, con consentimiento explícito para escribir una cámara técnica, evento de cobertura no operativa identificado como prueba, PNG sintético sin personas, revisión descartada y auditoría. 2 pruebas aisladas nuevas aprobaron flujo, reanudación sin duplicar y rechazo de cámara incompatible. Este test de software no reemplaza el flujo real en la Dell. La prueba real se completó posteriormente (véase cierre).

## Cierre: 7/7 en Windows y Supabase real (02/12/2026, Perú)

El usuario ejecutó el verificador y canceló inicialmente porque escribió `confirmar` en minúsculas; no hubo escrituras. Al introducir `CONFIRMAR` y sus credenciales, pasaron los siete pasos de la prueba. La comprobación adicional SQL del registro identificado por el responsable confirma un evento único, un metadato de imagen PNG de 3.567 bytes con objeto existente en el bucket privado, estado descartado, versión 2 y auditoría `camera_created`, `event_created`, `event_reviewed` y `evidence_reserved`. SHA256: `104bba11fd99485e991847297fcedbd5e9723811ebcb010ad89b877e97653a78`. La descarga de bytes y hash se verificó en el cliente Dell, no solo mediante SQL.

| Comprobación | Resultado |
|---|---|
| Cámara técnica real en DB | OK |
| Evento técnico | OK |
| Idempotencia | OK, un solo evento |
| Storage, subida y descarga | OK, SHA256 coincide |
| Acceso sin autenticación | OK, bloqueado |
| Revisión y control de versión | OK, descartado v2 |
| Auditoría | OK, cuatro acciones |

Evidencias conservadas en `evidencias/flujo_windows_real.json`. La prueba no representa uso de IA ni vigilancia real. Se verificó el backend en entorno local con la base remota real; todavía no es despliegue público ni prueba de carga o de todos los roles vía HTTP. Los dos datasets de entrenamiento permanecen en el proyecto y las ramas de colaboradores no se alteraron. Estado: cierre funcional Fase 6 dentro del alcance aprobado; integración posterior de Fase 7 en rama propia, sin activar modelos no validados.
