ALTER TABLE pii.user_knowledge_narratives ADD COLUMN applicability text NOT NULL DEFAULT '';
ALTER TABLE pii.user_knowledge_narratives ADD COLUMN evidence_refs jsonb NOT NULL DEFAULT '[]';
CREATE TABLE pii.user_knowledge_history (
    tenant_scope text NOT NULL, owner_scope text NOT NULL,
    narrative_id text NOT NULL, version bigint NOT NULL, body jsonb NOT NULL,
    retired_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(tenant_scope,owner_scope,narrative_id,version)
);
CREATE TABLE pii.user_knowledge_batches (
    tenant_scope text NOT NULL, owner_scope text NOT NULL, idempotency_key text NOT NULL,
    fingerprint text NOT NULL, result_refs jsonb NOT NULL, outcome text NOT NULL,
    PRIMARY KEY(tenant_scope,owner_scope,idempotency_key)
);
CREATE TABLE pii.user_knowledge_deleted (
    tenant_scope text NOT NULL, owner_scope text NOT NULL, narrative_id text NOT NULL,
    PRIMARY KEY(tenant_scope,owner_scope,narrative_id)
);
CREATE TABLE pii.user_knowledge_management (
    tenant_scope text NOT NULL, owner_scope text NOT NULL, idempotency_key text NOT NULL,
    fingerprint text NOT NULL, reserved_generation bigint NOT NULL,
    PRIMARY KEY(tenant_scope,owner_scope,idempotency_key)
);
INSERT INTO pii.schema_migrations(version) VALUES (9);
