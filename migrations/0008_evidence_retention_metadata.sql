-- Retention groundwork only: existing immutable evidence remains untouched.
-- Existing rows have unknown age and must NOT be backdated or purged by guesswork.
ALTER TABLE pii.evidence ADD COLUMN IF NOT EXISTS created_at timestamptz;
ALTER TABLE pii.evidence ALTER COLUMN created_at SET DEFAULT now();
CREATE INDEX IF NOT EXISTS evidence_retention_candidates
    ON pii.evidence(owner_scope, created_at)
    WHERE created_at IS NOT NULL;
-- No DELETE permissions or trigger exceptions are introduced here.
INSERT INTO pii.schema_migrations(version) VALUES (8) ON CONFLICT DO NOTHING;
