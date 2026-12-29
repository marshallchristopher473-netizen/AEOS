-- Security-relevant schema state as one hash per category. Read-only.
-- Run on two databases and compare: equal hashes mean equal rules.
select 'policies' k, count(*) n, md5(string_agg(concat_ws('|',tablename,policyname,permissive,roles::text,cmd,qual,with_check),E'\n' order by tablename,policyname)) h from pg_policies where schemaname='public'
union all select 'functions', count(*), md5(string_agg(p.proname||'|'||p.prosecdef||'|'||pg_get_userbyid(p.proowner)||'|'||md5(p.prosrc)||'|'||has_function_privilege('anon',p.oid,'execute')||has_function_privilege('authenticated',p.oid,'execute'),E'\n' order by p.proname,p.oid::regprocedure::text)) from pg_proc p where pronamespace='public'::regnamespace
union all select 'rls_flags', count(*), md5(string_agg(relname||relrowsecurity||relforcerowsecurity,E'\n' order by relname)) from pg_class where relnamespace='public'::regnamespace and relkind='r'
union all select 'table_privs', count(*), md5(string_agg(x,E'\n' order by x)) from (select r||'|'||c.relname||'|'||p x from pg_class c, unnest(array['anon','authenticated','service_role']) r, unnest(array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER','MAINTAIN']) p where c.relnamespace='public'::regnamespace and c.relkind='r' and has_table_privilege(r,c.oid,p)) s
union all select 'triggers', count(*), md5(string_agg(pg_get_triggerdef(oid)||tgenabled::text,E'\n' order by tgrelid::regclass::text,tgname)) from pg_trigger where not tgisinternal and tgrelid in (select oid from pg_class where relnamespace='public'::regnamespace)
union all select 'constraints', count(*), md5(string_agg(conrelid::regclass::text||conname||pg_get_constraintdef(oid),E'\n' order by conrelid::regclass::text,conname)) from pg_constraint where connamespace='public'::regnamespace
union all select 'auth.uid', 1, md5(prosrc) from pg_proc where proname='uid' and pronamespace='auth'::regnamespace
order by 1;
