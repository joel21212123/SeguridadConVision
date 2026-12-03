# Plan de integración de SeguridadConVision — Fases 6, 7 y siguientes

**Estado:** planificación de la unión; aún no se fusionan ramas. Código actual Fase 6: `Joel/fase6-backend`. Evaluación Fase 7: `Joel/fase7-entrenamiento`. Se mantienen intactos `main`, las ramas de los colaboradores y los datos de entrenamiento.

## Orden de aceptación

| Hito | Evidencia requerida | Situación |
|---|---|---|
| Fase 6: backend real | instalación Windows; login, roles, consultas REST; cámara, evento, evidencia privada y revisión en Supabase | arranque Windows, inicio de sesión y lecturas HTTP reales confirmados; escritura y Storage pendientes |
| Fase 7: entrenamiento y evaluación | código, pesos privados, datasets, informe y contrato experimental | cierre académico documentado; candidatos no autorizados para vigilancia real |
| Unión de código | pruebas existentes de ambas ramas; resolver README raíz conservando ambas contribuciones; manifestos/verificación de integridad | pendiente |
| Fase 8: adaptador y pruebas | vínculo de cámaras, hora UTC, idempotencia, seguridad, fallos, latencia y revisión humana | pendiente |
| Otras fases | inspección de su código, dependencias y contratos de interfaz; coordinación con responsables | por revisar |

## Contrato de unión

1. El monitor/correlador de Fase 7 emite indicios experimentales por cámara; no los presenta como hechos confirmados, no despacha emergencias y conserva la revisión humana. Fuente: [contrato Fase 7](https://github.com/joel21212123/SeguridadConVision/blob/Joel/fase7-entrenamiento/fase7/CONTRATO_INTEGRACION_FASE8.md).
2. El adaptador futuro asigna el identificador técnico de cámara a un UUID autorizado de Fase 6. No usar nombres de persona ni credenciales RTSP como identificadores.
3. Derivar `observed_at` del reloj de captura y de la posición temporal de la señal con zona horaria; rechazar si se desconoce el tiempo de origen. No usar la hora de importación como si fuese la de captura.
4. Generar `source_event_id` estable para cada cámara y evento de origen (persistir el ID para reintentos). Enviar a `POST /api/v1/events` con JWT del operador, nunca service_role.
5. Mapear únicamente tipos soportados por Fase 6. Las coincidencias de Fase 7 pueden producir `posible_incidente_violento` o `posible_caida_en_zona`; conservar `cobertura_insuficiente` como condición observable. El score de una correlación no se inventa: null si no existe score individual válido. Las señales y su procedencia se conservan en la evidencia técnica del adaptador; no se fuerzan campos no soportados por API.
6. Las fotografías solo se transfieren si están autorizadas, en JPEG/PNG y dentro de los límites; SHA256 y control por sede. El estado inicial es pendiente, con decisión de revisión humana registrada. Sin alerta automática de delito, diagnóstico o despacho.

## Procedimiento de Git y documentación

- Antes de unir, revisar commits, árbol, estado y compatibilidad de las ramas; no asumir que las demás fases utilizan las mismas rutas, modelos o esquemas. No modificar ramas ajenas.
- Crear una rama de integración propia cuando los hitos previos estén aprobados; partir de una base acordada y preservar historial de ambos trabajos. Resolver conflictos explícitamente, especialmente el README raíz. Mantener los directorios `fase6/` y `fase7/`, informes, fuentes, manifiestos, código y pruebas.
- Ejecutar las pruebas de ambas fases y las de integración con entradas sintéticas aisladas y luego casos autorizados. No activar pesos experimentales por el hecho de fusionar código. Registrar resultados reales, errores, limitaciones y pasos reproducibles.
- Consolidar los informes de Fase 6 y 7 en una entrega técnica general, conservando anexos y gráficas de Fase 7. Adjuntar referencias de cada fase incorporada y una matriz de cobertura; no anunciar como completa una fase sin evidencia.
- El responsable y los colaboradores revisan la integración antes de decidir si se fusiona con main; cualquier despliegue público requiere criterios de seguridad, privacidad, rendimiento y evaluación independiente.

## Datos y equipo

El backend de Fase 6 puede ejecutarse en la Dell desde `D:\Proyectos\SeguridadConVision-Fase6\fase6`. Retiene los datos operacionales en Supabase; los datasets y pesos de Fase 7 permanecen separados (Storage privado/carpeta de entrenamiento). Colab permite cómputo de IA cuando haga falta. La capacidad local para múltiples cámaras y modelos deberá medirse, no suponerse. Mantener secretos y datos sensibles fuera de Git y de los informes compartidos.
