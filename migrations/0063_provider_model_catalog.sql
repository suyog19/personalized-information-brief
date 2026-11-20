-- Match the existing llm-catalog-2026-11-18-v2 advertised by Administration.
-- Preserve historic selections without validating or rewriting existing rows.
ALTER TABLE pii.provider_administration
    DROP CONSTRAINT provider_administration_model_id_check;
ALTER TABLE pii.provider_administration
    ADD CONSTRAINT provider_administration_model_id_check
    CHECK (model_id IS NULL OR
        (provider='openai' AND model_id IN ('gpt-6-sol','gpt-6.1-sol','gpt-6.2-sol')) OR
        (provider='anthropic' AND model_id IN ('claude-sonnet-5-5','claude-opus-5-5')))
    NOT VALID;
-- This changes configuration persistence only, not programme or spending authority.
INSERT INTO pii.schema_migrations(version) VALUES (63);
