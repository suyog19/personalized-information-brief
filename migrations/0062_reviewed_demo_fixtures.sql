-- Content-free receipts for exact reviewed synthetic baseline imports (#193).
-- No production API or new identity/knowledge store. Prior incarnations remain.
CREATE TABLE pii.reviewed_demo_fixture_imports (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    fixture_version text NOT NULL,
    fixture_sha256 text NOT NULL CHECK (fixture_sha256 ~ '^[a-f0-9]{64}$'),
    profile_id text NOT NULL,
    incarnation bigint NOT NULL CHECK (incarnation > 0),
    generation bigint NOT NULL CHECK (generation >= 0),
    controls_revision bigint NOT NULL CHECK (controls_revision > 0),
    state_sha256 text NOT NULL,
    operation text NOT NULL CHECK (operation IN ('SEED','RESET')),
    provenance text NOT NULL CHECK (provenance = 'SYNTHETIC_FIXTURE_IMPORT'),
    imported_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_scope,owner_scope,fixture_version,incarnation)
);
INSERT INTO pii.schema_migrations(version) VALUES (62);
