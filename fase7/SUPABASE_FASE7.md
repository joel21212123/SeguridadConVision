# Fase 7 — Almacenamiento privado y entrenamiento

Proyecto gratuito: `SeguridadConVision-Entrenamiento`.
Referencia: `zbgdisngsxkanuphmiud`, región `us-east-1`.
Dashboard: https://supabase.com/dashboard/project/zbgdisngsxkanuphmiud

## Qué está configurado

- Bucket **privado** `training-private`.
- Dataset `peleas-v1`: paquete de 86.338.495 bytes dividido en tres partes
  binarias de hasta 32 MiB para respetar el límite gratuito por archivo.
  No son tres ZIP independientes: el cliente reconstruye y verifica el ZIP.
- El manifiesto del dataset también está almacenado en el bucket.
- PostgreSQL: versiones, 300 clips con clase, fuente, partición, hashes y
  metadatos; catálogo de archivos; resultados de ensayos; accesos temporales.
- 212 train, 15 validación, 42 test; 31 clips excluidos por procedencia.
- Las tablas tienen RLS y permisos revocados para `anon` y `authenticated`.
  No se habilitó el acceso público a los videos ni a las tablas.
- Función `training-access`, con autenticación propia mediante tokens aleatorios
  de 256 bits. Cada token está limitado a un dataset, operación y caducidad.
  PostgreSQL guarda sólo su SHA256. La clave de servicio se utiliza únicamente
  dentro de la función, desde el entorno administrado de Supabase.
- Las URLs de descarga firmadas caducan a los diez minutos. La autorización
  inicial para subir fue revocada después de la carga.

Supabase almacena y sirve datos; el modelo se entrena en CPU/GPU de la máquina
o sesión Colab que ejecute el código. No se contrataron recursos de pago.
El límite gratuito de transferencias sigue aplicando: reutilizar la caché evita
descargar 86 MB por cada entrenamiento.

## Preparar acceso de lectura para una PC o Colab

No use la clave `service_role` en notebooks, aplicaciones, GitHub ni chats.
Desde la carpeta `fase7`, genere un token local:

```powershell
python backend/crear_acceso_dataset.py --token-file .env.training-token
```

El programa guarda el secreto localmente y muestra únicamente el SQL con su
hash. Ejecute ese SQL en el editor SQL del proyecto de entrenamiento. Autoriza
una lectura durante 24 horas. El mismo programa muestra cómo revocarla.
El archivo `.env.training-token` ya coincide con `.gitignore`; no lo versione.
Para autorizar otra persona, genere otro token y no comparta el de su equipo.

## Descargar y entrenar localmente

```powershell
python backend/dataset_supabase.py --token-file .env.training-token
python -m pip install -r backend/requirements-videos.txt
python backend/entrenar_peleas_manifiesto.py backend/datos/fase_07/cache/peleas-v1 modelos/candidato_nuevo
```

También puede definir `SCV_TRAINING_TOKEN` como variable de entorno en vez de
usar `--token-file`. `.env.example` es una referencia; el código no carga .env
automáticamente. Evite escribir el token literalmente en un comando que quede
en el historial.

`dataset_supabase.py` verifica el SHA256 de cada parte, del ZIP reconstruido,
del manifiesto y de los 300 videos. Tras extraer, elimina sus partes temporales
y el ZIP duplicado; sólo conserva unos 86 MB de videos y metadatos. Si la caché
está íntegra, las siguientes ejecuciones no necesitan red ni un token vigente.
Un token no impide que alguien con acceso a una copia local conserve esa copia.

## Colab

Abra `ENTRENAR_VIDEOS_SUPABASE.ipynb`. Contiene el código de descarga necesario
para funcionar sin clonar el repositorio privado ni montar Google Drive.
Introduzca el token mediante el campo oculto o el secreto de Colab
`SCV_TRAINING_TOKEN`; no lo añada al código ni guarde salidas con credenciales.
Los videos quedan en el disco temporal de Colab. El notebook permite descargar
el informe final a su equipo para conservarlo al terminar la sesión.

La referencia ligera puede entrenarse con CPU. Es el mismo ensayo experimental
ya documentado; no se presenta como un modelo fiable. No se reemplaza el modelo
del monitor ni se cierra la evaluación de Fase 7. Su integración en Fase 8 debe
esperar un candidato con mejores resultados sobre cámaras y datos separados.

## Seguridad y reproducción

La definición versionada está en `supabase/training_schema.sql`; es para crear
una instalación nueva, no para ejecutarla de nuevo sobre tablas existentes.
Los datos, hashes de tokens activos y claves de servicio no se versionan.
La función y su dependencia fijada se guardan en `supabase/functions/`.
Los cinco avisos informativos "RLS Enabled No Policy" son esperados: estas
tablas están cerradas para acceso directo y sólo las usa la función autenticada.
Referencia del aviso: https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy

Los archivos históricos de Drive se conservan como respaldo. El flujo nuevo de
esta rama utiliza Supabase. Los datos de armas, caídas y sonidos de disparos
necesitarán sus propios conjuntos y evaluaciones; este lote sólo cubre peleas.
