-- Fase 6: isolated objects, non-destructive initial installation.
-- Run once in a Supabase project you control. No grants on training objects.
BEGIN;
CREATE SCHEMA scv6_private;
REVOKE ALL ON SCHEMA scv6_private FROM PUBLIC, anon, authenticated;

CREATE TABLE public.scv6_sites (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80)
);
CREATE TABLE public.scv6_memberships (
  site_id uuid NOT NULL REFERENCES public.scv6_sites(id),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  role text NOT NULL CHECK (role IN ('admin','operator','viewer')),
  PRIMARY KEY(site_id,user_id)
);
CREATE INDEX scv6_memberships_user ON public.scv6_memberships(user_id,site_id);
CREATE TABLE public.scv6_cameras (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id uuid NOT NULL REFERENCES public.scv6_sites(id),
  name text NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 80),
  device_code text NOT NULL CHECK (device_code ~ '^[A-Za-z0-9_-]{1,60}$'),
  created_by uuid NOT NULL DEFAULT auth.uid(),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(site_id,device_code), UNIQUE(site_id,id)
);
CREATE TABLE public.scv6_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id uuid NOT NULL,
  camera_id uuid NOT NULL,
  source_event_id text NOT NULL CHECK(source_event_id ~ '^[A-Za-z0-9_.:-]{1,128}$'),
  event_type text NOT NULL CHECK(event_type IN (
    'entrada_a_zona_restringida','agresion_visible','arma_visible','sonido_compatible_disparo',
    'caida_visible','posible_incidente_violento','posible_caida_en_zona','cobertura_insuficiente')),
  observed_at timestamptz NOT NULL CHECK(observed_at >= '2000-01-01' AND observed_at < '2101-01-01'),
  score double precision CHECK(score >= 0 AND score <= 1),
  model_name text CHECK(length(trim(model_name)) BETWEEN 1 AND 80),
  created_by uuid NOT NULL DEFAULT auth.uid(),
  created_at timestamptz NOT NULL DEFAULT now(),
  status text NOT NULL DEFAULT 'pendiente' CHECK(status IN ('pendiente','revisado','descartado')),
  version integer NOT NULL DEFAULT 1 CHECK(version >= 1),
  review_note text CHECK(length(trim(review_note)) BETWEEN 1 AND 500),
  reviewed_by uuid,
  reviewed_at timestamptz,
  FOREIGN KEY(site_id,camera_id) REFERENCES public.scv6_cameras(site_id,id),
  UNIQUE(camera_id,source_event_id), UNIQUE(site_id,id),
  CHECK((status='pendiente' AND review_note IS NULL AND reviewed_by IS NULL AND reviewed_at IS NULL AND version=1)
    OR (status IN ('revisado','descartado') AND review_note IS NOT NULL AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL AND version=2))
);
CREATE INDEX scv6_events_site_time ON public.scv6_events(site_id,observed_at DESC,id DESC);
CREATE INDEX scv6_events_site_status_time ON public.scv6_events(site_id,status,observed_at DESC,id DESC);
CREATE TABLE public.scv6_evidence (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id uuid NOT NULL,
  event_id uuid NOT NULL,
  sha256 text NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
  mime_type text NOT NULL CHECK(mime_type IN ('image/jpeg','image/png')),
  size_bytes integer NOT NULL CHECK(size_bytes BETWEEN 1 AND 2097152),
  object_name text GENERATED ALWAYS AS (event_id::text || '/' || sha256 || CASE mime_type WHEN 'image/jpeg' THEN '.jpg' ELSE '.png' END) STORED,
  created_by uuid NOT NULL DEFAULT auth.uid(),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(site_id,event_id) REFERENCES public.scv6_events(site_id,id),
  UNIQUE(event_id,sha256), UNIQUE(object_name)
);
CREATE INDEX scv6_evidence_events ON public.scv6_evidence(site_id,event_id);
CREATE TABLE public.scv6_audit (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id uuid NOT NULL REFERENCES public.scv6_sites(id),
  actor_id uuid NOT NULL,
  action text NOT NULL CHECK(action IN ('camera_created','event_created','event_reviewed','evidence_reserved')),
  entity_id uuid NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX scv6_audit_site_time ON public.scv6_audit(site_id,created_at DESC,id DESC);

ALTER TABLE public.scv6_sites ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scv6_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scv6_cameras ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scv6_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scv6_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scv6_audit ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.scv6_sites, public.scv6_memberships, public.scv6_cameras,
 public.scv6_events, public.scv6_evidence, public.scv6_audit FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.scv6_sites, public.scv6_memberships, public.scv6_cameras,
 public.scv6_events, public.scv6_evidence, public.scv6_audit TO authenticated;
GRANT INSERT (site_id,name,device_code) ON public.scv6_cameras TO authenticated;
GRANT INSERT (site_id,camera_id,source_event_id,event_type,observed_at,score,model_name) ON public.scv6_events TO authenticated;
GRANT UPDATE (status,review_note) ON public.scv6_events TO authenticated;
GRANT INSERT (site_id,event_id,sha256,mime_type,size_bytes) ON public.scv6_evidence TO authenticated;
-- No app user can alter memberships, impersonate actor, delete evidence, or write audit.
CREATE POLICY scv6_member_self ON public.scv6_memberships FOR SELECT TO authenticated
 USING(user_id=(SELECT auth.uid()) AND COALESCE((SELECT auth.jwt())->>'is_anonymous','false')='false');
CREATE POLICY scv6_site_read ON public.scv6_sites FOR SELECT TO authenticated
 USING(EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_sites.id AND m.user_id=(SELECT auth.uid())));
CREATE POLICY scv6_camera_read ON public.scv6_cameras FOR SELECT TO authenticated
 USING(EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_cameras.site_id AND m.user_id=(SELECT auth.uid())));
CREATE POLICY scv6_camera_insert ON public.scv6_cameras FOR INSERT TO authenticated
 WITH CHECK(created_by=(SELECT auth.uid()) AND EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_cameras.site_id AND m.user_id=(SELECT auth.uid()) AND m.role='admin'));
CREATE POLICY scv6_event_read ON public.scv6_events FOR SELECT TO authenticated
 USING(EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_events.site_id AND m.user_id=(SELECT auth.uid())));
CREATE POLICY scv6_event_insert ON public.scv6_events FOR INSERT TO authenticated
 WITH CHECK(created_by=(SELECT auth.uid()) AND EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_events.site_id AND m.user_id=(SELECT auth.uid()) AND m.role IN ('admin','operator')));
CREATE POLICY scv6_event_review ON public.scv6_events FOR UPDATE TO authenticated
 USING(status='pendiente' AND EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_events.site_id AND m.user_id=(SELECT auth.uid()) AND m.role IN ('admin','operator')))
 WITH CHECK(status IN ('revisado','descartado') AND reviewed_by=(SELECT auth.uid()) AND EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_events.site_id AND m.user_id=(SELECT auth.uid()) AND m.role IN ('admin','operator')));
CREATE POLICY scv6_evidence_read ON public.scv6_evidence FOR SELECT TO authenticated
 USING(EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_evidence.site_id AND m.user_id=(SELECT auth.uid())));
CREATE POLICY scv6_evidence_insert ON public.scv6_evidence FOR INSERT TO authenticated
 WITH CHECK(created_by=(SELECT auth.uid()) AND EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_evidence.site_id AND m.user_id=(SELECT auth.uid()) AND m.role IN ('admin','operator')));
CREATE POLICY scv6_audit_read ON public.scv6_audit FOR SELECT TO authenticated
 USING(EXISTS(SELECT 1 FROM public.scv6_memberships m WHERE m.site_id=scv6_audit.site_id AND m.user_id=(SELECT auth.uid()) AND m.role='admin'));

CREATE FUNCTION scv6_private.review_event() RETURNS trigger
 LANGUAGE plpgsql SECURITY INVOKER SET search_path='' AS $$
BEGIN
 IF auth.uid() IS NULL OR OLD.status <> 'pendiente' OR NEW.status NOT IN ('revisado','descartado')
 OR NEW.review_note IS NULL THEN RAISE EXCEPTION 'Invalid review transition'; END IF;
 NEW.reviewed_by:=auth.uid(); NEW.reviewed_at:=now(); NEW.version:=OLD.version+1;
 RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION scv6_private.review_event() FROM PUBLIC, anon, authenticated;
CREATE TRIGGER scv6_review_before BEFORE UPDATE ON public.scv6_events FOR EACH ROW EXECUTE FUNCTION scv6_private.review_event();
-- Explicitly privileged only for append-only audit; private, non-callable from the Data API.
CREATE FUNCTION scv6_private.write_audit() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path='' AS $$
DECLARE act text; actor uuid:=auth.uid();
BEGIN
 IF actor IS NULL THEN RAISE EXCEPTION 'Authenticated actor required'; END IF;
 IF TG_TABLE_NAME='scv6_cameras' AND TG_OP='INSERT' THEN act:='camera_created';
 ELSIF TG_TABLE_NAME='scv6_events' AND TG_OP='INSERT' THEN act:='event_created';
 ELSIF TG_TABLE_NAME='scv6_events' AND TG_OP='UPDATE' THEN act:='event_reviewed';
 ELSIF TG_TABLE_NAME='scv6_evidence' AND TG_OP='INSERT' THEN act:='evidence_reserved';
 ELSE RAISE EXCEPTION 'Invalid audit source'; END IF;
 INSERT INTO public.scv6_audit(site_id,actor_id,action,entity_id) VALUES(NEW.site_id,actor,act,NEW.id);
 RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION scv6_private.write_audit() FROM PUBLIC, anon, authenticated;
CREATE TRIGGER scv6_camera_audit AFTER INSERT ON public.scv6_cameras FOR EACH ROW EXECUTE FUNCTION scv6_private.write_audit();
CREATE TRIGGER scv6_event_audit AFTER INSERT OR UPDATE ON public.scv6_events FOR EACH ROW EXECUTE FUNCTION scv6_private.write_audit();
CREATE TRIGGER scv6_evidence_audit AFTER INSERT ON public.scv6_evidence FOR EACH ROW EXECUTE FUNCTION scv6_private.write_audit();

-- Serialize reservation count per event; authenticated only and normal RLS remains in force.
CREATE FUNCTION scv6_private.evidence_limit() RETURNS trigger
 LANGUAGE plpgsql SECURITY INVOKER SET search_path='' AS $$
BEGIN
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(NEW.event_id::text,0));
 IF (SELECT count(*) FROM public.scv6_evidence e WHERE e.event_id=NEW.event_id)>=10 THEN
   RAISE EXCEPTION 'Max 10 evidence reservations';
 END IF;
 RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION scv6_private.evidence_limit() FROM PUBLIC, anon, authenticated;
CREATE TRIGGER scv6_evidence_limit BEFORE INSERT ON public.scv6_evidence FOR EACH ROW EXECUTE FUNCTION scv6_private.evidence_limit();

-- Separate private bucket. Do not overwrite an existing bucket or modify training policies.
INSERT INTO storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
 VALUES('scv6-evidence','scv6-evidence',false,2097152,ARRAY['image/jpeg','image/png']);
-- A restrictive policy guards this bucket even if another project policy is permissive.
CREATE POLICY scv6_storage_guard_select ON storage.objects AS RESTRICTIVE FOR SELECT TO authenticated
 USING(bucket_id<>'scv6-evidence' OR (EXISTS(SELECT 1 FROM public.scv6_evidence e WHERE e.object_name=storage.objects.name)));
CREATE POLICY scv6_storage_guard_insert ON storage.objects AS RESTRICTIVE FOR INSERT TO authenticated
 WITH CHECK(bucket_id<>'scv6-evidence' OR (EXISTS(SELECT 1 FROM public.scv6_evidence e JOIN public.scv6_memberships m ON m.site_id=e.site_id
 WHERE e.object_name=storage.objects.name AND m.user_id=(SELECT auth.uid()) AND m.role IN ('admin','operator'))));
CREATE POLICY scv6_storage_guard_update ON storage.objects AS RESTRICTIVE FOR UPDATE TO authenticated
 USING(bucket_id<>'scv6-evidence') WITH CHECK(bucket_id<>'scv6-evidence');
CREATE POLICY scv6_storage_guard_delete ON storage.objects AS RESTRICTIVE FOR DELETE TO authenticated
 USING(bucket_id<>'scv6-evidence');
-- Anonymous users have no access to this bucket, without changing their permissions elsewhere.
CREATE POLICY scv6_storage_anon_select ON storage.objects AS RESTRICTIVE FOR SELECT TO anon USING(bucket_id<>'scv6-evidence');
CREATE POLICY scv6_storage_anon_insert ON storage.objects AS RESTRICTIVE FOR INSERT TO anon WITH CHECK(bucket_id<>'scv6-evidence');
CREATE POLICY scv6_storage_anon_update ON storage.objects AS RESTRICTIVE FOR UPDATE TO anon USING(bucket_id<>'scv6-evidence') WITH CHECK(bucket_id<>'scv6-evidence');
CREATE POLICY scv6_storage_anon_delete ON storage.objects AS RESTRICTIVE FOR DELETE TO anon USING(bucket_id<>'scv6-evidence');
CREATE POLICY scv6_storage_read ON storage.objects FOR SELECT TO authenticated
 USING(bucket_id='scv6-evidence' AND EXISTS(SELECT 1 FROM public.scv6_evidence e WHERE e.object_name=storage.objects.name));
CREATE POLICY scv6_storage_write ON storage.objects FOR INSERT TO authenticated
 WITH CHECK(bucket_id='scv6-evidence' AND EXISTS(SELECT 1 FROM public.scv6_evidence e JOIN public.scv6_memberships m ON m.site_id=e.site_id
 WHERE e.object_name=storage.objects.name AND m.user_id=(SELECT auth.uid()) AND m.role IN ('admin','operator')));
COMMIT;
