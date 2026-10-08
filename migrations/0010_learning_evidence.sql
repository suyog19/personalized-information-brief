CREATE TABLE pii.learning_evidence (
    owner_scope text NOT NULL, evidence_ref text NOT NULL, sanitized_excerpt text NOT NULL,
    source_ref text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL DEFAULT now()+interval '30 days',
    PRIMARY KEY(owner_scope,evidence_ref)
);
CREATE TRIGGER immutable_learning_evidence BEFORE UPDATE OR DELETE ON pii.learning_evidence
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TABLE pii.learning_evidence_admission (
    owner_scope text NOT NULL, evidence_ref text NOT NULL, revoked boolean NOT NULL DEFAULT false,
    PRIMARY KEY(owner_scope,evidence_ref)
);
CREATE TABLE pii.learning_outcomes (
    owner_scope text NOT NULL, event_ref text NOT NULL, fingerprint text NOT NULL,
    outcome text NOT NULL, cursor_ref text,
    PRIMARY KEY(owner_scope,event_ref)
);
CREATE TABLE pii.reflection_checkpoints (
    owner_scope text PRIMARY KEY, cursor_ref text NOT NULL, event_ref text NOT NULL
);
CREATE TABLE pii.learning_events (
    owner_scope text NOT NULL, event_ref text NOT NULL, fingerprint text NOT NULL,
    run_id text NOT NULL, PRIMARY KEY(owner_scope,event_ref)
);
ALTER TABLE pii.user_knowledge_generations ADD COLUMN evidence_cutoff timestamptz;
ALTER TABLE pii.user_knowledge_generations ADD COLUMN principal jsonb;
INSERT INTO pii.schema_migrations(version) VALUES (10);
