-- Assumption Watch settings (Ask My Knowledge 2c). Owner-chosen timing, pause and
-- end date per watched statement, owner preferences, and an installation-wide
-- monthly cap on comparisons inside the Ask My Knowledge limit.

ALTER TABLE pii.library_assumptions
    -- How often the followed item made from the approved words searches; part of
    -- the words sent to intent formation ("Every week, keep me informed ...").
    ADD COLUMN search_cadence text
        CHECK (search_cadence IS NULL OR search_cadence IN ('DAILY', 'WEEKLY', 'MONTHLY')),
    -- IMMEDIATE compares every new brief; DAILY/WEEKLY compare only the newest brief,
    -- at most once a day/week.
    ADD COLUMN compare_cadence text NOT NULL DEFAULT 'IMMEDIATE'
        CHECK (compare_cadence IN ('IMMEDIATE', 'DAILY', 'WEEKLY')),
    ADD COLUMN paused boolean NOT NULL DEFAULT false,
    -- Last day on which briefs are compared; also stated to intent formation.
    ADD COLUMN watch_until date,
    -- After a resume, only the newest brief published meanwhile is compared; older
    -- ones (published at or before briefs_after) are never compared.
    ADD COLUMN resume_pending boolean NOT NULL DEFAULT false,
    ADD COLUMN briefs_after timestamptz,
    ADD COLUMN last_compared_at timestamptz;

CREATE TABLE pii.library_assumption_preferences (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    paused_all boolean NOT NULL DEFAULT false,
    -- Beside a brief, show supporting results only on request.
    alert_only_challenged boolean NOT NULL DEFAULT true,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope)
);

-- Comparisons (automatic and "Check now") may use at most this much per calendar
-- month (UTC), counted from their admissions; never more than the answer limit.
CREATE TABLE pii.library_assumption_limit (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    max_usd_month numeric(14, 6) NOT NULL CHECK (max_usd_month BETWEEN 0 AND 1000000),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    updated_at timestamptz NOT NULL DEFAULT now(),
    updated_by text
);
INSERT INTO pii.library_assumption_limit(max_usd_month) VALUES (1);

CREATE TABLE pii.library_assumption_limit_changes (
    change_no bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    changed_at timestamptz NOT NULL DEFAULT now(),
    changed_by text NOT NULL CHECK (length(changed_by) BETWEEN 1 AND 300),
    old_max_usd_month numeric(14, 6) NOT NULL,
    new_max_usd_month numeric(14, 6) NOT NULL,
    new_version integer NOT NULL
);

DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE ALL ON pii.library_assumption_limit, pii.library_assumption_limit_changes
            FROM pii_app, PUBLIC;
        GRANT SELECT, UPDATE ON pii.library_assumption_limit TO pii_app;
        GRANT SELECT, INSERT ON pii.library_assumption_limit_changes TO pii_app;
        GRANT SELECT, INSERT, UPDATE ON pii.library_assumption_preferences TO pii_app;
    END IF;
END $$;

INSERT INTO pii.schema_migrations(version) VALUES (75);
