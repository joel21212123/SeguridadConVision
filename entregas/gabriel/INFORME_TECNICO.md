# Informe técnico preliminar — Fases 4 y 5

**Fecha:** 3 de diciembre de 2026.
**Repositorio previsto:** `joel21212123/SeguridadConVision`.
**Rama local prevista:** `codex/gabriel-fase4-fase5`, base comunicada `fcc18c7`.

## Objetivo y arquitectura

El aporte comprueba dos aspectos acotados antes de una integración: el análisis de consistencia de registros ficticios de IDs y el ciclo de vida local de eventos de demostración. La solución usa Python, unittest y SQLite de la biblioteca estándar. El evaluador recibe etiquetas ya asignadas; no procesa imágenes. La demo pasa eventos ficticios a un validador parcial y un almacén local, con revisión y registro histórico. No hay llamadas de red ni acciones automáticas.

## Resultados verificados

Se ejecutaron 19 pruebas automatizadas en Linux con Python 3.13.5: 19 aprobadas, 0 fallidas. Véase `resultados/pruebas_cloud.txt`. La demo produjo siete observaciones de dos objetos ficticios, una observación sin ID y un cambio de ID entre observaciones asignadas. No hubo IDs compartidos en esa muestra. Se verificó un alta, rechazo de un reintento idéntico tras reabrir SQLite y descarte con historial de dos estados. Estos resultados son pruebas de lógica y no miden precisión, FPS ni desempeño de detectores.

## Decisiones y límites

Se eligió SQLite y un contrato de ejemplo sin dependencias externas para evitar instalaciones y permitir pruebas inmediatas. La evidencia se limita a metadatos declarados (MIME y tamaño); no se valida ni almacena contenido de archivos. El historial no tiene firma criptográfica ni autenticación. El formato es una aproximación local de campos descritos por el equipo, no una certificación de compatibilidad con el backend. El tipo ficticio no se debe importar en el sistema real. No se ejecutaron las 65 pruebas históricas de Arturo ni se verificaron sus pesos. No hubo acceso al disco D durante la preparación.

## Criterios pendientes

Ejecutar estas pruebas en Windows con Python 3.12, revisar SHA-256 de la entrega original en D, reproducir la base de Arturo con su entorno compatible, acordar el contrato real con Joel y revisar los resultados con el equipo antes de declarar cerradas las fases. El paquete no es una implementación completa de las fases 4 y 5.

## Cierre de la entrega preliminar

- Validacion en Windows: 19 de 19 pruebas aprobadas.
- Validacion en Linux: 19 de 19 pruebas aprobadas.
- Integridad SHA-256: 149 de 149 archivos correctos.
- Archivos faltantes: 0.
- Diferencias de integridad: 0.
- Panel HTML de resultados generado localmente.
- Sin dependencias adicionales para el prototipo.
- Sin modificaciones en las entregas originales.

El aporte permite evaluar registros sinteticos y gestionar
eventos simulados con persistencia y revision humana.

La reproduccion de ByteTrack, la deteccion operativa de
riesgos y la integracion real con el backend siguen pendientes.

## Validacion ampliada de Fase 5

Se incorporaron seis pruebas adicionales sobre revision
humana de eventos ficticios, duplicados, conflictos,
independencia de registros y persistencia.

Resultados acumulados:

- Pruebas propias: 25/25.
- Pruebas originales reproducidas: 17/17.
- Total seleccionado: 42/42.
- Pruebas fallidas: 0.
- Integridad original: 149/149 archivos.

El panel HTML fue actualizado con los nuevos resultados.
El alcance permanece limitado a validaciones controladas
y gestion de eventos simulados.
