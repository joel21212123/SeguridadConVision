# Fase 3 — Revisión de riesgos y resultados

## Uso

- Ejecutar PROBAR_FASE3.cmd en Windows para abrir la webcam con deteccion combinada y ByteTrack.
- R guarda un incidente marcado por el operador. S guarda una foto, V inicia o detiene un clip y Q cierra.
- Para un archivo, ejecutar desde la raiz del proyecto:

```powershell
.\.venv\Scripts\python.exe backend/monitor_fase2.py --source "video.mp4" --nombre prueba_fase3 --revision-riesgos --perfil-especialista modelos/precision_fase2/perfil_evaluado.json
```

Los ejemplos quedan en backend/datos/fase_02/evaluaciones. Cada candidato guarda una imagen original, una anotada y un JSON con fecha, fuente, clase, confianza, caja, ID temporal y estado pendiente de revision humana. Las marcas del operador registran el origen manual. V guarda los clips de forma independiente.

## Validacion del 01/12/2026

- Pasaron las 65 pruebas de regresion existentes. Una prueba directa adicional comprobo tres observaciones consecutivas, interrupcion de la racha, ausencia de duplicados mientras el indicio siga visible y rechazo de una etiqueta cotidiana.
- Sesion 20261201_222637_53700e3f: 87 cuadros sobre un video local ya disponible, CUDA y captura inicial. El video no contiene armas y no valida deteccion positiva ni la tecla R.
- YOLOE con el especialista: cero de dos positivos reconocidos como indicios en las dos fotos publicas disponibles. La pistola dio stop light y el cuchillo manatee. Resultados en fase3_positivos_yoloe.json bajo backend/datos/fase_02.
- Grounding DINO experimental: otros cero de dos positivos reconocidos y cero indicios en 26 capturas negativas. Mediana 382,03 ms por imagen. Confundio la pistola con mouse o control y omitio el cuchillo. Informe en backend/datos/fase_02/grounding_dino/20261201_222717/informe.json. La procedencia y licencias de las dos referencias se registran en PRUEBA_GROUNDING_DINO_ARMAS.md.

## Estado

El flujo de revision local implementa persistencia por ID, evidencia y marcas manuales. La prueba de dos fotos es diagnostica. Su resultado impide promover cualquiera de los dos detectores a una alerta operativa. La persistencia de una etiqueta incorrecta tampoco la corrige.

Quedan pendientes datos anotados y un conjunto de prueba independiente, un detector que supere esa prueba, y la evaluacion por separado de agresiones en video y sonidos de disparos con audio. Las pruebas de las camaras remotas siguen pendientes de coordinacion.

## Ensayo adicional con consultas separadas

Se añadió el perfil separado y la opción --imagen para evaluar imágenes propias.
En las dos referencias aparecieron las clases esperadas, pero también clases
incorrectas cruzadas. Hubo indicios en 17 de 26 imágenes negativas y el tiempo
mediano fue 747,27 ms por imagen. Estas capturas no constituyen una muestra
independiente. El perfil queda disponible para análisis de archivos.

Comando de reproducción desde la raíz de SeguridadConVision:
`.\.venv\Scripts\python.exe backend/probar_dino_archivos.py --perfil separado --imagen "foto.jpg"`

Informe del ensayo: backend/datos/fase_02/grounding_dino/20261201_223037/informe.json.

## Análisis local de video

El analizador experimental lee archivos de video, toma una muestra por segundo
por defecto y guarda las marcas de tiempo, cajas y fotos de los candidatos.
Para ejecutarlo desde la raiz:

```powershell
.\.venv\Scripts\python.exe backend/analizar_video_fase3.py "video.mp4" --intervalo 1
```

Requiere CUDA y los pesos locales de Grounding DINO. Los resultados quedan en
backend/datos/fase_02/fase3_video. El muestreo puede omitir objetos visibles
durante un intervalo breve. Los candidatos requieren revision humana.

Para entrenar y medir deteccion de peleas con etiquetas temporales, la fuente
documentada es NTU CCTV-Fights (https://rose1.ntu.edu.sg/dataset/cctvFights/).
El acceso requiere aprobacion academica. La evidencia actual corresponde a
objetos visibles. El clasificador de agresiones y el detector acustico siguen
pendientes de entrenamiento y validacion con datos etiquetados.

## Clasificadores adicionales y demo integrada

El comando siguiente analiza el clip para posibles armas visibles y peleas,
y procesa opcionalmente su pista WAV PCM16 a 16 kHz. La pista se entrega como
archivo separado. Los tres resultados quedan enlazados en un informe local.

```powershell
.\.venv\Scripts\python.exe backend/analizar_incidente_fase3.py "video.mp4" --wav "audio.wav" --salida "resultado_fase3"
```

- Peleas: modelo lineal sobre flujo óptico para los primeros seis segundos.
  Se entrenó con 228 clips del repositorio de los autores (revisión
  ff83b7c521e5ca4eb67a212cc42dbc54f39d6290). Evaluación sobre 42 clips de
  fuentes distintas: 17 VP, 12 VN, 5 FP y 8 FN. Se omitieron 30 clips sin
  fuente identificada. Pesos y métricas en modelos/peleas-fase3/informe.json.
  Fuente: https://github.com/seymanurakti/fight-detection-surv-dataset
- Audio: AST del MIT con pesos locales en modelos/ast-fase3 y ventanas de
  cinco segundos. Se verificó inferencia CUDA sobre seis segundos de silencio,
  sin candidatos en dos ventanas. Pendiente medir positivos y ruidos parecidos.
  Fuente: https://huggingface.co/MIT/ast-finetuned-audioset-14-14-0.443
- Armas visibles: se conserva Grounding DINO experimental, con los falsos
  positivos descritos arriba.

El flujo integrado trabaja sobre archivos. Los puntajes son indicios para revisión
humana. La validación en cámaras y la calibración con datos independientes de
armas y audio siguen abiertas.

## Últimas comprobaciones de cierre

- El clasificador de peleas ahora recorre todo el archivo en ventanas de seis
  segundos. Un video de 30 segundos produjo cinco ventanas y ningún indicio;
  fi016.mp4, positivo del grupo de prueba, obtuvo 0,777.
- AST detectó un positivo público C3GD de un segundo con puntuación 0,6014
  sobre el umbral 0,5. Se remuestreó de 48 a 16 kHz para el análisis.
  Informe: backend/datos/fase_02/fase3_audio_positivo_informe.json.
  Fuente: https://github.com/Stonewall-Defense/C3GD
- Webcam con el monitor y la revisión habilitada: 157 cuadros, 7 FPS, CUDA.
  Sesión 20261201_224031_a7c4973e. El verificador comprobó la foto y
  decodificó el MP4. Esta prueba valida el monitor y las evidencias, no la
  clasificación positiva en vivo de los tres riesgos.

La demo de archivos se puede usar como entrada de la fase siguiente. El cierre
de detección fiable en vivo sigue abierto: quedan falsos positivos de armas,
evaluación acústica con grabaciones variadas y una prueba con positivos y
negativos en las cámaras objetivo.
