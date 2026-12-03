# Entrega de Arturo - Fase 2

Detección combinada YOLOE11s PF + especialista YOLO11n y seguimiento ByteTrack.
Entrega local del 30 de noviembre de 2026. Esta rama pertenece a la entrega de
Arturo; no se ha fusionado con main.

- [Informe técnico PDF (7 páginas)](fase2/entrega_fase2/INFORME_FASE_2_ENTREGA.pdf)
- [Informe editable Markdown](fase2/entrega_fase2/INFORME_FASE_2_ENTREGA.md)
- [Código, modelos y pruebas](fase2/)
- [ZIP único de la entrega](SeguridadConVision_FASE2_2026-11-30.zip)

## Ejecutar

Descargar el ZIP, extraerlo y leer LEEME_ENTREGA.txt. En otra PC Windows,
INSTALAR_DEMO.cmd requiere Python 3.11 e Internet y permite elegir CPU o CUDA.
Después ejecutar PROBAR_SEGUIMIENTO.cmd. El instalador no se validó en una
segunda PC. La laptop original ya tiene su entorno preparado.

## Verificación y alcance

65 pruebas automáticas pasaron. La nueva sesión local procesó 1084 cuadros
en 120,52 segundos a 8,99 FPS, con CUDA, fotos y MP4 de 15 segundos verificados.
Se documentan errores y mejoras; estos valores no equivalen a precisión global.
Persisten confusiones y omisiones de objetos y posibles cambios de ID.
Queda pendiente la autorización y prueba de las cámaras USB/EZVIZ de compañeros
por ZeroTier. No se valida detección de armas ni violencia en esta entrega.

La carpeta contiene los dos pesos de la demo y reportes JSON; algunos archivos
están excluidos normalmente por .gitignore y se versionan expresamente para
reproducir esta entrega. Los JSON pueden referenciar fotos y videos conservados
solo en la laptop. No se incluyen .venv, cachés, credenciales ni fotos/videos
personales. Los componentes de terceros conservan sus licencias originales.
El manifiesto dentro de fase2 permite comprobar los hashes de sus archivos.

## Fase 3

La [Fase 3](fase2/INFORME_FASE_3.md) usa el mismo directorio para reutilizar la instalación, el monitor y los pesos de Fase 2. Incluye detección experimental de riesgos sobre archivos, pesos del clasificador de peleas, pruebas y resultados. El ZIP fechado de Fase 2 sigue siendo su entrega histórica.

Para instalar los pesos externos, ejecuta desde la carpeta del proyecto, con el entorno de la demo ya configurado:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dino.txt
.\.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download as d; d('IDEA-Research/grounding-dino-tiny',revision='a2bb814dd30d776dcf7e30523b00659f4f141c71', local_dir='modelos/grounding-dino-tiny',allow_patterns=['*.json','*.txt','model.safetensors']); d('MIT/ast-finetuned-audioset-14-14-0.443',local_dir='modelos/ast-fase3',allow_patterns=['config.json','preprocessor_config.json','model.safetensors'])"
```

Los modelos externos se descargan desde sus autores. El análisis integrado requiere CUDA para Grounding DINO. La [demo de archivos](fase2/backend/analizar_incidente_fase3.py) produce indicios para revisión humana. El [informe](fase2/INFORME_FASE_3.md) detalla la validación pendiente para alertas en vivo.

## Informe técnico consolidado

[PDF con gráficas](informe-tecnico/INFORME_TECNICO.pdf) · [Versión Markdown](informe-tecnico/INFORME_TECNICO.md)
