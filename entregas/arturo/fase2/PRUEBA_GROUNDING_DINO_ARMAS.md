# Grounding DINO: prueba inicial orientada a armas

Fecha: 23 de octubre de 2026. Objetivo principal del proyecto: localizar posibles
armas de fuego y objetos cortantes visibles, y posteriormente evaluar incidentes
de violencia mediante secuencias de video. Los objetos cotidianos sirven como
negativos dificiles para comprobar falsas alarmas; no sustituyen este objetivo.

## Se puede probar sin poseer armas

Se descargaron dos referencias publicas y se inspeccionaron visualmente:

- Pistola Glock 17, fotografia de Hrd10, version procesada por Nukes4Tots:
  https://commons.wikimedia.org/wiki/File:Glock_17_2nd_Gen.jpg
  La ficha indica dominio publico por declaracion del autor.
- Cuchillo de cocina, fotografia de Andrea Girolami:
  https://commons.wikimedia.org/wiki/File:Kitchenknife.jpg
  Licencia CC BY 3.0: https://creativecommons.org/licenses/by/3.0/

Los originales se conservaron sin modificaciones en
`backend/datos/fase_02/prueba_armas_publicas/`; fuentes.json conserva autor,
pagina, licencia y SHA-256. Las versiones anotadas son derivados redimensionados
con cajas y texto, en carpetas de resultados separadas. Se conserva aqui la
atribucion de Andrea Girolami para sus derivados.

No es necesario utilizar armas reales. La deteccion de un cuchillo de cocina
solo acredita, si acierta, la localizacion de ese objeto: no acredita violencia.
Dos fotos de objetos aislados, posiblemente presentes en datos de preentrenamiento,
no permiten estimar precision de vigilancia, sensibilidad ni falsos negativos reales.

## Modelo y entorno

- Fuente: https://huggingface.co/IDEA-Research/grounding-dino-tiny
- Revision fijada: a2bb814dd30d776dcf7e30523b00659f4f141c71.
- Pesos Safetensors originales; carga exclusivamente local, trust_remote_code=False.
- Transformers 4.57.6, PyTorch 2.11.0+cu128, RTX 3050.
- Inferencia FP32, shortest_edge 640 y longest_edge 960, umbral de caja 0.35 y texto 0.25.
- Se desactivaron extensiones CUDA personalizadas para no requerir compilacion.
- El intento FP16 encontro una incompatibilidad de tipos y se corrigio a FP32.
- La descarga inicial por cache encontro restricciones de enlaces simbolicos de
  Windows; se completo como archivos en modelos/ sin modificar privilegios.
- No se enviaron las fotos privadas a APIs externas. No se entreno ningun modelo.

## Resultados, conservando ambos experimentos

Se ejecutaron 28 imagenes por perfil: dos positivos publicos y 26 capturas locales
sin armas visibles segun la revision visual. La revision de los positivos incluyo
las cajas y etiquetas de las imagenes anotadas.

| Prueba | Pistola publica | Cuchillo publico | Negativos con indicio de arma |
|---|---|---|---:|
| Perfil amplio: personas, objetos cotidianos y armas | Caja sobre pistola, etiqueta ambigua "a remote control a handgun", 0.373 | Sin deteccion | 0 de 26 |
| Perfil centrado en armas y objetos que se les parecen | "a remote control", 0.42 y "a computer mouse", 0.44: incorrecto | Sin deteccion | 0 de 26 |

El perfil amplio encontro audifonos y ventiladores en varias fotos, pero no
resolvio de forma consistente mouse/peine ni supero la prueba inicial de armas.
El segundo perfil no mejoro los positivos. No se redujo el umbral para presentar
un resultado favorable. Cambiar la lista de texto afecto mucho las predicciones.

Rendimiento: mediana de llamada 383.32 ms (amplio) y 369.44 ms (armas), incluyendo
preprocesamiento e inferencia, sin webcam ni dibujo. Pico asignado por PyTorch
aproximado 1.45 GB de VRAM; RAM RSS final aproximada 1.6 GB. En esta configuracion
no alcanza 15 inferencias por segundo. No se extrapola a otras configuraciones.

Informes completos:
- backend/datos/fase_02/grounding_dino/20261023_233622/informe.json
- backend/datos/fase_02/grounding_dino/20261023_233750/informe.json

## Decision y siguiente paso

No sustituir YOLOE por Grounding DINO para armas basandose en esta prueba.
No conectar estas predicciones a alertas automaticas de peligro. La existencia
de una caja con una palabra de arma es solo un indicio, y una etiqueta ambigua
debe conservarse como tal.

Proxima comparacion: detector con pesos entrenados especificamente para armas,
verificando su procedencia y licencia, con mas imagenes publicas de pistolas,
armas largas y cuchillos, incluidos objetos pequenos, parcialmente tapados y
fondos de vigilancia, y negativos como celulares, controles, peines y herramientas.
Mantener muestras distintas de cualquier conjunto utilizado para ajustar el modelo.

Violencia/agresiones y posibles disparos no se validaron en esta prueba. Requieren
datos temporales y, para deteccion acustica de disparos, un flujo de audio. Una
fotografia de un arma o un cuchillo no confirma un incidente violento.

Las 25 pruebas automaticas del proyecto pasan y pip check no encontro conflictos.
Esas pruebas validan codigo, no la precision del detector.

Para repetir la prueba por archivos: PROBAR_ARMAS_EN_ARCHIVOS.cmd.
El script usa el perfil armas; para repetir el amplio, agrega --perfil objetos
a backend/probar_dino_archivos.py. No se usa webcam ni se necesitan objetos reales.
