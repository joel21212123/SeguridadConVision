# Conjunto de evaluacion y siguientes pasos

## Recoleccion nueva disponible

`RECOLECTAR_ENTRENAMIENTO.cmd` abre webcam sin cargar modelos ni usar CUDA.
Teclas: 1 mouse, 2 peine, 3 ventilador, 4 audifonos, 5 celular, 6 control remoto.
S guarda una foto y B activa/pausa captura cada tres segundos. Q o ESC termina.
La captura automatica comienza apagada para que puedas colocar primero el objeto.

Muestra el objeto desde diferentes lados y distancias, con distintos fondos y luz.
No mantengas el objeto inmovil durante la rafaga. Se descartan vistas globalmente
muy similares (diferencia media < 3 en una miniatura gris 64 x 48); es una heuristica,
no garantiza diversidad y puede omitir cambios pequenos. Maximo 60 fotos por sesion
y 20 por clase, intervalo minimo de dos segundos. Esto es un primer lote, no una
cantidad que garantice precision. Captura varias sesiones y ejemplares de cada tipo.

Fotos y manifiesto: `backend/datos/fase_02/recoleccion/<sesion>/`.
Cada foto registra clase objetivo, hash y grupo, pero no se inventan cajas ni se
confirma su contenido automaticamente. Si se olvida cambiar la clase, puede
corregirse durante el etiquetado: la indicacion no se usa como etiqueta real.

`ETIQUETAR_RECOLECCION.cmd` abre la ultima sesion que tenga fotos. Marca TODOS los
objetos visibles de las seis categorias, incluidos los del fondo. Enter confirma
la imagen; E exporta solo las revisadas, conservando su particion y grupo.
Para abrir una sesion concreta usa `backend/etiquetar_objetos.py --manifest RUTA`.

Para validacion, cambia de fondo/condiciones y abre `RECOLECTAR_VALIDACION.cmd`:
crea otra sesion explicitamente separada. No repartas fotos casi iguales de una
misma rafaga entre entrenamiento y validacion. Las primeras 21 fotos de errores
siguen reservadas para evaluacion final.

El ultimo recuento antes de abrir el recolector seguia mostrando 21 referencias
reservadas pendientes de revision. El entrenamiento aun no ha comenzado. Un futuro
ajuste a seis categorias seria un detector especializado: no se asumira que conserva
las 4585 categorias del modelo actual. Mantener ese modelo como referencia y evaluar
como conservar personas y otras clases antes de integrarlo en el sistema general.

Se copiaron las 21 capturas de la sesion 20261023_230525_026c92ba, conservando
las originales, en `backend/datos/fase_02/dataset_objetos/images`.
El manifiesto guarda su sesion, hash SHA-256, estado de revision y cajas.
Las cuatro clases de esta evaluacion son mouse, peine, ventilador y audifonos de
diadema. No pretende medir el resto de las 4585 categorias.

## Borradores y revision

Hay 11 cajas provisionales en cuatro imagenes, trazadas por inspeccion del
asistente de los originales. No se consideran referencias verificadas por el
usuario ni etiquetas de entrenamiento. Las otras imagenes necesitan anotacion.

Abre `ETIQUETAR_OBJETOS.cmd`:

- 1: mouse; 2: peine; 3: ventilador; 4: audifonos de diadema.
- Arrastra con el boton izquierdo para dibujar una caja alrededor del objeto
  completo visible. Click derecho dentro de una caja la elimina; U quita la ultima.
- Antes de confirmar, revisa todos los objetos visibles de estas cuatro clases,
  incluidos los que no tenian una caja del detector. Una imagen sin cajas solo
  es negativa si ninguno de esos cuatro objetos aparece.
- Enter confirma esa imagen y pasa a la siguiente. N/P navega sin confirmar.
- E exporta solo las imagenes confirmadas con cajas YOLO normalizadas y su lista
  de clases. Q sale guardando borradores y estados.

El editor abre fotografias locales: no carga el modelo, no usa webcam ni GPU.
Las exportaciones se versionan para no mezclar etiquetas antiguas con correcciones.
Todas pertenecen a evaluacion reservada; no se crea un comando de entrenamiento
con estas mismas fotografias.

## Comparacion ejecutada

Ambos modelos preentrenados procesaron las mismas 21 imagenes, uno despues del
otro en CUDA, conf 0.40, entrada 640 y tres llamadas de calentamiento.
Informe: `backend/datos/fase_02/comparacion_etiquetada/20261023_231715/comparacion.json`.
La carpeta incluye las predicciones dibujadas sobre las cuatro imagenes de referencia.

| Referencia parcial | YOLOE-11s | YOLOE-11m |
|---|---|---|
| Mouse, vista superior | swim cap | iphone |
| Mouse, parte inferior | iphone | iphone |
| Peine | sun hat | sword, con cajas duplicadas |
| Ventilador, primera imagen | Sin caja coincidente | floor fan correcto |
| Ventilador, tres imagenes restantes | Una omision y dos chair | Dos omisiones y un feeding chair |
| Audifonos, cuatro imagenes | Sin caja coincidente | Tres omisiones y una caja wig |

El criterio comprueba IoU >= 0.5 y la clase esperada, acepta sinonimos explicitos
de ventilador y conserva cajas incompatibles aunque exista una caja correcta.
No se contaron cajas de personas o lentes como aciertos de las clases evaluadas.
Mediana de llamada: 19.20 ms para el pequeno y 33.72 ms para el mediano. No son FPS
completos de video. Conteos provisionales de 11 referencias: pequeno, 0 con clase
correcta presente; mediano, 1. No extrapolar esos conteos a la precision general:
se escogieron casos dificiles y las cajas de referencia requieren revision humana.

Para repetir despues de corregir etiquetas, con el entorno del proyecto:

```powershell
$env:YOLO_CONFIG_DIR = Join-Path (Get-Location).Path '.config-yolo'
.\.venv\Scripts\python.exe backend\comparar_capturas.py
```

## Preparacion del entrenamiento

Esta unica sesion queda entera reservada para evaluacion. Recoger otras sesiones
para entrenamiento y validacion, con fondos, objetos, luces y distancias distintos.
No repartir al azar cuadros casi identicos entre entrenamiento y prueba.
Usar ejemplos de distintos celulares, controles, mouse, peines y audifonos, e
incluir las otras categorias que se quieran conservar; no ajustar un detector
general a solo cuatro clases y suponer que preservara las demas automaticamente.

La captura de candidatos actual no produce etiquetas reales ni detecta todas las
omisiones. La recoleccion dirigida de objetos y la revision humana siguen siendo
necesarias. No se lanzo entrenamiento con las 21 capturas ni se sustituyo el modelo.
