# Revision de capturas — 23 de octubre de 2026

Sesion revisada: `20261023_230525_026c92ba`.
Se inspeccionaron visualmente 21 imagenes anotadas y sus registros: 20 candidatos
automaticos y un error marcado manualmente. Los originales y sus metadatos no
se modificaron. Esta revision del asistente no sustituye etiquetas verificadas
por el usuario ni constituye una medicion de precision sobre video completo.

## Hallazgos principales

| Objeto o zona visible | Prediccion observada | Evaluacion |
|---|---|---|
| Mouse sostenido en la mano | iphone, 0.50 y 0.67 | Confusion clara en las capturas 8 y 9 |
| Peine azul | sword, 0.74; registro anterior scissors, 0.77 | Confusion clara; dos cajas sword sobre el mismo objeto en la captura 10 |
| Ventilador a la derecha | laundry basket, feeding chair, chair | Confusiones claras en capturas 3, 8, 11, 12 y 20 |
| Ventilador a la derecha | fan, floor fan, mechanical fan | Son nombres compatibles; el cambio por si solo no demuestra un error |
| Armario a la izquierda | cabinet, cabinetry, chiffonier, bathroom cabinet | Inestabilidad de nombre; cabinet es razonable, bathroom cabinet introduce un uso no demostrado por la imagen |
| Cuello y borde de camiseta | neckband | Probable falsa deteccion repetida; no se distingue claramente un accesorio de cuello independiente |
| Cabello y zona de audifonos | wig | La imagen no permite confirmar una peluca; no usar esa prediccion como etiqueta real |
| Audifonos de diadema visibles | Sin etiqueta headphones/headset/earbuds/earphone | Omision repetida en esta seleccion |
| Techo, cortinas, manija del armario | ceiling, curtain, door handle | Ejemplos razonables guardados por confianza baja; no son errores confirmados |
| Escena completa | home interior | Descripcion de escena, no un objeto delimitado; agrega cajas grandes y ruido visual |
| Objeto pequeno sobre el armario | glass bowl | Insuficiente detalle para confirmar; necesita una imagen mas cercana |

En las predicciones guardadas aparece person en 21 imagenes, glasses en 20,
neckband en 11 y wig en 4. No se guardo una etiqueta mouse/computer mouse,
comb/hairbrush ni las etiquetas de audifonos indicadas arriba. Estos conteos son
frecuencias en ejemplos seleccionados, no tasas de acierto ni de omision generales.

La confianza alta no garantiza acierto: peine como sword alcanza 0.735 y el mouse
como iphone alcanza 0.669. Subir globalmente el umbral a 0.55 no resolveria ambos.

## Indice visual

Hojas de contacto en `backend/datos/fase_02/revision_20261023/`.
La numeracion corresponde al orden de captura, incluyendo el ejemplo manual.

| N | Archivo JSON | Motivo seleccionado y resultado de revision |
|---|---|---|
| 1 | 50f01299dc1f | Mueble demasiado especifico; wig no verificable |
| 2 | b3807b9e07ed | floor fan a mechanical fan: variacion compatible |
| 3 | d98e7849c0ec | Ventilador confundido con canasta; cabinet razonable |
| 4 | 2e25bbff34e9 | fan a floor fan compatible; techo razonable |
| 5 | 3b8e616ab99b | Persona correctamente ubicada con confianza baja; wig no verificable |
| 6 | 40432e5d0480 | Mueble inestable; couch sobre zona parcialmente tapada, sin confirmar |
| 7 | 9a5b9b0fb264 | home interior es contexto; neckband probable falsa deteccion |
| 8 | 9e45889dfb06 | Mouse como iphone y ventilador como feeding chair |
| 9 | 2fc70ca5326e | Marcada manualmente: mouse como iphone |
| 10 | e30252b5c8e4 | Peine como sword; curtain de baja confianza razonable |
| 11 | 8a781639987e | Ventilador como chair |
| 12 | 028a363f470e | cabinetry sobre mueble razonable; laundry basket solapada al ventilador |
| 13 | 00002e0d9ada | neckband probable falsa deteccion; glass bowl sin confirmar |
| 14 | be546b94cd22 | Techo y armario razonables; cambio de nombre del mueble |
| 15 | 4b538b184235 | cabinet razonable con confianza baja |
| 16 | 61fcb1bccf4b | floor fan correcto; registro anterior decia laundry basket |
| 17 | 4bdb1fc41a9f | Manija del armario correctamente localizada con confianza baja |
| 18 | 70609ac0ae69 | home interior es contexto; no demuestra fallo de reconocimiento |
| 19 | edf30fefc257 | Armario como bathroom cabinet: especificidad no sustentada |
| 20 | 9a30425d429b | Ventilador como laundry basket; audifonos sin detectar |
| 21 | ae9ed211d5b2 | glass bowl sobre objeto pequeno: no verificable a esta escala |

## Rendimiento y limites

Sesion de 353.81 segundos (5 min 54 s), 5202 cuadros, 14.70 FPS promedio,
sin excepciones, terminada por el usuario. Pico de RAM muestreado: 1585.2 MB.
El limite de 20 capturas automaticas se respeto; el ejemplo manual es adicional.
Hubo 14 motivos de baja confianza y 13 de cambio de etiqueta, porque una captura
puede incluir varios motivos. No son 27 fotos ni 27 errores confirmados.

## Siguiente ajuste propuesto

1. Tratar fan/floor fan/mechanical fan como familia equivalente al seleccionar
   candidatos, conservando las etiquetas originales para auditoria. Esto reduce
   ruido del capturador; no entrena ni mejora el modelo por si solo.
2. No priorizar techo/interior sobre objetos que se estan probando; mantener
   capturas manuales para errores estables de confianza alta y omisiones.
3. Evaluar el modelo pequeno y el mediano sobre estas mismas imagenes, con
   referencias revisadas para mouse, peine, ventilador y audifonos. Todavia no hay
   evidencia local para asegurar que el mediano sea mas preciso.
4. Recolectar diferentes fondos, objetos y luces. Veinte fotos casi del mismo
   escenario no bastan para entrenar y validar un detector general fiable.

No se ocultaron clases, no se reentreno el modelo y no se cambiaron umbrales
durante esta revision.
