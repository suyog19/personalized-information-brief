-- Ask My Knowledge answer limit (design: docs/architecture/library-answer-limit-v0.1.md).
-- Additive. An extra brake inside the installation's shared model ledger: it never
-- adds money, refills, extends, releases or settles a ledger charge. No text.

CREATE TABLE pii.library_answer_limit (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    max_calls integer NOT NULL CHECK (max_calls BETWEEN 0 AND 1000000),
    max_usd numeric(14, 6) NOT NULL CHECK (max_usd BETWEEN 0 AND 1000000),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_at timestamptz NOT NULL DEFAULT now(),
    updated_by text
);
INSERT INTO pii.library_answer_limit(max_calls, max_usd) VALUES (200, 10);

-- Append-only history of Admin changes.
CREATE TABLE pii.library_answer_limit_changes (
    change_no bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    changed_at timestamptz NOT NULL DEFAULT now(),
    changed_by text NOT NULL CHECK (length(changed_by) BETWEEN 1 AND 300),
    old_max_calls integer NOT NULL,
    old_max_usd numeric(14, 6) NOT NULL,
    new_max_calls integer NOT NULL,
    new_max_usd numeric(14, 6) NOT NULL,
    new_version integer NOT NULL
);

-- One row per admitted answer. RESERVED counts its worst case until settled; an
-- UNKNOWN (possibly charged, unreported) answer keeps its reservation forever.
-- Rows outlive deleted answers so usage can never shrink by deleting history.
CREATE TABLE pii.library_answer_admissions (
    answer_id text PRIMARY KEY CHECK (answer_id ~ '^ans_[a-f0-9]{32}$'),
    admitted_at timestamptz NOT NULL DEFAULT now(),
    reserved_calls integer NOT NULL CHECK (reserved_calls BETWEEN 1 AND 10),
    reserved_usd numeric(14, 8) NOT NULL CHECK (reserved_usd >= 0),
    status text NOT NULL DEFAULT 'RESERVED' CHECK (status IN ('RESERVED', 'SETTLED', 'UNKNOWN')),
    settled_calls integer CHECK (settled_calls BETWEEN 0 AND 10),
    settled_usd numeric(14, 8) CHECK (settled_usd >= 0),
    settled_at timestamptz,
    CHECK ((status = 'SETTLED') = (settled_calls IS NOT NULL AND settled_usd IS NOT NULL))
);

DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT, UPDATE ON pii.library_answer_limit TO pii_app;
        GRANT SELECT, INSERT ON pii.library_answer_limit_changes TO pii_app;
        GRANT SELECT, INSERT, UPDATE ON pii.library_answer_admissions TO pii_app;
    END IF;
END $$;

INSERT INTO pii.schema_migrations(version) VALUES (69);
