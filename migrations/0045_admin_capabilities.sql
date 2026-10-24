-- Installation availability only: no programme, source or financial history rewritten.
CREATE TABLE pii.admin_capabilities (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    allow_fetch_all_public boolean NOT NULL DEFAULT false,
    allow_inspect_all_public boolean NOT NULL DEFAULT false,
    allow_store_all_public boolean NOT NULL DEFAULT false,
    enable_brief_composition boolean NOT NULL DEFAULT false,
    enable_recurring_monitoring boolean NOT NULL DEFAULT false,
    version bigint NOT NULL DEFAULT 0 CHECK (version >= 0),
    updated_by text NOT NULL DEFAULT 'migration',
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO pii.admin_capabilities(singleton) VALUES (true);
CREATE TABLE pii.admin_capability_audit (
    version bigint PRIMARY KEY CHECK (version > 0),
    actor text NOT NULL,
    tenant_id text,
    previous_settings jsonb NOT NULL,
    next_settings jsonb NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE FUNCTION pii.reject_capability_audit_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$ BEGIN
    RAISE EXCEPTION 'Capability audit is immutable';
END $$;
CREATE TRIGGER immutable_capability_audit BEFORE UPDATE OR DELETE OR TRUNCATE
ON pii.admin_capability_audit FOR EACH STATEMENT
EXECUTE FUNCTION pii.reject_capability_audit_mutation();
INSERT INTO pii.schema_migrations(version) VALUES (45);
