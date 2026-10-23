-- Metadata only; no secret, fragment or credential-derived hash. No financial changes.
CREATE TABLE pii.provider_credential_audit (
    operation_id text NOT NULL CHECK (operation_id ~ '^[a-f0-9]{32}$'),
    provider text NOT NULL CHECK (provider IN
        ('openai','exa','tavily','parallel','brave','perplexity','firecrawl')),
    actor text NOT NULL,
    action text NOT NULL CHECK (action IN ('put','delete')),
    phase text NOT NULL CHECK (phase IN ('requested','completed')),
    revision text NOT NULL CHECK (revision ~ '^(0|[a-f0-9]{32})$'),
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (operation_id,phase)
);
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE ALL ON pii.provider_credential_audit FROM pii_app, PUBLIC;
        GRANT SELECT, INSERT ON pii.provider_credential_audit TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(44);
