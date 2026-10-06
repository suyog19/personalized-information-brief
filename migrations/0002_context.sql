CREATE TABLE IF NOT EXISTS pii.context_evidence (
    owner_scope text NOT NULL, evidence_ref text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('PERSONAL_STATE','PRIOR_INTENT')),
    body jsonb NOT NULL, metadata jsonb NOT NULL,
    PRIMARY KEY(owner_scope,evidence_ref)
);
DROP TRIGGER IF EXISTS immutable_context ON pii.context_evidence;
CREATE TRIGGER immutable_context BEFORE UPDATE OR DELETE ON pii.context_evidence
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
INSERT INTO pii.schema_migrations(version) VALUES (2) ON CONFLICT DO NOTHING;
