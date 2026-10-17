-- Attention artifacts inherit existing owner, source and private-knowledge lifecycle.
-- No new caller, role, platform permission, retention exemption or scheduler.
CREATE TABLE pii.attention_epochs (
    owner_scope text PRIMARY KEY, epoch bigint NOT NULL DEFAULT 0 CHECK(epoch>=0)
);
CREATE TABLE pii.attention_admissions (
    owner_scope text NOT NULL, decision_ref text NOT NULL, request_fingerprint text NOT NULL,
    context_fingerprint text NOT NULL, epoch bigint NOT NULL, runtime_run_ref text NOT NULL,
    expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,decision_ref), FOREIGN KEY(runtime_run_ref) REFERENCES pii.runs
);
CREATE TABLE pii.attention_dependencies (
    owner_scope text NOT NULL, decision_ref text NOT NULL, run_ref text NOT NULL,
    tracking_ref text NOT NULL, edit_token text NOT NULL, generation bigint,
    PRIMARY KEY(owner_scope,decision_ref,run_ref),
    FOREIGN KEY(owner_scope,decision_ref) REFERENCES pii.attention_admissions,
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE TABLE pii.attention_decisions (
    owner_scope text NOT NULL, decision_ref text NOT NULL, fingerprint text NOT NULL,
    controls jsonb NOT NULL, PRIMARY KEY(owner_scope,decision_ref),
    FOREIGN KEY(owner_scope,decision_ref) REFERENCES pii.attention_admissions
);
CREATE TABLE pii.attention_private (
    owner_scope text NOT NULL, decision_ref text NOT NULL, body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,decision_ref),
    FOREIGN KEY(owner_scope,decision_ref) REFERENCES pii.attention_admissions
);
CREATE TABLE pii.attention_transitions (
    owner_scope text NOT NULL, commitment_ref text NOT NULL, version integer NOT NULL,
    body jsonb NOT NULL, PRIMARY KEY(owner_scope,commitment_ref,version),
    CHECK(version>0 AND (body->>'version')::integer=version)
);
CREATE INDEX attention_tracking ON pii.attention_transitions(owner_scope,(body->>'tracking_ref'));
CREATE TABLE pii.attention_feedback (
    owner_scope text NOT NULL, feedback_ref text NOT NULL, brief_ref text NOT NULL,
    run_ref text NOT NULL, fingerprint text NOT NULL, body jsonb NOT NULL,
    expires_at timestamptz NOT NULL, PRIMARY KEY(owner_scope,feedback_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);

CREATE FUNCTION pii.attention_live(p_owner text,p_decision text) RETURNS boolean
LANGUAGE sql STABLE AS $$
    SELECT EXISTS(SELECT 1 FROM pii.attention_admissions a JOIN pii.runs r
        ON r.run_id=a.runtime_run_ref AND r.owner_scope=a.owner_scope
        WHERE a.owner_scope=p_owner AND a.decision_ref=p_decision
        AND a.expires_at>statement_timestamp())
    AND EXISTS(SELECT 1 FROM pii.attention_dependencies d
        WHERE d.owner_scope=p_owner AND d.decision_ref=p_decision)
    AND NOT EXISTS(SELECT 1 FROM pii.attention_dependencies d
        JOIN pii.research_runs r ON r.owner_scope=d.owner_scope AND r.run_ref=d.run_ref
        JOIN pii.tracking t ON t.owner_scope=d.owner_scope AND t.id=d.tracking_ref
        LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=d.owner_scope
        LEFT JOIN pii.user_knowledge_controls c
          ON c.owner_scope=g.owner_scope AND c.tenant_scope=g.tenant_scope
        WHERE d.owner_scope=p_owner AND d.decision_ref=p_decision
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=statement_timestamp()
          OR t.removed_at IS NOT NULL OR t.record->>'edit_token'<>d.edit_token
          OR NOT pii.world_context_live(d.owner_scope,d.run_ref)
          OR EXISTS(SELECT 1 FROM pii.research_source_permits p
            WHERE p.owner_scope=d.owner_scope AND p.run_ref=d.run_ref
              AND (p.body->>'expires_at')::timestamptz<=statement_timestamp())
          OR (d.generation IS NOT NULL AND
            (g.generation IS DISTINCT FROM d.generation OR c.personalization_enabled IS DISTINCT FROM true))))
$$;
CREATE FUNCTION pii.guard_attention_private() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NOT pii.attention_live(NEW.owner_scope,NEW.decision_ref)
       OR NEW.body->>'decision_ref' IS DISTINCT FROM NEW.decision_ref THEN
        RAISE EXCEPTION 'attention context unavailable';
    END IF;
    RETURN NEW;
END $$;
CREATE FUNCTION pii.guard_attention_decision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE p jsonb;
BEGIN
    SELECT body INTO p FROM pii.attention_private WHERE owner_scope=NEW.owner_scope
        AND decision_ref=NEW.decision_ref;
    IF p IS NULL OR p->>'version' IS DISTINCT FROM 'attention-v0.1'
       OR p->>'review_version' IS DISTINCT FROM 'attention-review-v0.1'
       OR p->'review'->>'verdict' IS DISTINCT FROM 'ACCEPT'
       OR EXISTS(SELECT 1 FROM jsonb_array_elements(p->'review'->'objections') o
                 WHERE o->>'severity' IN ('MATERIAL','CRITICAL'))
       OR NOT EXISTS(SELECT 1 FROM pii.attention_admissions a WHERE a.owner_scope=NEW.owner_scope
         AND a.decision_ref=NEW.decision_ref AND a.context_fingerprint=p->>'context_fingerprint') THEN
        RAISE EXCEPTION 'attention decision lacks independently accepted admission';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER attention_decision_admission BEFORE INSERT ON pii.attention_decisions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_attention_decision();
CREATE TRIGGER attention_private_admission BEFORE INSERT ON pii.attention_private
    FOR EACH ROW EXECUTE FUNCTION pii.guard_attention_private();
CREATE TRIGGER attention_private_immutable BEFORE UPDATE OR DELETE ON pii.attention_private
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER attention_admission_immutable BEFORE UPDATE OR DELETE ON pii.attention_admissions
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER attention_dependency_immutable BEFORE UPDATE OR DELETE ON pii.attention_dependencies
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER attention_decision_immutable BEFORE UPDATE OR DELETE ON pii.attention_decisions
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER attention_transition_immutable BEFORE UPDATE OR DELETE ON pii.attention_transitions
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER attention_feedback_immutable BEFORE UPDATE OR DELETE ON pii.attention_feedback
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();

-- Edit/removal resolves execution authority in the same tracking transaction.
-- The original commitment identity/history remains non-content audit evidence.
CREATE FUNCTION pii.attention_tracking_lifecycle() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE c record; next_state text; next_resolution text; next_body jsonb;
BEGIN
    IF NEW.removed_at IS NULL AND NEW.record->>'edit_token'=OLD.record->>'edit_token' THEN
        RETURN NEW;
    END IF;
    UPDATE pii.attention_epochs SET epoch=epoch+1 WHERE owner_scope=NEW.owner_scope;
    next_state:=CASE WHEN NEW.removed_at IS NOT NULL THEN 'CANCELLED' ELSE 'SUPERSEDED' END;
    next_resolution:=CASE WHEN NEW.removed_at IS NOT NULL THEN 'USER_CANCELLED' ELSE 'VERSION_CHANGED' END;
    FOR c IN SELECT DISTINCT ON(commitment_ref) * FROM pii.attention_transitions
        WHERE owner_scope=NEW.owner_scope AND body->>'tracking_ref'=NEW.id
        ORDER BY commitment_ref,version DESC
    LOOP
        IF c.body->>'state' IN ('OPEN','BLOCKED') THEN
            next_body:=c.body||jsonb_build_object('version',c.version+1,'state',next_state,
                                                 'resolution',next_resolution);
            INSERT INTO pii.attention_transitions VALUES(NEW.owner_scope,c.commitment_ref,c.version+1,next_body);
        END IF;
    END LOOP;
    RETURN NEW;
END $$;
CREATE TRIGGER attention_tracking_fence AFTER UPDATE OF record,removed_at ON pii.tracking
    FOR EACH ROW EXECUTE FUNCTION pii.attention_tracking_lifecycle();

-- A late provider acknowledgement may still settle usage, but never resurrect
-- a revoked private output. Status, attribution and financial usage are preserved.
CREATE FUNCTION pii.fence_attention_operation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS(SELECT 1 FROM pii.attention_admissions a
        WHERE a.runtime_run_ref=NEW.run_id
        AND NEW.operation_ref IN (a.decision_ref||':propose',a.decision_ref||':review')
        AND NOT pii.attention_live(a.owner_scope,a.decision_ref)) THEN
        NEW.record=jsonb_set(jsonb_set(NEW.record,'{result}','null'),'{request_snapshot}','null');
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER attention_operation_fence BEFORE INSERT OR UPDATE ON pii.operations
    FOR EACH ROW EXECUTE FUNCTION pii.fence_attention_operation();

ALTER FUNCTION pii.purge_research_artifacts(text,text) RENAME TO purge_research_artifacts_v26;
CREATE TABLE pii.attention_retention_audit (
    owner_scope text NOT NULL, operation_ref text NOT NULL, purged_count integer NOT NULL,
    pending_count integer NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,operation_ref)
);
-- Preserve outcomes of already completed purge commands across the wrapper version.
INSERT INTO pii.attention_retention_audit
    SELECT owner_scope,operation_ref,purged_count,pending_count,created_at
    FROM pii.world_retention_audit;
CREATE TRIGGER attention_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.attention_retention_audit FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();
CREATE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE n integer; pending integer; extra integer; total integer:=0;
BEGIN
    IF p_operation IS NULL OR btrim(p_operation)='' OR length(p_operation)>256 THEN
        RAISE EXCEPTION 'bounded operation required';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    RETURN QUERY SELECT a.purged_count,a.pending_count FROM pii.attention_retention_audit a
        WHERE a.owner_scope=p_owner AND a.operation_ref=p_operation;
    IF FOUND THEN RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    DELETE FROM pii.attention_private p WHERE p.owner_scope=p_owner
        AND NOT pii.attention_live(p.owner_scope,p.decision_ref);
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    UPDATE pii.operations o SET record=jsonb_set(jsonb_set(o.record,'{result}','null'),
        '{request_snapshot}','null') FROM pii.attention_admissions a
        WHERE a.owner_scope=p_owner AND a.runtime_run_ref=o.run_id
        AND o.operation_ref IN (a.decision_ref||':propose',a.decision_ref||':review')
        AND NOT pii.attention_live(a.owner_scope,a.decision_ref)
        AND o.record->'result' IS DISTINCT FROM 'null'::jsonb;
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    DELETE FROM pii.attention_feedback f WHERE f.owner_scope=p_owner AND
        (f.expires_at<=clock_timestamp() OR NOT EXISTS(SELECT 1 FROM pii.final_briefs b
          JOIN pii.tracking t ON t.owner_scope=b.owner_scope AND t.id=b.tracking_ref
          WHERE b.owner_scope=f.owner_scope AND b.brief_ref=f.brief_ref AND t.removed_at IS NULL
          AND b.expires_at>clock_timestamp() AND NOT EXISTS(SELECT 1 FROM pii.final_brief_revocations v
            WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref)));
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    SELECT v.purged_count,v.pending_count INTO n,pending
      FROM pii.purge_research_artifacts_v26(p_owner,p_operation) v;
    INSERT INTO pii.attention_retention_audit VALUES(p_owner,p_operation,n+total,pending,now());
    RETURN QUERY SELECT n+total,pending;
END $$;
GRANT SELECT,DELETE ON pii.attention_private,pii.attention_feedback TO pii_evidence_lifecycle;
GRANT SELECT ON pii.attention_admissions,pii.attention_dependencies,
    pii.user_knowledge_generations,pii.user_knowledge_controls TO pii_evidence_lifecycle;
GRANT UPDATE ON pii.operations TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.attention_retention_audit TO pii_evidence_lifecycle;
-- Tracking expiry/removal already runs under this NOLOGIN lifecycle authority;
-- its trigger must be able to append the corresponding non-content resolutions.
GRANT SELECT,UPDATE ON pii.attention_epochs TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.attention_transitions TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_research_artifacts(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.attention_admissions,pii.attention_dependencies,
          pii.attention_decisions,pii.attention_private,pii.attention_transitions,
          pii.attention_feedback TO pii_app;
        GRANT SELECT,INSERT,UPDATE ON pii.attention_epochs TO pii_app;
        REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v26(text,text) FROM pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(27);
