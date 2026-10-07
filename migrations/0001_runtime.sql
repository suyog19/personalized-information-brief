CREATE SCHEMA IF NOT EXISTS pii;
CREATE TABLE IF NOT EXISTS pii.schema_migrations (
    version integer PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS pii.runs (
    run_id text PRIMARY KEY, owner_scope text NOT NULL, conversation_id text NOT NULL,
    revision bigint NOT NULL CHECK (revision >= 0), status text NOT NULL CHECK
      (status IN ('CREATED','RUNNING','WAITING_FOR_USER','COMPLETED','FAILED','CANCELLED')),
    record jsonb NOT NULL, workflow_id text NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS pii.commands (
    owner_scope text NOT NULL, kind text NOT NULL CHECK (kind IN ('START','RESUME','CANCEL')),
    command_scope text NOT NULL, idempotency_key text NOT NULL,
    run_id text NOT NULL REFERENCES pii.runs(run_id), fingerprint text NOT NULL,
    outcome jsonb NOT NULL,
    PRIMARY KEY(owner_scope, kind, command_scope, idempotency_key)
);
CREATE TABLE IF NOT EXISTS pii.operations (
    run_id text NOT NULL REFERENCES pii.runs(run_id), operation_ref text NOT NULL,
    fingerprint text NOT NULL, record jsonb NOT NULL,
    PRIMARY KEY(run_id, operation_ref)
);
CREATE TABLE IF NOT EXISTS pii.interactions (
    interaction_ref text PRIMARY KEY, run_id text NOT NULL REFERENCES pii.runs(run_id),
    status text NOT NULL CHECK (status IN ('OPEN','ANSWERED','CANCELLED')), record jsonb NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_interaction ON pii.interactions(run_id)
    WHERE status = 'OPEN';
CREATE TABLE IF NOT EXISTS pii.evidence (
    owner_scope text NOT NULL, evidence_ref text NOT NULL, conversation_id text NOT NULL,
    body jsonb NOT NULL, metadata jsonb NOT NULL,
    PRIMARY KEY(owner_scope, evidence_ref)
);
CREATE TABLE IF NOT EXISTS pii.canonical_heads (
    owner_scope text NOT NULL, conversation_id text NOT NULL, version integer NOT NULL DEFAULT 0,
    PRIMARY KEY(owner_scope, conversation_id)
);
CREATE TABLE IF NOT EXISTS pii.canonical_versions (
    owner_scope text NOT NULL, conversation_id text NOT NULL, version integer NOT NULL,
    body jsonb NOT NULL, PRIMARY KEY(owner_scope, conversation_id, version),
    FOREIGN KEY(owner_scope,conversation_id) REFERENCES pii.canonical_heads
);
CREATE TABLE IF NOT EXISTS pii.canonical_operations (
    owner_scope text NOT NULL, conversation_id text NOT NULL, idempotency_key text NOT NULL,
    fingerprint text NOT NULL, receipt jsonb NOT NULL,
    PRIMARY KEY(owner_scope, conversation_id, idempotency_key),
    FOREIGN KEY(owner_scope,conversation_id) REFERENCES pii.canonical_heads
);
CREATE TABLE IF NOT EXISTS pii.outbox (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id text NOT NULL REFERENCES pii.runs(run_id), revision bigint NOT NULL,
    kind text NOT NULL CHECK (kind IN ('START','RESUME','CANCEL')),
    payload jsonb NOT NULL, delivered boolean NOT NULL DEFAULT false,
    UNIQUE(run_id, revision, kind)
);
CREATE TABLE IF NOT EXISTS pii.audit (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id text NOT NULL, event jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE OR REPLACE FUNCTION pii.reject_immutable_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'immutable PII record'; END $$;
DROP TRIGGER IF EXISTS immutable_evidence ON pii.evidence;
CREATE TRIGGER immutable_evidence BEFORE UPDATE OR DELETE ON pii.evidence
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
DROP TRIGGER IF EXISTS immutable_canonical ON pii.canonical_versions;
CREATE TRIGGER immutable_canonical BEFORE UPDATE OR DELETE ON pii.canonical_versions
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
DROP TRIGGER IF EXISTS immutable_canonical_operation ON pii.canonical_operations;
CREATE TRIGGER immutable_canonical_operation BEFORE UPDATE OR DELETE ON pii.canonical_operations
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
INSERT INTO pii.schema_migrations(version) VALUES (1) ON CONFLICT DO NOTHING;
