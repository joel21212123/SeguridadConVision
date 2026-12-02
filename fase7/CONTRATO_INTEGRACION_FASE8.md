# Contrato experimental para Fase 8 — SeguridadConVision

Este contrato permite a los colaboradores conectar una interfaz de revisión humana con señales experimentales, sin modificar el monitor actual ni confundir el cierre académico de entrenamiento con certificación de seguridad. No se activa automáticamente ninguna alerta real, despacho, alarma médica o determinación de delito.

## Entradas del correlador

Flujo JSONL ordenado por cámara y tiempo (segundos del mismo reloj de video/audio). Una señal ya superó el umbral previamente fijado de su módulo. Campos: `camera` (identificador técnico de cámara, no persona), `kind`, `t`, `model`, `score` (0–1 o null). No interpretar scores de distintos modelos como probabilidades comparables.

Tipos permitidos: `arma_visible`, `sonido_compatible_disparo`, `agresion_visible`, `caida_visible`, `zona_configurada`, `cobertura_insuficiente`.

Ejemplo ejecutable (entradas simuladas, no detecciones reales):

```bash
python fase7/backend/ejecutar_correlacion.py  fase7/evidencias_fase7/correlacion_escenario_sintetico.jsonl eventos_revision.jsonl
```

## Salida

Cada fila contiene `camera`, `t`, `tipo`, `mensaje`, `señales` y `estado=experimental_revision_humana`, `revision_humana=true`, `dispatch_automatico=false`. Coincidencias de al menos dos señales violentas en la misma cámara dentro de 5 s producen `posible_incidente_violento`; caída y zona producen `posible_caida_en_zona`. Supresión de repetición de 10 s por cámara/tipo. No se suman scores, no se confirma robo ni intención, no se infiere edad o identidad. La falta de cobertura no debe mostrarse como estado seguro. En Fase 8 se integrará solo como entorno demostrativo hasta pruebas operativas autorizadas.

## Estado de candidatos disponibles

| Módulo | Artefacto privado / método | Estado para producción |
|---|---|---|
| Agresión | R3D-18 v1/v2 | Experimental: V2 pierde recall histórico. |
| Arma | YOLO26n / UCLM, test 57,81 % recall por cuadro en muestra | Rechazado para integración real; grabaciones completas: 10/10 negativas con alarma; 9/10 con persistencia. |
| Audio | SESA regresión logística, umbral 0,60 | Experimental: 19/21 positivos, 5/84 negativos con alarma por ventanas, falta exposición real. |
| Caída | CAUCAFall V2 YOLO26n-pose + regresión logística, umbral 0,90 | Experimental: por ventanas 9/10 positivos y 2/10 FP; GMDCSA 26/32 positivos y 5/32 FP. |
| Zona | Polígonos manuales y permanencia | Pruebas funcionales; calibración por cámara y escenario pendiente. |
| Asalto / violencia asociada a robo | correlación de señales, sin clasificador específico de robo | Solo revisión; requiere datos anotados de evento real o actuado, evaluación independiente y autorización. |
| Emergencia médica | caída/desplome visible | No diagnostica infarto ni lesión. |
| Accidentes infantiles | zona configurada + señales de caída | No reconoce edad; requiere evaluación específica autorizada. |

## Límites y tareas de Fase 8

- Adaptar las fuentes de cámara, seguimiento efímero, reloj común, fallos de entrada y latencia; no usar resultados por clip como estimación del tiempo real.
- Guardar eventos, no grabaciones privadas innecesarias; control de acceso, retención, autorización y revisión humana.
- Probar actividad normal prolongada (horas, nuevos lugares e iluminación), simulaciones seguras, falsos positivos y omisiones por evento; establecer criterios de aceptación antes de evaluar un corpus nuevo.
- Mantener modo experimental por defecto y separar pruebas de producción. No fusionar automáticamente la rama con main.

## Decisión de cierre de la Fase 7

La evaluación de 215 archivos finalizó y fue verificada. El contrato sirve para una demostración experimental con revisión humana. No se integra automáticamente ningún candidato ni se implementa detección específica de asalto, diagnóstico médico o edad infantil. Ver [informe final](INFORME_TECNICO_FASE7.md#23-resultados-finales-y-decisión-de-cierre-02122026).
