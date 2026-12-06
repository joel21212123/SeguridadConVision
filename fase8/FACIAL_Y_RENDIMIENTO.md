# Ampliación de Fase 8: detección rápida y verificación facial voluntaria

**Actualización:** 5 de diciembre de 2026. **Estado:** implementación y pruebas de lógica; validación física y calibración biométrica pendientes.

## Propósito y alcance

El monitor general sigue detectando personas y vehículos con YOLO26 y asigna IDs temporales sin vínculo con identidad. Se agrega un perfil de baja latencia y una sesión opcional de detección de rostros anónima. La verificación facial (reconocimiento uno a uno) se ejecuta aparte: una persona adulta voluntaria elige su propio alias y presenta una foto o utiliza una webcam local, sin comparación con otras identidades. No se perfila a transeúntes, no se busca a personas por rostro, no se atribuye culpabilidad, ni se automatizan decisiones de acceso o actuación policial.

## Perfil rápido y medición

| Perfil y dispositivo | Tamaño YOLO | Límite objetos (FPS) | Objetivo visor (FPS) | Intervalo temporal (s) |
|---|---:|---:|---:|---:|
| Ligero CPU | 320 | 1,5 | 14 | 8 |
| Rápido CPU | 320 | 4 | 20 | 8 |
| Equilibrado | 416 | 3 | 20 | 6 |
| Rápido CUDA | 416 | 8 | 26 | 6 |
| Potente | 640 | 5 | 24 | 6 |

Son **objetivos y límites**, no FPS medidos. El video en directo usa el último cuadro disponible; los trabajadores de YOLO, candidatos temporales y armas reciben colas de un elemento. El modo rápido descarta objetos si al iniciar o finalizar el cálculo su cuadro tiene más de 1,5 s desde recepción; los otros perfiles usan 3 s. Se conserva el tamaño, la frecuencia temporal y el umbral del candidato; la respuesta temporal exige una ventana de varios segundos. No es correcto convertir el FPS del visor en FPS de IA ni deducir la latencia total de cámara a alerta a partir del tiempo de inferencia.

El encabezado de PC y el visor móvil muestran FPS de video e IA, tiempo de inferencia YOLO (ms) y recepción a resultado (s). Si el análisis vence, desaparece la medición asociada. La última medida es local desde recepción, no desde exposición del sensor.

### Arranque en Windows

Desde la raíz de la copia de `main` en D:, con `$py` apuntando al entorno de visión preparado:

~~~powershell
git pull --ff-only
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil rapido --duracion 180
~~~

Para cámara IP, conservar el mecanismo `--source-env SCV_CAMARA_URL` de la guía general. Tras verificar fluidez, ejecutar con etapas `caidas agresion armas` y revisar por separado señales de audio. Si la Dell no alcanza, elegir `--perfil ligero`. El modo rápido sacrifica cobertura cuando el equipo no termina la inferencia a tiempo; no promete mayor exactitud ni una alerta inmediata. En escenas distantes comparar tamaño 320, 416 y 640 sin alterar umbrales a ciegas.

## Subsistema facial

Se utilizan pesos preentrenados YuNet (localización) y SFace (vector de 128 dimensiones) del repositorio OpenCV Zoo, ejecutados por OpenCV DNN. Referencia técnica: [tutorial oficial de detección y reconocimiento facial](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html), [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) y [SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface). Las versiones se congelan por SHA-256 en `facial.py`; es necesario descargar y verificar los ONNX antes de ejecutar. No se han reentrenado ni evaluado sobre poblaciones o cámaras del proyecto. Las licencias y requisitos de las fuentes deben respetarse.

1. Para contar rostros, se recorta la región de interés (ROI) de una cámara privada autorizada, se reduce el lado mayor a 640 y se evalúa YuNet con confianza mínima 0,85. Solo se devuelve la cantidad (o falta de cobertura). No se calculan embeddings durante ese conteo.
2. Para verificar, se exige exactamente un rostro, caja completa de al menos 80 píxeles por lado en la imagen de trabajo y nitidez mínima (varianza Laplaciana 35). Se alinean puntos faciales, extrae y normaliza el vector. Los criterios de calidad son provisionales.
3. Se registran de 3 a 8 fotos distintas de una persona que consiente. Se exige similitud coseno entre referencias de al menos 0,50. Se rechazan duplicados exactos, referencias incompatibles o alias ya existentes.
4. El usuario elige un alias antes de presentar la muestra. Se calcula la mediana de similitud coseno respecto a las referencias de ese alias. El umbral provisional es 0,50. No se computa similitud contra otros perfiles. El resultado es solo "coincidencia candidata" o "sin coincidencia suficiente"; no verifica identidad legal o presencia real, y no cuenta con detección anti-suplantación.
5. Los perfiles permanecen cifrados mediante AES-256-GCM con clave derivada por scrypt (N=32768, r=8, p=1), sal de 16 bytes y nonce de 12 bytes nuevos en cada guardado. Se usa reemplazo atómico y autenticación del cifrado. La frase secreta se solicita sin eco; el mínimo es 12 caracteres. Debe usarse una frase única y fuerte. La bóveda no se incluye en Git, Supabase, alertas, registros, ni móvil. Las imágenes originales de enrolamiento permanecen donde el participante las proporcionó: gestionar su eliminación y acceso por separado. Revocar borra la referencia activa, no garantiza destrucción forense de copias o respaldos.
6. El modo de conteo se ejecuta en trabajador independiente, máximo una solicitud por segundo, y descarta resultados de fuente distinta o con antigüedad mayor de 2,5 s. Está desactivado de fábrica; se bloquean clips de archivo, registro API, evidencias, resultados a disco y visor móvil cuando se habilita. Confirmar consentimiento de todas las personas y no usar cámaras públicas.

### Instalación del subsistema

~~~powershell
& $py -m pip install -r .\fase8\requirements-facial.txt
& $py -m fase8.facial descargar
~~~

### Conteo facial anónimo en vivo

Solo en una zona privada de prueba con adultos que hayan consentido; no ejecutar en la cámara de calle o una cámara compartida con personas no informadas. No se muestran nombres ni se guardan recortes.

~~~powershell
& $py .\fase8\monitor_integral.py --source 0 --solo-objetos --perfil rapido --facial --zona-facial "0.20,0.10,0.80,0.90" --consentimiento-facial --duracion 180
~~~

### Registro y verificación voluntarios

Preparar tres fotografías diferentes tomadas por el propio colaborador, con autorización, buena iluminación, sin terceros; mantenerlas fuera del repositorio. Cambiar la ruta de ejemplo por la ubicación real y usar un alias seudónimo.

~~~powershell
& $py -m fase8.facial registrar voluntario_1 D:\SCV-privado\foto1.jpg D:\SCV-privado\foto2.jpg D:\SCV-privado\foto3.jpg
& $py -m fase8.facial verificar-camara voluntario_1 --source 0
& $py -m fase8.facial verificar voluntario_1 D:\SCV-privado\prueba.jpg
& $py -m fase8.facial listar
& $py -m fase8.facial revocar voluntario_1
~~~

La webcam de verificación se abre durante un máximo de 30 s; la persona decide el momento con Espacio, o cancela con Q/Esc. No se almacena el cuadro capturado. La verificación no es simultánea con otra sesión que ya utiliza el mismo dispositivo. No compartir bóveda ni frase, y limitar el acceso al equipo mediante la cuenta del operador.

## Protocolo de validación

Los 12 tests nuevos cubren normalización, mediana, referencias inconsistentes, alias, integridad de pesos, cifrado, error de clave, revocación, autorización explícita, caducidad, recorte y perfiles. La suite de Fase 8 consta de 100 pruebas aprobadas. Las 95 pruebas restantes pertenecen a suites previamente ejecutadas y no se han vuelto a ejecutar en esta ampliación. [Registro de pruebas](pruebas_facial_rapido.txt).

No hay OpenCV, PyTorch, Flutter, GPU ni cámara física disponibles en el entorno de integración, por lo que no se han ejecutado los ONNX ni compilado el APK. Los hashes se validan al descargar; no se considera verificado el funcionamiento del modelo hasta que se descarguen los pesos y se realice el ensayo.

Para validar el rendimiento, ejecutar 3 sesiones de 120 s por perfil y resolución, con el mismo flujo y objetos conocidos, primero solo YOLO y después todos los candidatos. Registrar por separado FPS reales, edad del cuadro, inferencia, recepción a resultado, consumo CPU/GPU/RAM, pérdidas de señal, objetos omitidos y recuperación. Calcular mediana y percentil 95 de los tiempos; repetir a distinta iluminación. El límite de 1,5 s permite descartar cuadros atrasados, no asegura que habrá análisis disponible. No aumentar el ritmo si hay pérdida sostenida de cobertura.

Para verificar de forma controlada, usar únicamente adultos que consienten y aceptan retirar sus datos; separar referencias y muestras de prueba por sesión. Para cada perfil elegido, incluir ensayos genuinos y no coincidentes de voluntarios informados, con registro mínimo anónimo de acierto/error. Medir tasas de coincidencia falsa y rechazo falso, intervalos de confianza, resultados por iluminación, distancia y oclusiones, y ataques de presentación con consentimiento. No presentar el resultado como mecanismo de seguridad ni exigirlo para acceder. El umbral debe elegirse considerando ambos errores sobre un conjunto de calibración separado; no se reportan tasas inventadas. Retirar referencias al terminar.
