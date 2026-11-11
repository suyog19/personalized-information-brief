-- Append-only extension. Preserve all prior settings, credentials and ledgers.
ALTER TABLE pii.provider_administration
    DROP CONSTRAINT provider_administration_provider_check,
    DROP CONSTRAINT provider_administration_check;
ALTER TABLE pii.provider_administration ADD CONSTRAINT provider_administration_provider_check
    CHECK (provider IN ('openai','anthropic','exa','tavily','parallel','brave','perplexity','firecrawl'));
ALTER TABLE pii.provider_administration ADD CONSTRAINT provider_administration_model_id_check
    CHECK (model_id IS NULL OR
        (provider='openai' AND model_id='gpt-6-sol') OR
        (provider='anthropic' AND model_id IN ('claude-sonnet-5-5','claude-opus-5-5')))
    NOT VALID;
-- NOT VALID retains historic selections; all new writes are constrained.
INSERT INTO pii.provider_administration(provider) VALUES ('anthropic');
ALTER TABLE pii.provider_credential_audit DROP CONSTRAINT provider_credential_audit_provider_check;
ALTER TABLE pii.provider_credential_audit ADD CONSTRAINT provider_credential_audit_provider_check
    CHECK (provider IN ('openai','anthropic','exa','tavily','parallel','brave','perplexity','firecrawl'));
CREATE TABLE pii.active_llm_configuration (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    provider text NOT NULL CHECK (provider IN ('openai','anthropic'))
        REFERENCES pii.provider_administration(provider),
    version bigint NOT NULL DEFAULT 0 CHECK (version >= 0),
    updated_by text NOT NULL DEFAULT 'migration',
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Selection does not enable OpenAI or authorize any paid execution.
INSERT INTO pii.active_llm_configuration(singleton,provider) VALUES(true,'openai');
INSERT INTO pii.schema_migrations(version) VALUES(50);
