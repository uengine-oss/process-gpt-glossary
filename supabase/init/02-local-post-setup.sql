\set pgpass `echo "$POSTGRES_PASSWORD"`

ALTER ROLE authenticator WITH PASSWORD :'pgpass';
ALTER ROLE pgbouncer WITH PASSWORD :'pgpass';
ALTER ROLE supabase_auth_admin WITH PASSWORD :'pgpass';
ALTER ROLE supabase_storage_admin WITH PASSWORD :'pgpass';

GRANT USAGE, CREATE ON SCHEMA public TO supabase_auth_admin;
