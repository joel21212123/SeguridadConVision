-- Esquema exclusivo para Fase 7. No modifica la BD de la aplicación.
create table public.training_datasets (
  id text primary key,
  name text not null,
  source_url text not null,
  source_revision text not null,
  archive_sha256 text not null check (archive_sha256 ~ '^[0-9a-f]{64}$'),
  status text not null default 'staging' check (status in ('staging','ready','retired')),
  summary jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create table public.training_artifacts (
  dataset_id text not null references public.training_datasets(id),
  object_path text primary key,
  byte_size bigint not null check (byte_size > 0 and byte_size <= 50000000),
  sha256 text not null check (sha256 ~ '^[0-9a-f]{64}$'),
  mime_type text not null,
  kind text not null check (kind in ('dataset','manifest','tools','notebook')),
  part_index integer,
  verified_at timestamptz
);
create index training_artifacts_dataset_idx on public.training_artifacts(dataset_id);
create table public.training_clips (
  dataset_id text not null references public.training_datasets(id),
  path text not null,
  label smallint not null check (label in (0,1)),
  source_url text,
  split text not null check (split in ('train','val','test','excluido_sin_fuente')),
  sha256 text not null check (sha256 ~ '^[0-9a-f]{64}$'),
  byte_size bigint not null check (byte_size > 0),
  metadata jsonb not null,
  primary key (dataset_id,path),
  check (source_url is not null or split='excluido_sin_fuente')
);
create index training_clips_split_idx on public.training_clips(dataset_id,split);
create table public.training_runs (
  id uuid primary key default gen_random_uuid(),
  dataset_id text not null references public.training_datasets(id),
  model_name text not null,
  metrics jsonb not null default '{}'::jsonb,
  status text not null check (status in ('experimental','rejected','candidate')),
  created_at timestamptz not null default now()
);
create index training_runs_dataset_idx on public.training_runs(dataset_id);
-- Credenciales de máquina con caducidad, limitadas a un dataset y operación.
-- Sólo se guarda SHA256. Nunca se guarda el token en claro.
create table public.training_access_grants (
  token_sha256 text primary key check (token_sha256 ~ '^[0-9a-f]{64}$'),
  dataset_id text not null references public.training_datasets(id),
  scope text not null check (scope in ('upload','read')),
  expires_at timestamptz not null,
  active boolean not null default true,
  created_at timestamptz not null default now()
);
create index training_access_grants_dataset_idx on public.training_access_grants(dataset_id);
alter table public.training_datasets enable row level security;
alter table public.training_artifacts enable row level security;
alter table public.training_clips enable row level security;
alter table public.training_runs enable row level security;
alter table public.training_access_grants enable row level security;
-- Sin políticas de anon/authenticated: API cerrada; la función autentica
-- tokens limitados y accede por service_role exclusivamente en el servidor.
revoke all on public.training_datasets, public.training_artifacts,
  public.training_clips, public.training_runs, public.training_access_grants
  from anon, authenticated;
grant all on public.training_datasets, public.training_artifacts,
  public.training_clips, public.training_runs, public.training_access_grants
  to service_role;
insert into storage.buckets (id,name,public,file_size_limit,allowed_mime_types)
values ('training-private','training-private',false,50000000,
  array['application/octet-stream','application/json','application/zip','application/x-ipynb+json']);
