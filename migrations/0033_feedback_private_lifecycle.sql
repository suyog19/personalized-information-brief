-- Extend existing private derivation rules; immutable factual publications stay separate.
CREATE FUNCTION pii.feedback_context_live(p_owner text,p_feedback text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT EXISTS(SELECT 1 FROM pii.feedback_learning_origins o
        JOIN pii.attention_feedback f USING(owner_scope,feedback_ref)
        JOIN pii.final_briefs b ON b.owner_scope=f.owner_scope AND b.brief_ref=f.brief_ref
        JOIN pii.tracking t ON t.owner_scope=o.owner_scope AND t.id=o.tracking_ref
        WHERE o.owner_scope=p_owner AND o.feedback_ref=p_feedback
        AND t.removed_at IS NULL AND t.record->>'edit_token'=o.edit_token
        AND t.record->>'canonical_ref'=o.canonical_ref
        AND (t.record->>'canonical_version')::integer=o.canonical_version
        AND b.tracking_ref=o.tracking_ref AND b.run_ref=f.run_ref
        AND b.expires_at>clock_timestamp() AND f.expires_at>clock_timestamp()
        AND NOT EXISTS(SELECT 1 FROM pii.final_brief_revocations v
            WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref)
        AND NOT EXISTS(SELECT 1 FROM pii.evidence_revocations v
            WHERE v.owner_scope=o.owner_scope AND v.evidence_ref=o.feedback_ref)
        AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(b.body->'permits') p
            WHERE (p->>'expires_at')::timestamptz<=clock_timestamp()))
$$;

CREATE TABLE pii.feedback_private_dependencies (
    owner_scope text NOT NULL,run_id text NOT NULL,feedback_ref text NOT NULL,
    generation bigint,learning_required boolean NOT NULL,
    PRIMARY KEY(owner_scope,run_id,feedback_ref)
);
CREATE TRIGGER feedback_private_dependency_immutable BEFORE UPDATE OR DELETE
    ON pii.feedback_private_dependencies FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.feedback_private_dependencies TO pii_app;
    END IF;
END $$;

CREATE FUNCTION pii.bind_feedback_private_run() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.record->>'agent_definition'='feedback-understanding-v0.1' THEN
        INSERT INTO pii.feedback_private_dependencies VALUES
            (NEW.owner_scope,NEW.run_id,NEW.record->'working_state'->>'feedback_ref',
             (SELECT generation FROM pii.user_knowledge_generations WHERE owner_scope=NEW.owner_scope),false);
    ELSIF NEW.record->>'agent_definition'='knowledge-learning-v0.1' THEN
        INSERT INTO pii.feedback_private_dependencies
            SELECT NEW.owner_scope,NEW.run_id,f.feedback_ref,
                (NEW.record->'working_state'->>'expected_generation')::bigint,true
            FROM pii.feedback_learning_evidence f
            WHERE f.owner_scope=NEW.owner_scope AND f.evidence_ref IN
                (SELECT jsonb_array_elements_text(NEW.record->'working_state'->'evidence_refs'))
            ON CONFLICT DO NOTHING;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER bind_feedback_private AFTER INSERT ON pii.runs
    FOR EACH ROW EXECUTE FUNCTION pii.bind_feedback_private_run();

CREATE FUNCTION pii.feedback_private_live(p_owner text,p_run text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT NOT EXISTS(SELECT 1 FROM pii.feedback_private_dependencies d
        LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=d.owner_scope
        WHERE d.owner_scope=p_owner AND d.run_id=p_run
        AND (NOT pii.feedback_context_live(d.owner_scope,d.feedback_ref)
            OR (d.generation IS NOT NULL AND (
                g.generation IS DISTINCT FROM d.generation
                OR (d.learning_required AND NOT pii.feedback_origin_live(
                    d.owner_scope,d.feedback_ref))))))
$$;
CREATE FUNCTION pii.fence_feedback_private_operation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS(SELECT 1 FROM pii.feedback_private_dependencies d
        WHERE d.run_id=NEW.run_id AND NOT pii.feedback_private_live(d.owner_scope,d.run_id)) THEN
        NEW.record=jsonb_set(jsonb_set(NEW.record,'{result}','null'),'{request_snapshot}','null');
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER feedback_operation_fence BEFORE INSERT OR UPDATE ON pii.operations
    FOR EACH ROW EXECUTE FUNCTION pii.fence_feedback_private_operation();

ALTER FUNCTION pii.purge_expired_evidence(text,text) RENAME TO purge_expired_evidence_v32;
CREATE TABLE pii.feedback_retention_audit (
    owner_scope text NOT NULL,operation_ref text NOT NULL,purged_count integer NOT NULL,
    pending_count integer NOT NULL,created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,operation_ref)
);
INSERT INTO pii.feedback_retention_audit
    SELECT owner_scope,operation_ref,purged_count,0,created_at FROM pii.retention_audit;
CREATE TRIGGER feedback_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.feedback_retention_audit FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();
CREATE FUNCTION pii.purge_expired_evidence(p_owner text,p_operation text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE prior integer; extra integer; total integer:=0;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    SELECT purged_count INTO prior FROM pii.feedback_retention_audit
        WHERE owner_scope=p_owner AND operation_ref=p_operation;
    IF FOUND THEN RETURN prior; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    UPDATE pii.learning_evidence_admission a SET revoked=true
        WHERE a.owner_scope=p_owner AND NOT pii.learning_origin_live(a.owner_scope,a.evidence_ref);
    UPDATE pii.operations o SET record=jsonb_set(jsonb_set(o.record,'{result}','null'),
        '{request_snapshot}','null') WHERE EXISTS(SELECT 1 FROM pii.feedback_private_dependencies d
        WHERE d.owner_scope=p_owner AND d.run_id=o.run_id
        AND NOT pii.feedback_private_live(d.owner_scope,d.run_id));
    -- Source loss withholds the whole affected understanding, never a guessed paraphrase.
    INSERT INTO pii.user_knowledge_deleted(tenant_scope,owner_scope,narrative_id)
        SELECT n.tenant_scope,n.owner_scope,n.narrative_id FROM pii.user_knowledge_narratives n
        WHERE n.owner_scope=p_owner AND EXISTS(SELECT 1 FROM pii.feedback_learning_evidence f
            WHERE f.owner_scope=p_owner AND n.evidence_refs ? f.evidence_ref
            AND NOT pii.feedback_context_live(f.owner_scope,f.feedback_ref)) ON CONFLICT DO NOTHING;
    DELETE FROM pii.user_knowledge_narratives n WHERE n.owner_scope=p_owner
        AND EXISTS(SELECT 1 FROM pii.user_knowledge_deleted d WHERE d.owner_scope=n.owner_scope
            AND d.tenant_scope=n.tenant_scope AND d.narrative_id=n.narrative_id);
    GET DIAGNOSTICS extra=ROW_COUNT; total:=total+extra;
    IF extra>0 THEN
        UPDATE pii.user_knowledge_generations SET generation=generation+1
            WHERE owner_scope=p_owner;
    END IF;
    DELETE FROM pii.user_knowledge_history n WHERE n.owner_scope=p_owner
        AND EXISTS(SELECT 1 FROM pii.feedback_learning_evidence f
            WHERE f.owner_scope=p_owner AND n.body->'evidence_refs' ? f.evidence_ref
            AND NOT pii.feedback_context_live(f.owner_scope,f.feedback_ref));
    prior:=pii.purge_expired_evidence_v32(p_owner,p_operation)+total;
    INSERT INTO pii.feedback_retention_audit VALUES(p_owner,p_operation,prior,0,now());
    RETURN prior;
END $$;
REVOKE ALL ON FUNCTION pii.purge_expired_evidence_v32(text,text) FROM PUBLIC;
ALTER FUNCTION pii.purge_expired_evidence(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_expired_evidence(text,text) FROM PUBLIC;
GRANT SELECT ON pii.feedback_learning_origins,pii.feedback_learning_evidence,
    pii.feedback_private_dependencies,pii.attention_feedback,pii.final_briefs,
    pii.final_brief_revocations,pii.research_source_permits TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.user_knowledge_deleted TO pii_evidence_lifecycle;
GRANT SELECT,DELETE ON pii.user_knowledge_narratives TO pii_evidence_lifecycle;
GRANT UPDATE ON pii.user_knowledge_generations TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.feedback_retention_audit TO pii_evidence_lifecycle;
INSERT INTO pii.schema_migrations(version) VALUES (33);
