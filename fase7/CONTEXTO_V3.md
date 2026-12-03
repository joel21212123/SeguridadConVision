# Entrenamiento contextual V3 — preparación

**Estado:** código y validador implementados; no existe un peso contextual entrenado ni una nueva métrica de precisión. Se necesita un conjunto de ventanas anotadas y autorizado, con anotación del evento visible, no de identidad ni intención.

## Clases de la escena

- `transito_normal`: peatones o vehículos circulando sin la acción objetivo anotada.
- `entrada_normal`: ingreso observado a un acceso sin la acción de fuerza anotada.
- `interaccion_fisica`: intervención o interacción corporal anotada, sin atribuir roles policiales ni delictivos.
- `agresion`: agresión visible anotada.
- `acceso_forzado_anotado`: acción de fuerza en un acceso, etiquetada por revisión humana.
- `asalto_anotado`: episodio de asalto documentado en el segmento; no se infiere la identidad de las personas.
- `otra_actividad`: negativos difíciles (juegos, discusiones, entrada con llave, mantenimiento, aglomeración).

UCF-Crime de UCF contiene 1900 grabaciones largas y categorías como Arrest, Assault, Burglary, Fighting, Robbery y actividades normales. Sus etiquetas de entrenamiento son débiles a nivel de video, **no** anotaciones exactas de cada ventana. Confirmar permiso, términos de uso y tratamiento de material sensible antes de descargar, anotar o almacenar; no usar videos privados sin autorización. Fuente: [UCF CRCV, Real-world Anomaly Detection in Surveillance Videos](https://www.crcv.ucf.edu/projects/real-world/).

## Preparar datos

Guardar los videos autorizados dentro de una carpeta privada. Completar `contexto_manifest_plantilla.csv` con columnas `ruta,fuente,particion,clase,inicio_s,fin_s`. La ruta es relativa a esa carpeta; fuente identifica la grabación/escena original y no se comparte entre train, val y test. Anotar solo intervalos con acción verificable, entre 2 y 8 s (preferir 6 s), con al menos 16 cuadros únicos. No asignar la categoría de una grabación larga a todos sus cuadros.

El mínimo técnico del validador son 5/2/2 ventanas por clase para train/val/test y fuentes independientes por partición. Esto **no** es suficiente para demostrar precisión; buscar decenas o centenares de ejemplos variados por clase, nuevos lugares, iluminación y cámaras, negativos difíciles, y prueba externa independiente. Mantener grupos de la misma grabación/escena juntos. No versionar videos ni identificadores sensibles.

## Ejecutar en Colab

Abrir [ENTRENAR_CONTEXTO_COLAB.ipynb](ENTRENAR_CONTEXTO_COLAB.ipynb). Montar Drive, copiar el script `backend/entrenar_contexto.py` de esta rama al entorno Colab y configurar las rutas privadas del manifiesto y videos. Primero validar; luego entrenar con GPU si está disponible. No reinstalar PyTorch si ya funciona.

El entrenador reutiliza R3D-18 Kinetics400 V1 congelado y ajusta una cabeza multiclase. Normaliza solo train; selecciona época mediante macro-F1 en val, y abre test después de congelar la selección. Reporta precisión global de clasificación (accuracy), F1 por clase y macro-F1, matriz de confusión, cobertura y abstenciones en umbral fijo .65. No se presenta como probabilidad calibrada ni detector de delitos.

Salida privada: `candidato_contexto.pt` y `informe_contexto.json` con SHA-256.

## Probar el candidato contextual

Después de entrenar y revisar el informe, copiar el peso al directorio local de datos, conservar SHA-256, y añadir al monitor:

~~~powershell
--contexto-peso "D:\Proyectos\SeguridadConVision-Fase8\fase8\datos\pesos\candidato_contexto.pt" --contexto-sha256 HASH_EXACTO
~~~

Requiere la etapa agresión y sus pesos originales. El candidato contextual reutiliza el mismo vector de 512 rasgos de R3D; se muestra como etiqueta experimental cuando supera el umbral. No reemplaza las señales existentes, no decide culpabilidad ni envía eventos. Mantenerlo desactivado si la prueba independiente no cumple los criterios acordados.
