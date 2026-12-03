# Informe técnico — Fase 8, primera integración general

**Fecha:** 3 de diciembre de 2026. **Estado:** código reunido y comprobaciones aisladas aprobadas; prueba física en Windows pendiente.

## Trazabilidad

La rama de integración general, consolidada en `main`, conserva los árboles originales de Fase 1 documental, entregas Arturo y Gabriel, Fase 6, Fase 7 y preintegración previa. Utiliza los commits base `e3cd289`, `734010c` (Gabriel, descendiente de Arturo `fcc18c7`), `addccf0` (6–7) y `f6b374f` (main). No altera las ramas originales. El script base de detección se actualizó en la integración para seleccionar YOLO26 por defecto y ajustar el visor. La consolidación en `main` conserva ambas líneas de historia y actualiza únicamente la documentación de arranque y su manifiesto respecto al código integrado.

Gabriel reportó 25 pruebas propias y 17 originales seleccionadas: 42/42, integridad de 149/149 archivos. Su código de Fase 4 audita etiquetas ficticias y Fase 5 usa SQLite de demostración. No es seguimiento visual autónomo ni detección operativa; no se importa `evento_demo`.

## Flujo preparado

- Captura/recuperación de señal mediante código `FuenteReciente` de Arturo, con fallback de webcam Windows. El visor escala preservando relación de aspecto.
- YOLO26n preentrenado y seguimiento ByteTrack de Arturo. Regla experimental funcional por ID temporal para cruce de zona configurada, sin reconocimiento facial. El registro requiere UUID de cámara y fuente en vivo, no simula tiempo de grabación.
- `monitor_integral.py`: video, candidatos congelados de caída, agresión y arma, detección y zona, audio opcional de micrófono autorizado. Indicadores con scores/umbral, ventana temporal y estado de cobertura o resultado obsoleto. Colas acotadas; sin alarmas operativas, sin envío de IA y sin atribuir delitos.
- Paquete privado de cuatro pesos originales (CAUCAFall V2, R3D-18 V1, audio SESA, arma UCLM) recuperado de Drive y verificado con SHA-256 contra los hashes publicados de Fase 7. Sin credenciales, ni datasets, ni pesos privados en Git.
- `evaluar_clip_experimental.py`: diagnóstico offline reutilizando funciones del entrenamiento; no modifica pesos.
- `puente_api.py`: sólo prevalidación por defecto; envío manual con Auth, confirmación, verificación de cámara/sede y control de reintentos, evidencias opcionales, consulta y revisión. Rechaza tipos de demo y experimentales. El etiquetado local de procedencia no constituye prueba criptográfica de captura auténtica.

## Verificaciones seleccionadas

| Grupo | Pruebas aprobadas | Entorno |
|---|---:|---|
| Fase 6 | 58/58 | Python 3.12, API con repositorio local y tests de adaptación |
| Fase 7, correlación | 12/12 | Python 3.12, pruebas de reglas |
| Fases 4–5, Gabriel | 25/25 | Python 3.12, simulaciones locales |
| Fase 8 | 33/33 | 8 anteriores y 25 nuevas, lógica de zona, sesión, validación, visor, ventanas y contrato API aislado |
| **Total seleccionado** | **128/128** | Sin cámaras físicas ni escrituras en Supabase |

La prueba de contrato invocó la aplicación real FastAPI con repositorio de prueba temporal; verificó cámara, evento, reintento, JPEG, acceso, revisión y auditoría. No se enviaron registros sintéticos a la nube. Se comprobó compilación de los scripts. Los cuatro logs de unittest se conservan en esta carpeta. Este entorno no contiene OpenCV/PyTorch/Ultralytics ni cámaras físicas; no se ejecutó inferencia de modelos ni la GUI real. La instalación en Windows y compatibilidad conjunta de la versión de ByteTrack deben comprobarse con el equipo.

## Criterios de prueba física

1. Abrir una cámara autorizada; confirmar ventana ampliable, cajas, IDs, FPS y correcto estado al cortar señal.
2. Probar candidatos sobre clips autorizados, incluyendo ejemplos normales, sin actuar agresiones ni caídas peligrosas; distinguir resultado de clasificación de hecho real.
3. Confirmar un cruce de zona real; comprobar que la entrada inicial dentro, pérdida de señal u otro ID no generan cruce ficticio.
4. Revisar JSON local, prevalidar y registrar sólo si el operador autoriza las escrituras reales; verificar rol, evidencia si corresponde y revisión.
5. Medir latencia, falsos positivos y negativos con datos nuevos, almacenamiento, estabilidad y rendimiento; los candidatos IA no se habilitan operativamente sin aceptación y coordinación del equipo.

Consultar [guía de cámaras reales](GUIA_CAMARAS_REALES.md). La aplicación móvil completa, el despliegue y las notificaciones no están finalizados.

## Actualización de rendimiento en vivo

Se separó la presentación del cuadro más reciente del resultado de IA, que se muestra sobre su propio fotograma (miniatura si es otro instante) y con edad. Se limitan los hilos nativos y ambas colas conservan como máximo una tarea pendiente reciente. Los perfiles ligero, equilibrado y potente configuran resolución del detector general, FPS objetivo, intervalos y concurrencia. Ligero alterna candidatos por ventanas nuevas para CPU; equilibrado y potente intentan los tres por ventana, rotan la prioridad y no comienzan trabajo obsoleto. No cambian modelos congelados, umbrales ni requisitos de cobertura. Se puede omitir un evento breve; los modelos no quedan validados para uso operativo.

Pruebas locales nuevas: **12/12** de configuración, cola reciente, fotograma exacto, descarte de datos obsoletos, rotación y cobertura. Se ejecutaron de nuevo **45/45** tests de Fase 8 (33 originales + 12). Total seleccionado acumulado: **140/140** incluyendo los otros grupos ya verificados. [Registro](pruebas_rendimiento.txt). No se midieron FPS físicos ni se ejecutó inferencia en este entorno sin OpenCV/PyTorch/cámara. Medir en el equipo real con los indicadores y consola antes de afirmar mejoras cuantitativas.
