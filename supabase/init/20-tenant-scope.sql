-- Tenant scope for glossary data

ALTER TABLE public.glossaries
  ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'localhost';

ALTER TABLE public.domains
  ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'localhost';

ALTER TABLE public.owners
  ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'localhost';

ALTER TABLE public.tags
  ADD COLUMN IF NOT EXISTS tenant_id text NOT NULL DEFAULT 'localhost';

DO $$
DECLARE
    rec record;
BEGIN
    FOR rec IN
        SELECT conname, conrelid::regclass AS relname
        FROM pg_constraint
        WHERE connamespace = 'public'::regnamespace
          AND contype = 'u'
          AND pg_get_constraintdef(oid) = 'UNIQUE (name)'
          AND conrelid IN (
              'public.glossaries'::regclass,
              'public.domains'::regclass,
              'public.owners'::regclass,
              'public.tags'::regclass
          )
    LOOP
        EXECUTE format('ALTER TABLE %s DROP CONSTRAINT IF EXISTS %I', rec.relname, rec.conname);
    END LOOP;
END$$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_glossaries_tenant_name ON public.glossaries (tenant_id, name);
CREATE UNIQUE INDEX IF NOT EXISTS uq_domains_tenant_name ON public.domains (tenant_id, name);
CREATE UNIQUE INDEX IF NOT EXISTS uq_owners_tenant_name ON public.owners (tenant_id, name);
CREATE UNIQUE INDEX IF NOT EXISTS uq_tags_tenant_name ON public.tags (tenant_id, name);

CREATE INDEX IF NOT EXISTS idx_glossaries_tenant_id ON public.glossaries (tenant_id);
CREATE INDEX IF NOT EXISTS idx_domains_tenant_id ON public.domains (tenant_id);
CREATE INDEX IF NOT EXISTS idx_owners_tenant_id ON public.owners (tenant_id);
CREATE INDEX IF NOT EXISTS idx_tags_tenant_id ON public.tags (tenant_id);
