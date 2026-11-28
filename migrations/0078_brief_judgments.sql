-- On-demand cross-model quality checks of a published brief (evaluation only).
-- A judgment never changes, withholds or republishes the brief. Rows are the
-- owner's history of checks; reads are gated by the brief still being readable.
CREATE TABLE pii.brief_judgments (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    judgment_id text NOT NULL CHECK (judgment_id ~ '^bjg_[a-f0-9]{32}$'),
    tracking_id text NOT NULL CHECK (tracking_id ~ '^trk_[a-f0-9]{32}$'),
    brief_ref text NOT NULL CHECK (brief_ref ~ '^brf_[a-f0-9]{32}$'),
    run_ref text NOT NULL,
    status text NOT NULL CHECK (status IN ('RUNNING', 'COMPLETED', 'INVALID', 'FAILED')),
    failure_code text,
    rubric_version text NOT NULL,
    prompt_version text NOT NULL,
    model_provider text NOT NULL,
    model_id text NOT NULL,
    assessment jsonb,
    validation_errors jsonb NOT NULL DEFAULT '[]'::jsonb,
    input_sha256 text NOT NULL CHECK (input_sha256 ~ '^[a-f0-9]{64}$'),
    reserved_usd numeric(14, 8) NOT NULL CHECK (reserved_usd >= 0),
    model_calls integer NOT NULL DEFAULT 0 CHECK (model_calls BETWEEN 0 AND 1),
    cost_status text NOT NULL DEFAULT 'NONE' CHECK (cost_status IN ('KNOWN', 'UNKNOWN', 'NONE')),
    cost_usd numeric(14, 8) CHECK (cost_usd IS NULL OR cost_usd >= 0),
    started_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz,
    PRIMARY KEY (tenant_scope, owner_scope, judgment_id),
    CHECK ((status = 'RUNNING') = (completed_at IS NULL)),
    CHECK ((status IN ('COMPLETED', 'INVALID')) = (assessment IS NOT NULL))
);

CREATE INDEX brief_judgments_brief ON pii.brief_judgments (tenant_scope, owner_scope, brief_ref, started_at DESC);
-- At most one check of a brief in flight per owner.
CREATE UNIQUE INDEX brief_judgments_one_running ON pii.brief_judgments (tenant_scope, owner_scope, brief_ref)
    WHERE status = 'RUNNING';

INSERT INTO pii.schema_migrations(version) VALUES (78);
