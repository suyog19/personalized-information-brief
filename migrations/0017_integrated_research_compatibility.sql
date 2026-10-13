-- Compatibility for local historical marker 16 that predates integrated research.
-- Existing migration identities and all prior research evidence remain untouched.
DO $compatibility17$
BEGIN
    IF to_regclass('pii.research_programs') IS NULL THEN
        EXECUTE $integrated_schema17$
-- Durable product commands and inspection/evaluation projections on the existing stack.
CREATE TABLE pii.research_programs (
    program_ref text PRIMARY KEY, fingerprint text NOT NULL, body jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(), lock_revision bigint NOT NULL DEFAULT 0
);
CREATE TABLE pii.research_uat_releases (
    program_ref text PRIMARY KEY REFERENCES pii.research_programs,
    approval_ref text NOT NULL, released_at timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER research_uat_release_immutable BEFORE UPDATE OR DELETE ON pii.research_uat_releases
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TABLE pii.research_launches (
    owner_scope text NOT NULL,run_ref text NOT NULL,program_ref text NOT NULL,
    fingerprint text NOT NULL,body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs,
    FOREIGN KEY(program_ref) REFERENCES pii.research_programs
);
CREATE TABLE pii.research_events (
    sequence bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_scope text NOT NULL,run_ref text NOT NULL,event_ref text NOT NULL,
    fingerprint text NOT NULL,body jsonb NOT NULL,
    UNIQUE(owner_scope,run_ref,event_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE TABLE pii.research_source_permits (
    owner_scope text NOT NULL,run_ref text NOT NULL,observation_ref text NOT NULL,
    body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref,observation_ref),
    FOREIGN KEY(owner_scope,run_ref,observation_ref) REFERENCES pii.research_observations
);
CREATE TABLE pii.research_completions (
    owner_scope text NOT NULL,run_ref text NOT NULL,fingerprint text NOT NULL,body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE TABLE pii.research_budget_operations (
    program_ref text NOT NULL,owner_scope text NOT NULL,run_ref text NOT NULL,
    operation_ref text NOT NULL,fingerprint text NOT NULL,
    reserved_usd numeric NOT NULL CHECK(reserved_usd>=0),
    actual_usd numeric CHECK(actual_usd>=0),created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(program_ref,owner_scope,run_ref,operation_ref),
    FOREIGN KEY(program_ref) REFERENCES pii.research_programs,
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE FUNCTION pii.guard_research_program_identity() RETURNS trigger
LANGUAGE plpgsql AS $$ BEGIN
    IF TG_OP='DELETE' THEN RAISE EXCEPTION 'research programme identity is immutable'; END IF;
    IF (to_jsonb(NEW)-'lock_revision') IS DISTINCT FROM (to_jsonb(OLD)-'lock_revision') THEN
        RAISE EXCEPTION 'research programme approval cannot be replaced';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER research_program_identity BEFORE UPDATE OR DELETE ON pii.research_programs
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_program_identity();
CREATE FUNCTION pii.guard_research_budget_identity() RETURNS trigger
LANGUAGE plpgsql AS $$ BEGIN
    IF TG_OP='DELETE' THEN RAISE EXCEPTION 'research charge identity is retained'; END IF;
    IF TG_OP='INSERT' THEN
        IF NEW.actual_usd IS NOT NULL THEN RAISE EXCEPTION 'reserve before settlement'; END IF;
    ELSIF (to_jsonb(NEW)-'actual_usd') IS DISTINCT FROM (to_jsonb(OLD)-'actual_usd')
        OR (OLD.actual_usd IS NOT NULL AND NEW.actual_usd IS DISTINCT FROM OLD.actual_usd) THEN
        RAISE EXCEPTION 'research charge identity and known amount are immutable';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER research_budget_identity BEFORE INSERT OR UPDATE OR DELETE
    ON pii.research_budget_operations
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_budget_identity();
CREATE INDEX research_events_read ON pii.research_events(owner_scope,run_ref,sequence);
CREATE TABLE pii.research_workbench_retention_audit (
    owner_scope text NOT NULL,operation_ref text NOT NULL,purged_count integer NOT NULL,
    pending_count integer NOT NULL,created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,operation_ref)
);
CREATE TRIGGER research_workbench_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.research_workbench_retention_audit
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();
CREATE TRIGGER research_launch_immutable BEFORE UPDATE OR DELETE ON pii.research_launches
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER research_event_immutable BEFORE UPDATE OR DELETE ON pii.research_events
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER research_permit_immutable BEFORE UPDATE OR DELETE ON pii.research_source_permits
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER research_completion_immutable BEFORE UPDATE OR DELETE ON pii.research_completions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER research_launch_admission BEFORE INSERT ON pii.research_launches
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_artifact();
CREATE TRIGGER research_event_admission BEFORE INSERT ON pii.research_events
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_artifact();
CREATE TRIGGER research_permit_admission BEFORE INSERT ON pii.research_source_permits
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_artifact();
CREATE TRIGGER research_completion_admission BEFORE INSERT ON pii.research_completions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_artifact();

-- Extend the existing narrow purge; retain only admission/budget identities needed
-- to prevent resurrection and account for uncertain charges. No source text there.
ALTER FUNCTION pii.purge_research_artifacts(text,text) RENAME TO purge_research_artifacts_v15;
CREATE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE base_count integer; pending integer; extra integer:=0; c integer;
BEGIN
    IF p_operation IS NULL OR btrim(p_operation)='' OR length(p_operation)>256 THEN
        RAISE EXCEPTION 'bounded operation required';
    END IF;
    -- The original function retains its immutable receipt and locking discipline.
    -- Child rows must be removed before its observation deletion (FK closure).
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    RETURN QUERY SELECT a.purged_count,a.pending_count
        FROM pii.research_workbench_retention_audit a
        WHERE a.owner_scope=p_owner AND a.operation_ref=p_operation;
    IF FOUND THEN RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    UPDATE pii.research_runs r SET revoked_at=coalesce(r.revoked_at,now())
        WHERE r.owner_scope=p_owner AND (r.expires_at<=clock_timestamp() OR EXISTS(
            SELECT 1 FROM pii.research_source_permits s WHERE s.owner_scope=r.owner_scope
            AND s.run_ref=r.run_ref AND (s.body->>'expires_at')::timestamptz<=clock_timestamp())
            OR EXISTS(SELECT 1 FROM pii.research_launches l WHERE l.owner_scope=r.owner_scope
            AND l.run_ref=r.run_ref AND (l.body->'program'->>'expires_at')::timestamptz<=clock_timestamp()));
    -- Preserve a known fee even if the worker lost acknowledgement before the
    -- aggregate settlement. Removing its source-bearing Runtime receipt must
    -- never replenish the programme or erase a tariff-overrun freeze.
    UPDATE pii.research_budget_operations b SET actual_usd=
        (o.record->'usage'->>'cost_usd')::numeric
        FROM pii.research_runs r JOIN pii.operations o ON o.run_id=r.runtime_run_ref
        WHERE b.owner_scope=p_owner AND b.owner_scope=r.owner_scope AND b.run_ref=r.run_ref
        AND o.operation_ref=b.operation_ref AND o.fingerprint=b.fingerprint
        AND b.actual_usd IS NULL AND o.record->>'status' IN ('SUCCEEDED','FAILED')
        AND jsonb_typeof(o.record->'usage'->'cost_usd')='number';
    DELETE FROM pii.research_source_permits s USING pii.research_runs r
        WHERE s.owner_scope=p_owner AND s.owner_scope=r.owner_scope AND s.run_ref=r.run_ref
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.runs x WHERE x.run_id=r.runtime_run_ref
            AND x.status IN ('CREATED','RUNNING','WAITING_FOR_USER'));
    GET DIAGNOSTICS c=ROW_COUNT; extra:=extra+c;
    DELETE FROM pii.research_completions s USING pii.research_runs r
        WHERE s.owner_scope=p_owner AND s.owner_scope=r.owner_scope AND s.run_ref=r.run_ref
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.runs x WHERE x.run_id=r.runtime_run_ref
            AND x.status IN ('CREATED','RUNNING','WAITING_FOR_USER'));
    GET DIAGNOSTICS c=ROW_COUNT; extra:=extra+c;
    DELETE FROM pii.research_events s USING pii.research_runs r
        WHERE s.owner_scope=p_owner AND s.owner_scope=r.owner_scope AND s.run_ref=r.run_ref
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.runs x WHERE x.run_id=r.runtime_run_ref
            AND x.status IN ('CREATED','RUNNING','WAITING_FOR_USER'));
    GET DIAGNOSTICS c=ROW_COUNT; extra:=extra+c;
    SELECT v.purged_count,v.pending_count INTO base_count,pending
        FROM pii.purge_research_artifacts_v15(p_owner,p_operation) v;
    -- Rights-driven revocation also expires source-bearing technical copies now,
    -- using the existing controlled lifecycle authority and its own stable receipt.
    PERFORM pii.purge_expired_evidence(p_owner,
        'research-copies:'||md5(p_operation));
    INSERT INTO pii.research_workbench_retention_audit VALUES
        (p_owner,p_operation,base_count+extra,pending,now());
    RETURN QUERY SELECT base_count+extra,pending;
END $$;
GRANT SELECT,INSERT,UPDATE,DELETE ON pii.research_events,pii.research_source_permits,
    pii.research_completions,pii.research_launches,pii.research_workbench_retention_audit
    TO pii_evidence_lifecycle;
GRANT SELECT,UPDATE(actual_usd) ON pii.research_budget_operations TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_research_artifacts(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v15(text,text) FROM pii_app;
    END IF;
END $$;


$integrated_schema17$;
    ELSE
        IF to_regclass('pii.research_uat_releases') IS NULL
            OR to_regclass('pii.research_launches') IS NULL
            OR to_regclass('pii.research_events') IS NULL
            OR to_regclass('pii.research_source_permits') IS NULL
            OR to_regclass('pii.research_completions') IS NULL
            OR to_regclass('pii.research_budget_operations') IS NULL
            OR to_regclass('pii.research_workbench_retention_audit') IS NULL
            OR to_regprocedure('pii.purge_research_artifacts_v15(text,text)') IS NULL THEN
            RAISE EXCEPTION 'incomplete integrated research schema requires explicit repair';
        END IF;
    END IF;
END
$compatibility17$;
INSERT INTO pii.schema_migrations(version) VALUES (17);