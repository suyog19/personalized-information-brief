-- Owner-approved Cluster 1 amendment: only final published snapshots survive edits.
-- Original research lifecycle, immutable admissions and historic evidence unchanged.
CREATE TABLE pii.final_briefs (
    owner_scope text NOT NULL,
    run_ref text NOT NULL,
    brief_ref text NOT NULL,
    tracking_ref text NOT NULL,
    fingerprint text NOT NULL,
    body jsonb NOT NULL,
    published_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),
    UNIQUE(owner_scope,brief_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs,
    FOREIGN KEY(owner_scope,tracking_ref) REFERENCES pii.tracking(owner_scope,id),
    CHECK(expires_at>published_at)
);
CREATE INDEX final_brief_history ON pii.final_briefs
    (owner_scope,tracking_ref,published_at DESC,brief_ref DESC);
CREATE TABLE pii.brief_compositions (
    owner_scope text NOT NULL,run_ref text NOT NULL,fingerprint text NOT NULL,body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
-- Non-content replay barrier for an explicit source-rights revocation.
CREATE TABLE pii.final_brief_revocations (
    owner_scope text NOT NULL,brief_ref text NOT NULL,revoked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,brief_ref)
);
CREATE FUNCTION pii.guard_final_revocation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP<>'INSERT' THEN RAISE EXCEPTION 'final revocation identity retained'; END IF;
    IF NOT EXISTS(SELECT 1 FROM pii.final_briefs b
        WHERE b.owner_scope=NEW.owner_scope AND b.brief_ref=NEW.brief_ref) THEN
        RAISE EXCEPTION 'final revocation requires a publication';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER final_revocation_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.final_brief_revocations FOR EACH ROW EXECUTE FUNCTION pii.guard_final_revocation();
CREATE FUNCTION pii.guard_final_brief() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r pii.research_runs;
BEGIN
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.run_ref);
    SELECT * INTO r FROM pii.research_runs
        WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref;
    IF r.tracking_ref IS DISTINCT FROM NEW.tracking_ref
       OR NEW.body->>'run_ref' IS DISTINCT FROM NEW.run_ref
       OR NEW.body->>'tracking_ref' IS DISTINCT FROM NEW.tracking_ref
       OR NEW.body->>'brief_ref' IS DISTINCT FROM NEW.brief_ref
       OR NEW.body->'intent'->>'canonical_ref' IS DISTINCT FROM r.canonical_ref
       OR (NEW.body->'intent'->>'canonical_version')::integer IS DISTINCT FROM r.canonical_version
       OR NEW.expires_at>r.expires_at OR NEW.expires_at<=clock_timestamp()
       OR (NEW.body->>'expires_at')::timestamptz IS DISTINCT FROM NEW.expires_at
       OR (NEW.body->>'published_at')::timestamptz IS DISTINCT FROM NEW.published_at
       OR NEW.body->'content' IS DISTINCT FROM
          NEW.body->'composition'->'attempts'->-1->'content'
       OR NEW.body->'composition'->>'disposition' IS DISTINCT FROM 'PUBLISHED'
       OR EXISTS(SELECT 1 FROM pii.final_brief_revocations v
          WHERE v.owner_scope=NEW.owner_scope AND v.brief_ref=NEW.brief_ref)
       OR NOT EXISTS(SELECT 1 FROM pii.brief_compositions c
          WHERE c.owner_scope=NEW.owner_scope AND c.run_ref=NEW.run_ref
          AND c.body=NEW.body->'composition')
       OR NOT EXISTS(SELECT 1 FROM pii.research_completions c
          WHERE c.owner_scope=NEW.owner_scope AND c.run_ref=NEW.run_ref
          AND c.body->>'disposition' IN ('SUPPORTED','QUALIFIED')) THEN
        RAISE EXCEPTION 'final publication lineage or eligibility invalid';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER final_brief_admission BEFORE INSERT ON pii.final_briefs
    FOR EACH ROW EXECUTE FUNCTION pii.guard_final_brief();
CREATE TRIGGER final_brief_immutable BEFORE UPDATE OR DELETE ON pii.final_briefs
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER brief_composition_admission BEFORE INSERT ON pii.brief_compositions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_artifact();
CREATE TRIGGER brief_composition_immutable BEFORE UPDATE OR DELETE ON pii.brief_compositions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();

-- Wrap, do not rewrite, the existing narrow owner purge. Final snapshots are
-- independent of edit revocations but never of removal or their rights deadline.
CREATE TABLE pii.final_brief_retention_audit (
    owner_scope text NOT NULL,operation_ref text NOT NULL,purged_count integer NOT NULL,
    pending_count integer NOT NULL,created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,operation_ref)
);
CREATE TRIGGER final_brief_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.final_brief_retention_audit
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();
ALTER FUNCTION pii.purge_research_artifacts(text,text) RENAME TO purge_research_artifacts_v17;
CREATE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE base_count integer; pending integer; extra integer:=0; c integer;
BEGIN
    IF p_operation IS NULL OR btrim(p_operation)='' OR length(p_operation)>256 THEN
        RAISE EXCEPTION 'bounded operation required';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    RETURN QUERY SELECT a.purged_count,a.pending_count FROM pii.final_brief_retention_audit a
        WHERE a.owner_scope=p_owner AND a.operation_ref=p_operation;
    IF FOUND THEN RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    DELETE FROM pii.final_briefs b USING pii.tracking t
        WHERE b.owner_scope=p_owner AND t.owner_scope=b.owner_scope AND t.id=b.tracking_ref
        AND (t.removed_at IS NOT NULL OR b.expires_at<=clock_timestamp()
             OR EXISTS(SELECT 1 FROM pii.final_brief_revocations v
                 WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref));
    GET DIAGNOSTICS c=ROW_COUNT; extra:=extra+c;
    DELETE FROM pii.brief_compositions b USING pii.research_runs r
        WHERE b.owner_scope=p_owner AND r.owner_scope=b.owner_scope AND r.run_ref=b.run_ref
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.runs x WHERE x.run_id=r.runtime_run_ref
            AND x.status IN ('CREATED','RUNNING','WAITING_FOR_USER'));
    GET DIAGNOSTICS c=ROW_COUNT; extra:=extra+c;
    SELECT v.purged_count,v.pending_count INTO base_count,pending
        FROM pii.purge_research_artifacts_v17(p_owner,p_operation) v;
    INSERT INTO pii.final_brief_retention_audit VALUES
        (p_owner,p_operation,base_count+extra,pending,now());
    RETURN QUERY SELECT base_count+extra,pending;
END $$;
GRANT SELECT,INSERT,UPDATE,DELETE ON pii.final_briefs,pii.brief_compositions,
    pii.final_brief_retention_audit TO pii_evidence_lifecycle;
GRANT SELECT ON pii.final_brief_revocations TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_research_artifacts(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v17(text,text) FROM pii_app;
        GRANT SELECT,INSERT ON pii.final_briefs,pii.brief_compositions,
            pii.final_brief_revocations TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (18);
