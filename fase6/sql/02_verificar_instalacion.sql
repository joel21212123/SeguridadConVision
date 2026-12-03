-- Read-only checks to run in PostgreSQL/Supabase after 01_schema.sql.
SELECT c.relname AS tabla, c.relrowsecurity AS rls,
       has_table_privilege('anon',c.oid,'SELECT') AS anon_lee,
       has_table_privilege('authenticated',c.oid,'SELECT') AS auth_lee
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='public' AND c.relname IN ('scv6_sites','scv6_memberships','scv6_cameras','scv6_events','scv6_evidence','scv6_audit')
ORDER BY c.relname;
SELECT id,public,file_size_limit,allowed_mime_types FROM storage.buckets WHERE id='scv6-evidence';
SELECT schemaname,tablename,policyname,permissive,roles,cmd
FROM pg_policies WHERE policyname LIKE 'scv6_%' ORDER BY schemaname,tablename,policyname;
SELECT routine_schema,routine_name,security_type FROM information_schema.routines WHERE routine_schema='scv6_private' ORDER BY routine_name;
SELECT has_table_privilege('authenticated','public.scv6_audit','INSERT') AS auth_puede_falsificar_auditoria,
       has_table_privilege('authenticated','public.scv6_memberships','INSERT') AS auth_puede_autoprovisionarse,
       has_column_privilege('authenticated','public.scv6_events','created_by','UPDATE') AS auth_puede_cambiar_actor;
-- Expected: six tables, all RLS true, anon_lee false, auth_lee true;
-- bucket private, limit 2097152; three last booleans false.
