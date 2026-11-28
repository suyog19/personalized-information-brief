-- Ask My Knowledge (Part 2, Phase 2a step 2): durable background ingestion.
-- A version is claimed with a lease so a crashed or restarted worker's claim
-- expires and is retried a bounded number of times. Additive only.
ALTER TABLE pii.library_document_versions
    ADD COLUMN attempts integer NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 100),
    ADD COLUMN claimed_at timestamptz,
    ADD COLUMN extractor_version text;
ALTER TABLE pii.library_document_versions
    ADD CONSTRAINT library_versions_claim_coherent
    CHECK (ingestion_status <> 'PROCESSING' OR claimed_at IS NOT NULL);
INSERT INTO pii.schema_migrations(version) VALUES (68);
