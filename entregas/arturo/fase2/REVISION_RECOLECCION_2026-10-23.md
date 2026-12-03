# Revision del primer lote de entrenamiento

Sesion: `20261023_232519_c1dc0710`. Inspeccion visual de las cinco fotos originales.
Todas siguen pendientes de etiquetado y revision. La clase objetivo seleccionada
coincide con el objeto que se muestra, pero no demuestra que las cajas existan.

| Clase objetivo | Fotos | Observacion |
|---|---:|---|
| Mouse | 2 | Dos vistas superiores parecidas, parcialmente cubiertas por la mano |
| Peine | 1 | Reconocible; parte de los dientes se superpone al cabello y hay reflejo de luz |
| Audifonos | 1 | Vista frontal en la mano, buena para distinguir la forma de diadema; toca el borde inferior |
| Ventilador | 1 | Vista mas completa que las del fondo, util para etiquetar |
| Celular | 0 | Falta recolectar |
| Control remoto | 0 | Falta recolectar |

Las fotos de mouse y peine tambien muestran audifonos y un ventilador en el fondo.
Al etiquetar, incluir todos los objetos visibles de las seis clases; no solo el
objeto elegido como objetivo de la captura.

## Calidad y variedad

El primer lote sirve para comenzar el etiquetado, no para demostrar un entrenamiento
fiable. Todo se tomo con el mismo fondo y una luz de techo intensa, que produce
reflejos y menor detalle en objetos oscuros. Hay que variar fondo, angulo, distancia,
posicion y luz, y mostrar cada objeto con menor oclusion por la mano cuando sea posible.
Agregar vista inferior y lateral del mouse, ambas caras del celular, parte frontal
y posterior del control, y audifonos de perfil y sobre una mesa.

Un siguiente lote practico es aproximarse a 20 vistas distintas por categoria,
distribuidas en varias sesiones; no es una garantia ni un minimo universal para
entrenar. Incluir otros ejemplares de cada objeto cuando sea posible. Reservar
otra sesion con condiciones distintas para validacion. Las 21 fotos iniciales de
errores permanecen separadas como evaluacion reservada.

No se corrigieron cajas ni se marco ninguna imagen como revisada por el usuario.
No se entreno ningun modelo con estas cinco fotografias.

Hoja de contacto: `backend/datos/fase_02/recoleccion/20261023_232519_c1dc0710/revision_contacto.jpg`.
