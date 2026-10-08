-- Phase 3A: owner-scoped user knowledge foundations. No references to pii.evidence:
-- existing immutable evidence has a separate retention policy to reconcile.
-- No PostgreSQL Runtime/Dapr-managed tables are modified.
CREATE TABLE IF NOT EXISTS pii.user_knowledge_controls (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    learning_enabled boolean NOT NULL DEFAULT false,
    personalization_enabled boolean NOT NULL DEFAULT false,
    revision bigint NOT NULL DEFAULT 0 CHECK (revision >= 0),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope)
);
CREATE TABLE IF NOT EXISTS pii.user_knowledge_narratives (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    narrative_id text NOT NULL,
    version bigint NOT NULL CHECK (version > 0),
    prose text NOT NULL CHECK (length(btrim(prose)) > 0),
    basis text NOT NULL CHECK (basis IN ('EXPLICIT','OBSERVED','INFERRED','MIXED')),
    subject_hint text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, narrative_id)
);
CREATE TABLE IF NOT EXISTS pii.user_knowledge_generations (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    generation bigint NOT NULL DEFAULT 0 CHECK (generation >= 0),
    PRIMARY KEY (tenant_scope, owner_scope)
);
-- Store only safe immutable operation receipts and fingerprints; no personal prose.
CREATE TABLE IF NOT EXISTS pii.user_knowledge_operations (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    idempotency_key text NOT NULL,
    request_fingerprint text NOT NULL,
    result_narrative_id text,
    result_version bigint,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, idempotency_key)
);
-- This migration does not implement full deletion, evidence retention or backup guarantees.
INSERT INTO pii.schema_migrations(version) VALUES (7) ON CONFLICT DO NOTHING;
