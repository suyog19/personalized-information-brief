-- Minimal provider administration; budget_usd is stored, NOT enforced.
-- 0041's policy, financial records and immutable audit remain historical.
-- No enabled state, allowance, selected model or expenditure is migrated/reset.
CREATE TABLE pii.provider_administration (
    provider text PRIMARY KEY CHECK (provider IN
        ('openai','exa','tavily','parallel','brave','perplexity','firecrawl')),
    enabled boolean NOT NULL DEFAULT false,
    budget_usd numeric(24,12) NOT NULL DEFAULT 0 CHECK (budget_usd >= 0),
    model_id text CHECK (provider='openai' OR model_id IS NULL),
    version bigint NOT NULL DEFAULT 0 CHECK (version >= 0),
    updated_by text NOT NULL DEFAULT 'migration',
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO pii.provider_administration(provider) VALUES
    ('openai'),('exa'),('tavily'),('parallel'),('brave'),('perplexity'),('firecrawl');
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,UPDATE ON pii.provider_administration TO pii_app;
        REVOKE UPDATE ON pii.operator_provider_controls FROM pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(42);
