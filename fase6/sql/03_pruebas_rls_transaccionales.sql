-- REAL PostgreSQL RLS test, not a login or production account setup.
-- All fixture rows in auth.users and scv6_* are rolled back. Fixed non-real UUIDs.
-- Requires admin SQL editor; do NOT run with the publishable key.
BEGIN;
INSERT INTO auth.users(id,email,aud,role) VALUES
 ('6f160000-0000-4000-8000-000000000001','scv6-rls-admin@example.invalid','authenticated','authenticated'),
 ('6f160000-0000-4000-8000-000000000002','scv6-rls-operator@example.invalid','authenticated','authenticated'),
 ('6f160000-0000-4000-8000-000000000003','scv6-rls-viewer@example.invalid','authenticated','authenticated'),
 ('6f160000-0000-4000-8000-000000000004','scv6-rls-other@example.invalid','authenticated','authenticated');
INSERT INTO public.scv6_sites(id,name) VALUES
 ('6f160000-0000-4000-9000-000000000001','TEST RLS A'),
 ('6f160000-0000-4000-9000-000000000002','TEST RLS B');
INSERT INTO public.scv6_memberships(site_id,user_id,role) VALUES
 ('6f160000-0000-4000-9000-000000000001','6f160000-0000-4000-8000-000000000001','admin'),
 ('6f160000-0000-4000-9000-000000000001','6f160000-0000-4000-8000-000000000002','operator'),
 ('6f160000-0000-4000-9000-000000000001','6f160000-0000-4000-8000-000000000003','viewer'),
 ('6f160000-0000-4000-9000-000000000002','6f160000-0000-4000-8000-000000000004','admin');
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','6f160000-0000-4000-8000-000000000001',true),set_config('request.jwt.claims','{"sub":"6f160000-0000-4000-8000-000000000001","role":"authenticated","is_anonymous":false}',true);
DO $test$
DECLARE c uuid;
BEGIN
 IF (SELECT count(*) FROM public.scv6_sites)<>1 THEN RAISE EXCEPTION 'Admin site isolation'; END IF;
 INSERT INTO public.scv6_cameras(site_id,name,device_code)
 VALUES('6f160000-0000-4000-9000-000000000001','RLS camera','rls-camera') RETURNING id INTO c;
 IF (SELECT count(*) FROM public.scv6_audit WHERE action='camera_created' AND entity_id=c)<>1 THEN RAISE EXCEPTION 'Missing camera audit'; END IF;
 BEGIN
  INSERT INTO public.scv6_cameras(site_id,name,device_code) VALUES('6f160000-0000-4000-9000-000000000002','inaccessible','foreign');
  RAISE EXCEPTION 'Admin could create in foreign site';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
 BEGIN
  INSERT INTO public.scv6_memberships(site_id,user_id,role) VALUES('6f160000-0000-4000-9000-000000000002','6f160000-0000-4000-8000-000000000001','admin');
  RAISE EXCEPTION 'Self provision possible';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
END $test$;
SELECT set_config('request.jwt.claim.sub','6f160000-0000-4000-8000-000000000002',true),set_config('request.jwt.claims','{"sub":"6f160000-0000-4000-8000-000000000002","role":"authenticated","is_anonymous":false}',true);
DO $test$
DECLARE c uuid; e uuid; n integer;
BEGIN
 c:=(SELECT id FROM public.scv6_cameras WHERE device_code='rls-camera');
 INSERT INTO public.scv6_events(site_id,camera_id,source_event_id,event_type,observed_at,score)
 VALUES('6f160000-0000-4000-9000-000000000001',c,'rls:fixture','caida_visible',now(),0.5) RETURNING id INTO e;
 BEGIN
  INSERT INTO public.scv6_events(site_id,camera_id,source_event_id,event_type,observed_at)
    VALUES('6f160000-0000-4000-9000-000000000001',c,'rls:fixture','caida_visible',now());
  RAISE EXCEPTION 'Duplicate allowed';
 EXCEPTION WHEN unique_violation THEN NULL;
 END;
 INSERT INTO public.scv6_evidence(site_id,event_id,sha256,mime_type,size_bytes)
 VALUES('6f160000-0000-4000-9000-000000000001',e,repeat('a',64),'image/png',10);
 UPDATE public.scv6_events SET status='revisado',review_note='RLS test' WHERE id=e;
 IF NOT EXISTS(SELECT 1 FROM public.scv6_events WHERE id=e AND version=2 AND reviewed_by=auth.uid()) THEN RAISE EXCEPTION 'Review actor/version not assigned'; END IF;
 UPDATE public.scv6_events SET status='descartado',review_note='second' WHERE id=e;
 GET DIAGNOSTICS n=ROW_COUNT;
 IF n<>0 THEN RAISE EXCEPTION 'Review replaced'; END IF;
 IF EXISTS(SELECT 1 FROM public.scv6_audit) THEN RAISE EXCEPTION 'Operator sees audit'; END IF;
 BEGIN UPDATE public.scv6_events SET created_by='6f160000-0000-4000-8000-000000000001' WHERE id=e;
  RAISE EXCEPTION 'Actor forged';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $test$;
SELECT set_config('request.jwt.claim.sub','6f160000-0000-4000-8000-000000000003',true),set_config('request.jwt.claims','{"sub":"6f160000-0000-4000-8000-000000000003","role":"authenticated","is_anonymous":false}',true);
DO $test$
DECLARE c uuid; e uuid;
BEGIN
 c:=(SELECT id FROM public.scv6_cameras WHERE device_code='rls-camera');
 e:=(SELECT id FROM public.scv6_events WHERE source_event_id='rls:fixture');
 IF c IS NULL OR e IS NULL OR (SELECT count(*) FROM public.scv6_evidence WHERE event_id=e)<>1 THEN RAISE EXCEPTION 'Viewer cannot read authorized resources'; END IF;
 BEGIN
 INSERT INTO public.scv6_events(site_id,camera_id,source_event_id,event_type,observed_at) VALUES('6f160000-0000-4000-9000-000000000001',c,'forbidden','caida_visible',now());
 RAISE EXCEPTION 'Viewer can create event';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN
 INSERT INTO public.scv6_evidence(site_id,event_id,sha256,mime_type,size_bytes) VALUES('6f160000-0000-4000-9000-000000000001',e,repeat('b',64),'image/png',10);
 RAISE EXCEPTION 'Viewer can reserve evidence';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $test$;
SELECT set_config('request.jwt.claim.sub','6f160000-0000-4000-8000-000000000004',true),set_config('request.jwt.claims','{"sub":"6f160000-0000-4000-8000-000000000004","role":"authenticated","is_anonymous":false}',true);
DO $test$ BEGIN
 IF EXISTS(SELECT 1 FROM public.scv6_cameras) OR EXISTS(SELECT 1 FROM public.scv6_events) OR EXISTS(SELECT 1 FROM public.scv6_evidence) OR EXISTS(SELECT 1 FROM public.scv6_audit) THEN RAISE EXCEPTION 'Cross-site leak'; END IF;
END $test$;
SELECT set_config('request.jwt.claim.sub','6f160000-0000-4000-8000-000000000001',true),set_config('request.jwt.claims','{"sub":"6f160000-0000-4000-8000-000000000001","role":"authenticated","is_anonymous":false}',true);
DO $test$ BEGIN
 IF (SELECT count(*) FROM public.scv6_audit)<>4 THEN RAISE EXCEPTION 'Audit count mismatch'; END IF;
 BEGIN
 INSERT INTO public.scv6_audit(site_id,actor_id,action,entity_id)
 VALUES('6f160000-0000-4000-9000-000000000001',auth.uid(),'event_created',gen_random_uuid());
 RAISE EXCEPTION 'Direct audit insert allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $test$;
RESET ROLE;
SET LOCAL ROLE anon;
DO $test$ BEGIN
 BEGIN PERFORM 1 FROM public.scv6_events; RAISE EXCEPTION 'Anon read allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $test$;
RESET ROLE;
ROLLBACK;
SELECT 'Real PostgreSQL RLS and audit tests passed; fixtures rolled back' AS resultado;
