# Validacion local de la Fase 2

## Captura automatica de candidatos

Los accesos `PROBAR_YOLOE_MEDIANO.cmd` y `PROBAR_YOLOE_AMPLIO.cmd` activan la
captura automatica. A la pausa o reactiva; Q/ESC termina. S y F siguen disponibles.
La pantalla muestra ON/OFF/LIMITE y la cantidad de capturas automaticas.

- Se analizan las cajas cada 0.5 segundos, sin ejecutar un segundo modelo.
- Se propone revision si cambia la clase de dos cajas muy solapadas (IoU >= 0.65)
  o si la confianza queda por debajo de 0.55 en dos observaciones consecutivas.
- Esa asociacion espacial no identifica personas u objetos de forma fiable: dos
  objetos que se cruzan pueden generar un candidato. Un cambio de etiqueta no
  demuestra por si solo una equivocacion.
- Maximo una captura automatica cada 15 segundos y 20 por sesion.
- El mismo motivo y clase no se vuelven a guardar antes de 120 segundos.
- Cada caso incluye JPG original, JPG anotado y JSON con predicciones y razones.
  Tipo `candidato_automatico`, estado `pendiente_revision_humana`, sin correccion
  inventada. Las carpetas permanecen en datos/fase_02/evaluaciones/<sesion>/.
- Un error estable con confianza alta puede no ser seleccionado; usa F para
  marcarlo. Un objeto completamente omitido no se descubre con estos criterios.
- Una falla al escribir pausa la captura automatica y avisa; las predicciones
  siguen funcionando. Las capturas ya guardadas no se borran automaticamente.

Para iniciar desde consola: `python backend/probar_yoloe.py --captura-automatica`.
Sin ese argumento comienza en OFF y se puede activar con A.

## Candidato mediano disponible para comparar

`PROBAR_YOLOE_MEDIANO.cmd` abre `yoloe-11m-seg-pf.pt` en la webcam, con 4585
categorias, confianza 0.40, entrada 640 y limite de 15 FPS. Q/ESC termina,
S guarda un ejemplo y F una confusion. El acceso habitual sigue usando el modelo
pequeno; el mediano no lo sustituye hasta evaluar su precision.

Comparacion del 23 de octubre de 2026: 16 imagenes identicas en memoria,
modelos ejecutados uno despues del otro y tres inferencias de calentamiento.
YOLOE-11s: mediana 19.48 ms, p95 22.43 ms, VRAM reservada por PyTorch 266 MB.
YOLOE-11m: mediana 32.83 ms, p95 34.40 ms, VRAM reservada por PyTorch 338 MB.
Ambos en cuda:0. No se guardaron fotos ni se midio precision. Las llamadas no
incluyen captura, dibujo ni espera de FPS. RAM disponible del sistema muy baja:
57.2 MB en una muestra y 330.9 MB en otra; cerrar apps pesadas antes de sesiones
largas. El RSS del proceso secuencial no es una comparacion aislada de RAM entre
modelos, porque el gestor de memoria y Windows pueden retener o paginar memoria.
Informe: backend/datos/fase_02/comparacion_s_m_20261023_225812.json.

Modelo candidato: `yoloe-11s-seg-pf.pt`, vocabulario incorporado de 4585 nombres.
Seleccionado para continuar tras la mejora observada por Arturo. No es una
certificacion de precision ni una implementacion de deteccion de delitos.

## Prueba reproducible

Abre `VALIDAR_DETECCION.cmd` para una sesion de tres minutos. El programa termina
al alcanzar ese tiempo, con Q/ESC o al cerrar la ventana. Para uso sin limite de
tiempo, abre `PROBAR_YOLOE_AMPLIO.cmd`.

- Webcam 0, captura 640 x 480, entrada de IA 640, confianza 0.40.
- Limite de procesamiento: 15 ciclos por segundo. El FPS mostrado es el promedio
  efectivo desde el inicio, incluyendo lectura, inferencia, dibujo y espera.
- S: guarda ejemplo; F: guarda error observado. Ambas teclas guardan original,
  imagen anotada y JSON con cajas, categorias y confianza predichas.
- Las capturas requieren revision humana. Una prediccion no es una etiqueta real.
- No se graba video ni se envian imagenes a un servicio remoto.

Informes por sesion: `backend/datos/fase_02/evaluaciones/<sesion>.json`.
Capturas: `backend/datos/fase_02/evaluaciones/<sesion>/`.

## Protocolo de precision pendiente de ejecutar y revisar

Muestra primero un objeto por vez y luego varios juntos. Para cada caso registra
la etiqueta que realmente corresponde, las predicciones y si falta algun objeto.
No cuentes como acierto una caja situada sobre el objeto con una clase equivocada.
No uses exclusivamente los ejemplos que salieron bien.

| Objeto real | Buena luz, cerca | Buena luz, lejos | Luz tenue | Parcialmente tapado |
|---|---|---|---|---|
| Persona | Pendiente | Pendiente | Pendiente | Pendiente |
| Celular | Pendiente | Pendiente | Pendiente | Pendiente |
| Audifonos | Pendiente | Pendiente | Pendiente | Pendiente |
| Mouse de computadora | Pendiente | Pendiente | Pendiente | Pendiente |
| Control remoto | Pendiente | Pendiente | Pendiente | Pendiente |
| Ventilador | Pendiente | Pendiente | Pendiente | Pendiente |
| Silla | Pendiente | Pendiente | Pendiente | Pendiente |

Incluye escenas sin objetos de interes para contar falsas alarmas y cambia de
fondo. Anota distancia e iluminacion aproximadas para poder repetir la comparacion.
Si despues entrenamos un modelo, reserva sesiones diferentes para evaluarlo.

Las tasas de aciertos, falsas detecciones y omisiones se calcularan solo cuando
existan referencias revisadas. No se deriva precision del porcentaje de confianza.

## Interpretacion del rendimiento

El informe diferencia fin por tiempo, cierre del usuario, interrupcion o error.
Una sesion interrumpida no demuestra estabilidad durante todo el tiempo solicitado.
La mediana y p95 de latencia excluyen los primeros tres cuadros de calentamiento.
La RAM es el RSS del proceso, muestreado cada segundo; tambien se informa el minimo
de RAM disponible del sistema. La VRAM contabilizada por PyTorch no representa todo
el consumo de la GPU. No se mide latencia de red ni precision en esta prueba local.

Una sesion de 90 segundos verifica funcionamiento breve. Antes de dar por cerrada
la estabilidad, repetir una sesion de 15 a 30 minutos y revisar los informes.

## Trabajo que falta para las camaras remotas

Conocer la URL, puerto y protocolo de cada transmisor, instalar y autorizar
ZeroTier, y permitir la IP nueva en las reglas existentes del emisor. No se
modifican firewall ni equipos remotos como parte de esta validacion local.
