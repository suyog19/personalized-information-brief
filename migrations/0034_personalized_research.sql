-- Task advisory bindings and private derivations; no change to factual history authority.
CREATE TABLE pii.personal_research_bindings (
    owner_scope text NOT NULL,run_ref text NOT NULL,runtime_run_ref text NOT NULL,
    tracking_ref text NOT NULL,generation bigint,snapshot_ref text,
    context_fingerprint text NOT NULL,source_refs jsonb NOT NULL,expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE TRIGGER personal_research_binding_immutable BEFORE UPDATE OR DELETE
    ON pii.personal_research_bindings FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TABLE pii.personal_research_state (
    owner_scope text NOT NULL,run_ref text NOT NULL,state_ref text NOT NULL,body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref,state_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.personal_research_bindings
);
CREATE TRIGGER personal_research_state_immutable BEFORE UPDATE OR DELETE
    ON pii.personal_research_state FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();

CREATE FUNCTION pii.personal_research_live(p_owner text,p_run text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT NOT EXISTS(SELECT 1 FROM pii.personal_research_bindings b
        LEFT JOIN pii.research_runs r ON r.owner_scope=b.owner_scope AND r.run_ref=b.run_ref
        LEFT JOIN pii.tracking t ON t.owner_scope=b.owner_scope AND t.id=b.tracking_ref
        LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=b.owner_scope
        LEFT JOIN pii.user_knowledge_controls c
            ON c.owner_scope=g.owner_scope AND c.tenant_scope=g.tenant_scope
        WHERE b.owner_scope=p_owner AND b.run_ref=p_run
        AND (b.expires_at<=clock_timestamp() OR r.run_ref IS NULL OR t.id IS NULL
            OR r.expires_at<=clock_timestamp() OR r.revoked_at IS NOT NULL
            OR t.removed_at IS NOT NULL OR t.record->>'edit_token' IS DISTINCT FROM r.edit_token
            OR EXISTS(SELECT 1 FROM pii.research_source_permits p
                WHERE p.owner_scope=b.owner_scope AND p.run_ref=b.run_ref
                AND (p.body->>'expires_at')::timestamptz<=clock_timestamp())
            OR (b.generation IS NOT NULL AND
            (g.generation IS DISTINCT FROM b.generation
            OR c.personalization_enabled IS DISTINCT FROM true))
            OR EXISTS(SELECT 1 FROM pii.feedback_learning_evidence f
                WHERE f.owner_scope=b.owner_scope AND b.source_refs ? f.evidence_ref
                AND NOT pii.feedback_context_live(f.owner_scope,f.feedback_ref))))
$$;
CREATE FUNCTION pii.guard_personal_research_completion() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE expected text; approval text;
BEGIN
    SELECT l.body->'program'->>'personalization_approval_ref' INTO approval
        FROM pii.research_launches l WHERE l.owner_scope=NEW.owner_scope AND l.run_ref=NEW.run_ref;
    SELECT context_fingerprint INTO expected FROM pii.personal_research_bindings
        WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref;
    IF approval IS NOT NULL AND expected IS NULL THEN
        RAISE EXCEPTION 'personalized research binding required';
    END IF;
    IF expected IS NOT NULL THEN
        PERFORM 1 FROM pii.user_knowledge_generations WHERE owner_scope=NEW.owner_scope FOR UPDATE;
        IF NOT pii.personal_research_live(NEW.owner_scope,NEW.run_ref) OR
            (TG_TABLE_NAME='research_completions' AND
            NEW.body->'review'->>'personalization_context_fingerprint' IS DISTINCT FROM expected)
        THEN RAISE EXCEPTION 'personalized research review stale or mismatched'; END IF;
    ELSIF TG_TABLE_NAME='research_completions' AND
        NEW.body->'review'->>'personalization_context_fingerprint' IS NOT NULL THEN
        RAISE EXCEPTION 'unadmitted research personalization';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER personal_completion_fence BEFORE INSERT ON pii.research_completions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_personal_research_completion();
CREATE TRIGGER personal_final_fence BEFORE INSERT ON pii.final_briefs
    FOR EACH ROW EXECUTE FUNCTION pii.guard_personal_research_completion();
CREATE FUNCTION pii.fence_personal_research_operation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS(SELECT 1 FROM pii.personal_research_bindings b
        WHERE b.runtime_run_ref=NEW.run_id AND NOT pii.personal_research_live(b.owner_scope,b.run_ref))
    THEN NEW.record=jsonb_set(jsonb_set(NEW.record,'{result}','null'),'{request_snapshot}','null');
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER personal_research_operation_fence BEFORE INSERT OR UPDATE ON pii.operations
    FOR EACH ROW EXECUTE FUNCTION pii.fence_personal_research_operation();

CREATE FUNCTION pii.guard_personal_research_private() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NOT pii.personal_research_live(NEW.owner_scope,NEW.run_ref) THEN
        RAISE EXCEPTION 'personal research private derivation unavailable';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER personal_research_state_live BEFORE INSERT ON pii.personal_research_state
    FOR EACH ROW EXECUTE FUNCTION pii.guard_personal_research_private();
CREATE TRIGGER personal_research_event_live BEFORE INSERT ON pii.research_events
    FOR EACH ROW EXECUTE FUNCTION pii.guard_personal_research_private();

ALTER FUNCTION pii.purge_research_artifacts(text,text) RENAME TO purge_research_artifacts_v33;
CREATE TABLE pii.personal_research_retention_audit (
    owner_scope text NOT NULL,operation_ref text NOT NULL,purged_count integer NOT NULL,
    pending_count integer NOT NULL,created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,operation_ref)
);
INSERT INTO pii.personal_research_retention_audit SELECT * FROM pii.attention_retention_audit;
CREATE TRIGGER personal_research_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.personal_research_retention_audit
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();
CREATE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE n integer; pending integer; extra integer; total integer:=0;
BEGIN
    IF p_operation IS NULL OR btrim(p_operation)='' OR length(p_operation)>256 THEN
        RAISE EXCEPTION 'bounded operation required';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    RETURN QUERY SELECT a.purged_count,a.pending_count FROM pii.personal_research_retention_audit a
        WHERE a.owner_scope=p_owner AND a.operation_ref=p_operation;
    IF FOUND THEN RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    UPDATE pii.operations o SET record=jsonb_set(jsonb_set(o.record,'{result}','null'),
        '{request_snapshot}','null') FROM pii.personal_research_bindings b
        WHERE b.owner_scope=p_owner AND b.runtime_run_ref=o.run_id
        AND NOT pii.personal_research_live(b.owner_scope,b.run_ref)
        AND o.record->'result' IS DISTINCT FROM 'null'::jsonb;
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    DELETE FROM pii.personal_research_state s WHERE s.owner_scope=p_owner
        AND NOT pii.personal_research_live(s.owner_scope,s.run_ref);
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    DELETE FROM pii.research_events s WHERE s.owner_scope=p_owner
        AND NOT pii.personal_research_live(s.owner_scope,s.run_ref);
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    DELETE FROM pii.research_completions s WHERE s.owner_scope=p_owner
        AND NOT pii.personal_research_live(s.owner_scope,s.run_ref);
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    SELECT v.purged_count,v.pending_count INTO n,pending
        FROM pii.purge_research_artifacts_v33(p_owner,p_operation) v;
    INSERT INTO pii.personal_research_retention_audit VALUES(p_owner,p_operation,n+total,pending,now());
    RETURN QUERY SELECT n+total,pending;
END $$;
ALTER FUNCTION pii.purge_research_artifacts(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_research_artifacts_v33(text,text) FROM PUBLIC;
REVOKE ALL ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
GRANT SELECT ON pii.personal_research_bindings,pii.feedback_learning_evidence,
    pii.feedback_learning_origins TO pii_evidence_lifecycle;
GRANT SELECT,DELETE ON pii.personal_research_state TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.personal_research_retention_audit TO pii_evidence_lifecycle;
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.personal_research_bindings,pii.personal_research_state TO pii_app;
        REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v33(text,text) FROM pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (34);
