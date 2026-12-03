# Revision del contrato de integracion

Referencia: rama Joel/fase6-backend, fase6/README.md.

## Coincidencias

- Identificadores UUID de camara.
- Identificador de origen del evento.
- Fecha con zona horaria.
- Control de duplicados.
- Estados pendiente, revisado y descartado.
- Limite declarado de evidencia de 2 MiB.

## Diferencias pendientes

- SQLite local frente a PostgreSQL/Supabase.
- Nombres y formatos de campos diferentes.
- Autenticacion y autorizacion de usuarios.
- Versionado de revisiones.
- Validacion del contenido binario de evidencias.
- Auditoria asociada a usuarios autenticados.

## Conclusion

Existe compatibilidad conceptual parcial.
El prototipo utiliza exclusivamente eventos ficticios.
No se realizaron solicitudes al servidor real.
La integracion efectiva requiere acuerdo con el equipo.
