-- Ask My Knowledge 2c: Assumption Watch. Owner-scoped and deleted with the document.
--
-- An extraction (one paid model call, reserved under the Library answer limit)
-- proposes statements from a document, each with a quote that code verified occurs
-- in the cited passage, and topic-level search words. Nothing is watched until the
-- owner confirms it and approves the search words; only approved words become a
-- normal followed item (through the usual intent formation), so no document text
-- reaches search tools. Each new brief of that item is then compared once with the
-- statement (one paid call, same limit); the result is a labelled check shown beside
-- the brief, never a published or reviewed brief.

CREATE TABLE pii.library_assumption_extractions (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    extraction_id text NOT NULL CHECK (extraction_id ~ '^asx_[a-f0-9]{32}$'),
    document_id text NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    outcome text NOT NULL CHECK (outcome IN ('EXTRACTED', 'NONE_FOUND', 'FAILED')),
    failure_code text,
    extractor_version text NOT NULL,
    model_provider text,
    model_id text,
    passages_read integer NOT NULL CHECK (passages_read >= 0),
    passages_total integer NOT NULL CHECK (passages_total >= 0),
    proposed integer NOT NULL DEFAULT 0 CHECK (proposed >= 0),
    rejected integer NOT NULL DEFAULT 0 CHECK (rejected >= 0),
    model_calls integer NOT NULL CHECK (model_calls BETWEEN 0 AND 10),
    cost_status text NOT NULL CHECK (cost_status IN ('KNOWN', 'UNKNOWN', 'NONE')),
    cost_usd numeric(14, 8),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, extraction_id),
    FOREIGN KEY (tenant_scope, owner_scope, document_id)
        REFERENCES pii.library_documents ON DELETE CASCADE
);
CREATE INDEX library_assumption_extractions_document
    ON pii.library_assumption_extractions (tenant_scope, owner_scope, document_id, created_at);

CREATE TABLE pii.library_assumptions (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    assumption_id text NOT NULL CHECK (assumption_id ~ '^asm_[a-f0-9]{32}$'),
    document_id text NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    chunk_no integer NOT NULL CHECK (chunk_no >= 0),
    extraction_id text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('ASSUMPTION', 'CLAIM', 'NUMBER')),
    statement text NOT NULL CHECK (length(btrim(statement)) BETWEEN 1 AND 400),
    quote text NOT NULL CHECK (length(btrim(quote)) BETWEEN 1 AND 400),
    locator jsonb NOT NULL CHECK (jsonb_typeof(locator) = 'object'),
    proposed_queries jsonb NOT NULL CHECK (jsonb_typeof(proposed_queries) = 'array'),
    status text NOT NULL DEFAULT 'PROPOSED'
        CHECK (status IN ('PROPOSED', 'WATCHED', 'DISMISSED')),
    approved_queries jsonb CHECK (approved_queries IS NULL
        OR jsonb_typeof(approved_queries) = 'array'),
    tracking_id text CHECK (tracking_id IS NULL OR tracking_id ~ '^trk_[a-f0-9]{32}$'),
    -- The owner's identity as it confirmed the watch, used by the background check
    -- in the same way scheduled monitoring uses the identity of the followed item.
    principal jsonb,
    watched_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, assumption_id),
    FOREIGN KEY (tenant_scope, owner_scope, document_id)
        REFERENCES pii.library_documents ON DELETE CASCADE,
    CHECK ((status = 'WATCHED') = (approved_queries IS NOT NULL AND tracking_id IS NOT NULL
        AND principal IS NOT NULL AND watched_at IS NOT NULL))
);
CREATE INDEX library_assumptions_document
    ON pii.library_assumptions (tenant_scope, owner_scope, document_id);
CREATE INDEX library_assumptions_watched
    ON pii.library_assumptions (watched_at) WHERE status = 'WATCHED';

CREATE TABLE pii.library_assumption_checks (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    assumption_id text NOT NULL,
    brief_ref text NOT NULL CHECK (brief_ref ~ '^brf_[a-f0-9]{32}$'),
    check_id text NOT NULL CHECK (check_id ~ '^asc_[a-f0-9]{32}$'),
    verdict text NOT NULL CHECK (verdict IN
        ('SUPPORTS', 'CONTRADICTS', 'CHANGES', 'UNRELATED', 'UNCLEAR', 'FAILED')),
    failure_code text,
    finding_ref text,
    finding_quote text,
    assumption_quote text,
    explanation text,
    check_version text NOT NULL,
    model_provider text,
    model_id text,
    model_calls integer NOT NULL CHECK (model_calls BETWEEN 0 AND 10),
    cost_status text NOT NULL CHECK (cost_status IN ('KNOWN', 'UNKNOWN', 'NONE')),
    cost_usd numeric(14, 8),
    checked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, assumption_id, brief_ref),
    FOREIGN KEY (tenant_scope, owner_scope, assumption_id)
        REFERENCES pii.library_assumptions ON DELETE CASCADE
);

-- Extractions and checks reserve under the same Library answer limit as answers.
ALTER TABLE pii.library_answer_admissions
    DROP CONSTRAINT library_answer_admissions_answer_id_check;
ALTER TABLE pii.library_answer_admissions
    ADD CONSTRAINT library_answer_admissions_answer_id_check
        CHECK (answer_id ~ '^(ans|asx|asc)_[a-f0-9]{32}$');

INSERT INTO pii.schema_migrations(version) VALUES (74);
