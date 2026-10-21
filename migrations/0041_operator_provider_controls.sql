-- Minimal administrative control schema. No provider becomes enabled on upgrade.
-- Runtime integration and operator API must be reviewed before activation.
CREATE TABLE pii.operator_provider_controls (
    provider text NOT NULL,
    operation text NOT NULL,
    enabled boolean NOT NULL DEFAULT false,
    automatic_paid_execution boolean NOT NULL DEFAULT false,
    max_operation_usd numeric(18,6) NOT NULL DEFAULT 0 CHECK (max_operation_usd >= 0),
    aggregate_budget_usd numeric(18,6) NOT NULL DEFAULT 0 CHECK (aggregate_budget_usd >= 0),
    spent_usd numeric(18,6) NOT NULL DEFAULT 0 CHECK (spent_usd >= 0),
    reserved_usd numeric(18,6) NOT NULL DEFAULT 0 CHECK (reserved_usd >= 0),
    version bigint NOT NULL DEFAULT 0 CHECK (version >= 0),
    credential_reference text,
    updated_by text NOT NULL DEFAULT 'migration',
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(provider, operation),
    CHECK (provider ~ '^[a-z][a-z0-9_]{0,63}$'),
    CHECK (operation ~ '^[a-z][a-z0-9_.-]{0,95}$'),
    CHECK (credential_reference IS NULL OR length(credential_reference) <= 512)
);

-- Program entitlement is a separate live policy, but no row implies a grant.
-- No raw API keys, bearer tokens or other credentials may be stored here.
INSERT INTO pii.operator_provider_controls(provider,operation) VALUES
    ('openai','responses'),
    ('exa','metadata'),
    ('tavily','search'),
    ('parallel','search'),
    ('brave','web'),
    ('brave','news'),
    ('perplexity','search'),
    ('firecrawl','search');

CREATE TABLE pii.operator_provider_control_audit (
    audit_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    provider text NOT NULL,
    operation text NOT NULL,
    actor text NOT NULL,
    previous_version bigint NOT NULL,
    next_version bigint NOT NULL,
    previous_policy jsonb NOT NULL,
    next_policy jsonb NOT NULL,
    changed_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TRIGGER operator_provider_audit_immutable BEFORE UPDATE OR DELETE
    ON pii.operator_provider_control_audit FOR EACH ROW
    EXECUTE FUNCTION pii.reject_immutable_change();

-- A future dispatch transaction can reserve by a unique operation identity.
-- A default-zero budget is deliberately not a credit grant.
CREATE TABLE pii.operator_provider_usage (
    operation_ref text PRIMARY KEY,
    provider text NOT NULL,
    operation text NOT NULL,
    owner_scope text NOT NULL,
    task_ref text NOT NULL,
    reserved_usd numeric(18,6) NOT NULL CHECK (reserved_usd >= 0),
    settled_usd numeric(18,6),
    state text NOT NULL CHECK (state IN ('RESERVED','SETTLED','UNRESOLVED','NOT_DISPATCHED')),
    policy_version bigint NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (provider,operation) REFERENCES pii.operator_provider_controls(provider,operation)
);
CREATE TRIGGER operator_provider_usage_immutable_delete BEFORE DELETE
    ON pii.operator_provider_usage FOR EACH ROW
    EXECUTE FUNCTION pii.reject_immutable_change();

DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT, UPDATE ON pii.operator_provider_controls TO pii_app;
        GRANT SELECT, INSERT ON pii.operator_provider_control_audit TO pii_app;
        GRANT USAGE, SELECT ON SEQUENCE pii.operator_provider_control_audit_audit_id_seq TO pii_app;
        GRANT SELECT, INSERT, UPDATE ON pii.operator_provider_usage TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(41);
