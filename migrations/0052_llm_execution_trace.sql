-- DEV diagnostic data only. Composition, not this schema, enables DEV capture.
CREATE TABLE pii.llm_trace_settings (
    singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
    enabled boolean NOT NULL DEFAULT true, version bigint NOT NULL DEFAULT 0
);
INSERT INTO pii.llm_trace_settings(singleton) VALUES(true);
CREATE TABLE pii.llm_trace_setting_audit (
    version bigint PRIMARY KEY, actor text NOT NULL, tenant_id text,
    enabled boolean NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER immutable_llm_trace_setting_audit BEFORE UPDATE OR DELETE
ON pii.llm_trace_setting_audit FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TABLE pii.llm_trace_invocations (
    trace_id text PRIMARY KEY, owner_scope text NOT NULL, principal jsonb NOT NULL,
    runtime_run_ref text NOT NULL, conversation_id text NOT NULL,
    tracking_ref text, research_run_ref text, operation_ref text NOT NULL,
    prompt_version text NOT NULL, schema_version text NOT NULL,
    versions jsonb NOT NULL DEFAULT '{}'::jsonb,
    request_fingerprint text, generation bigint, controls_revision bigint, restore_epoch text,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    expires_at timestamptz NOT NULL DEFAULT clock_timestamp()+interval '30 days'
);
CREATE INDEX llm_trace_owner_run ON pii.llm_trace_invocations(owner_scope,runtime_run_ref);
CREATE INDEX llm_trace_tracking ON pii.llm_trace_invocations(owner_scope,tracking_ref,created_at);
CREATE TABLE pii.llm_trace_dependency_refs (
    trace_id text NOT NULL REFERENCES pii.llm_trace_invocations(trace_id),
    run_ref text NOT NULL, PRIMARY KEY(trace_id,run_ref)
);
CREATE TABLE pii.llm_trace_evidence_refs (
    trace_id text NOT NULL REFERENCES pii.llm_trace_invocations(trace_id),
    kind text NOT NULL CHECK(kind IN ('conversation','context','learning')),
    evidence_ref text NOT NULL, PRIMARY KEY(trace_id,kind,evidence_ref)
);
CREATE FUNCTION pii.llm_trace_evidence_dependencies(p_trace text)
RETURNS TABLE(kind text,evidence_ref text) LANGUAGE sql STABLE AS $$
    SELECT 'conversation',e.evidence_ref FROM pii.llm_trace_invocations t
    JOIN pii.evidence e ON e.owner_scope=t.owner_scope AND e.conversation_id=t.conversation_id
    WHERE t.trace_id=p_trace
    UNION
    SELECT 'context',item->>'evidence_ref' FROM pii.llm_trace_invocations t
    JOIN pii.operations o ON o.run_id=t.runtime_run_ref
    CROSS JOIN LATERAL jsonb_array_elements(CASE
        WHEN jsonb_typeof(o.record->'result'->'evidence')='array'
        THEN o.record->'result'->'evidence' ELSE '[]'::jsonb END) item
    WHERE t.trace_id=p_trace AND o.record->>'kind'='CONTEXT'
        AND item->>'kind'<>'CONVERSATION'
    UNION
    SELECT 'learning',item FROM pii.llm_trace_invocations t
    JOIN pii.runs r ON r.run_id=t.runtime_run_ref AND r.owner_scope=t.owner_scope
    CROSS JOIN LATERAL jsonb_array_elements_text(CASE
        WHEN jsonb_typeof(r.record->'working_state'->'evidence_refs')='array'
        THEN r.record->'working_state'->'evidence_refs' ELSE '[]'::jsonb END) item
    WHERE t.trace_id=p_trace AND r.record->>'agent_definition'='knowledge-learning-v0.1'
$$;
CREATE TABLE pii.llm_trace_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trace_id text NOT NULL REFERENCES pii.llm_trace_invocations(trace_id),
    attempt integer NOT NULL CHECK(attempt>=0), event jsonb NOT NULL,
    occurred_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX llm_trace_event_order ON pii.llm_trace_events(trace_id,id);
CREATE INDEX llm_trace_chronology ON pii.llm_trace_events(occurred_at,id);
CREATE TABLE pii.llm_trace_payloads (
    event_id bigint PRIMARY KEY REFERENCES pii.llm_trace_events(id),
    body bytea NOT NULL
);
-- Diagnostics may never outlive owner context or become readable after revocation.
CREATE FUNCTION pii.llm_trace_dependencies(p_trace text) RETURNS TABLE(run_ref text)
LANGUAGE sql STABLE AS $$
    WITH RECURSIVE roots AS (
        SELECT s.run_ref,t.owner_scope FROM pii.llm_trace_dependency_refs s
        JOIN pii.llm_trace_invocations t USING(trace_id) WHERE t.trace_id=p_trace
        UNION
        SELECT t.research_run_ref AS run_ref,t.owner_scope
        FROM pii.llm_trace_invocations t WHERE t.trace_id=p_trace
            AND t.research_run_ref IS NOT NULL
        UNION
        SELECT b.run_ref,t.owner_scope FROM pii.llm_trace_invocations t
        JOIN pii.conversation_executions e ON e.owner_scope=t.owner_scope
            AND e.run_ref=t.runtime_run_ref
        JOIN pii.conversation_threads c ON c.owner_scope=e.owner_scope AND c.thread_ref=e.thread_ref
        JOIN pii.final_briefs b ON b.owner_scope=c.owner_scope AND b.brief_ref=c.brief_ref
        WHERE t.trace_id=p_trace
        UNION
        SELECT d.run_ref,t.owner_scope FROM pii.llm_trace_invocations t
        JOIN pii.attention_admissions a ON a.owner_scope=t.owner_scope
            AND a.runtime_run_ref=t.runtime_run_ref
        JOIN pii.attention_dependencies d ON d.owner_scope=a.owner_scope
            AND d.decision_ref=a.decision_ref
        WHERE t.trace_id=p_trace
        UNION
        SELECT f.run_ref,t.owner_scope FROM pii.llm_trace_invocations t
        JOIN pii.feedback_private_dependencies d ON d.owner_scope=t.owner_scope
            AND d.run_id=t.runtime_run_ref
        JOIN pii.attention_feedback f ON f.owner_scope=d.owner_scope AND f.feedback_ref=d.feedback_ref
        WHERE t.trace_id=p_trace
    ), dependencies(run_ref,owner_scope) AS (
        SELECT roots.run_ref,roots.owner_scope FROM roots
        UNION
        SELECT edge.run_ref,d.owner_scope FROM dependencies d
        CROSS JOIN LATERAL (
            SELECT w.source_run_ref AS run_ref FROM pii.world_dependencies w
                WHERE w.owner_scope=d.owner_scope AND w.consumer_run_ref=d.run_ref
            UNION
            SELECT history.value FROM pii.research_runs r JOIN pii.runs runtime
                ON runtime.run_id=r.runtime_run_ref AND runtime.owner_scope=r.owner_scope
                CROSS JOIN LATERAL jsonb_array_elements_text(CASE
                    WHEN jsonb_typeof(runtime.record->'working_state'->'historical_refs')='array'
                    THEN runtime.record->'working_state'->'historical_refs' ELSE '[]'::jsonb END) history
                WHERE r.owner_scope=d.owner_scope AND r.run_ref=d.run_ref
        ) edge
    ) SELECT dependencies.run_ref FROM dependencies
$$;
CREATE FUNCTION pii.llm_trace_live(p_trace text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT EXISTS(SELECT 1 FROM pii.llm_trace_invocations t
        LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=t.owner_scope
        LEFT JOIN pii.user_knowledge_controls c ON c.owner_scope=t.owner_scope
        WHERE t.trace_id=p_trace AND t.expires_at>clock_timestamp()
        AND t.generation IS NOT DISTINCT FROM g.generation
        AND t.controls_revision IS NOT DISTINCT FROM c.revision
        AND t.restore_epoch IS NOT DISTINCT FROM (SELECT epoch FROM pii.knowledge_restore_gate)
        AND NOT EXISTS(SELECT 1 FROM pii.retention_run_revocations v
            WHERE v.owner_scope=t.owner_scope AND v.run_id=t.runtime_run_ref)
        AND (EXISTS(SELECT 1 FROM pii.runs r WHERE r.owner_scope=t.owner_scope
            AND r.run_id=t.runtime_run_ref
            AND (r.record->>'created_at')::timestamptz>clock_timestamp()-interval '30 days')
            OR t.runtime_run_ref LIKE 'presentation:%')
        AND NOT EXISTS(SELECT 1 FROM pii.llm_trace_evidence_refs d
            WHERE d.trace_id=t.trace_id AND NOT CASE d.kind
            WHEN 'conversation' THEN EXISTS(SELECT 1 FROM pii.evidence e
                WHERE e.owner_scope=t.owner_scope AND e.evidence_ref=d.evidence_ref
                AND e.created_at>clock_timestamp()-interval '30 days')
            WHEN 'context' THEN EXISTS(SELECT 1 FROM pii.context_evidence e
                WHERE e.owner_scope=t.owner_scope AND e.evidence_ref=d.evidence_ref
                AND e.created_at>clock_timestamp()-interval '30 days')
            WHEN 'learning' THEN EXISTS(SELECT 1 FROM pii.learning_evidence e
                JOIN pii.learning_evidence_admission a USING(owner_scope,evidence_ref)
                WHERE e.owner_scope=t.owner_scope AND e.evidence_ref=d.evidence_ref
                AND e.expires_at>clock_timestamp() AND NOT a.revoked
                AND pii.learning_origin_live(e.owner_scope,e.evidence_ref))
            ELSE false END)
        AND (t.tracking_ref IS NULL OR EXISTS(SELECT 1 FROM pii.tracking k
            WHERE k.owner_scope=t.owner_scope AND k.id=t.tracking_ref AND k.removed_at IS NULL))
        AND (t.research_run_ref IS NULL OR EXISTS(SELECT 1 FROM pii.research_runs r
            WHERE r.owner_scope=t.owner_scope AND r.run_ref=t.research_run_ref
            AND r.revoked_at IS NULL AND r.expires_at>clock_timestamp()
            AND pii.world_context_live(r.owner_scope,r.run_ref)
            AND pii.personal_research_live(r.owner_scope,r.run_ref)))
        AND NOT EXISTS(SELECT 1 FROM pii.llm_trace_dependencies(t.trace_id) d
            LEFT JOIN pii.research_runs r ON r.owner_scope=t.owner_scope AND r.run_ref=d.run_ref
            WHERE r.run_ref IS NULL OR r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp()
            OR NOT pii.personal_research_live(r.owner_scope,r.run_ref)
            OR NOT pii.world_context_live(r.owner_scope,r.run_ref))
        AND NOT EXISTS(SELECT 1 FROM pii.research_source_permits p
            JOIN pii.llm_trace_dependencies(t.trace_id) d ON d.run_ref=p.run_ref
            WHERE p.owner_scope=t.owner_scope
            AND (p.body->>'expires_at')::timestamptz<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.operations o
            JOIN pii.research_runs r ON r.runtime_run_ref=o.run_id AND r.owner_scope=t.owner_scope
            JOIN pii.llm_trace_dependencies(t.trace_id) d ON d.run_ref=r.run_ref
            WHERE o.record->'attribution'->>'tool'='research.inspect'
            AND (o.record->'result'->'content'->>'retention_until')::timestamptz<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.attention_admissions a
            WHERE a.owner_scope=t.owner_scope AND a.runtime_run_ref=t.runtime_run_ref
            AND NOT pii.attention_live(a.owner_scope,a.decision_ref))
        AND pii.feedback_private_live(t.owner_scope,t.runtime_run_ref)
        AND (NOT EXISTS(SELECT 1 FROM pii.conversation_executions e
            WHERE e.owner_scope=t.owner_scope AND e.run_ref=t.runtime_run_ref)
            OR pii.conversation_execution_live(t.owner_scope,t.runtime_run_ref)))
$$;
-- Additive lifecycle extension; original purge implementations remain intact.
CREATE FUNCTION pii.purge_llm_trace_payloads(p_owner text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pii,pg_temp AS $$
DECLARE removed integer;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    DELETE FROM pii.llm_trace_payloads p USING pii.llm_trace_events e,
        pii.llm_trace_invocations t WHERE p.event_id=e.id AND e.trace_id=t.trace_id
        AND t.owner_scope=p_owner AND NOT pii.llm_trace_live(t.trace_id);
    GET DIAGNOSTICS removed=ROW_COUNT;
    RETURN removed;
END $$;
ALTER FUNCTION pii.purge_llm_trace_payloads(text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_llm_trace_payloads(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION pii.purge_llm_trace_payloads(text) TO pii_evidence_lifecycle;
GRANT SELECT,DELETE ON pii.llm_trace_payloads TO pii_evidence_lifecycle;
GRANT SELECT ON pii.llm_trace_events,pii.llm_trace_invocations,pii.llm_trace_dependency_refs,
    pii.llm_trace_evidence_refs
    TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_expired_evidence(text,text) RENAME TO purge_expired_evidence_v51;
CREATE FUNCTION pii.purge_expired_evidence(p_owner text,p_operation text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pii,pg_temp AS $$
BEGIN
    RETURN pii.purge_expired_evidence_v51(p_owner,p_operation)
        + pii.purge_llm_trace_payloads(p_owner);
END $$;
ALTER FUNCTION pii.purge_expired_evidence(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_expired_evidence(text,text) FROM PUBLIC;
REVOKE ALL ON FUNCTION pii.purge_expired_evidence_v51(text,text) FROM PUBLIC;
DO $$ DECLARE grant_record record; BEGIN
    FOR grant_record IN SELECT r.rolname FROM pg_proc p
        CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a
        JOIN pg_roles r ON r.oid=a.grantee
        WHERE p.oid='pii.purge_expired_evidence_v51(text,text)'::regprocedure
        AND a.privilege_type='EXECUTE' AND a.grantee<>p.proowner
    LOOP
        EXECUTE format('GRANT EXECUTE ON FUNCTION pii.purge_expired_evidence(text,text) TO %I',
            grant_record.rolname);
        EXECUTE format('REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence_v51(text,text) FROM %I',
            grant_record.rolname);
    END LOOP;
END $$;
CREATE FUNCTION pii.invalidate_llm_trace_private_copies() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pii,pg_temp AS $$
BEGIN
    DELETE FROM pii.llm_trace_payloads p USING pii.llm_trace_events e,
        pii.llm_trace_invocations t WHERE p.event_id=e.id AND e.trace_id=t.trace_id
        AND t.owner_scope=OLD.owner_scope;
    RETURN NULL;
EXCEPTION WHEN OTHERS THEN
    -- Authoritative revocation must commit even if diagnostic cleanup fails.
    -- llm_trace_live denies immediately; the existing expiry job retries deletion.
    RAISE WARNING 'llm_trace.cleanup_failed';
    RETURN NULL;
END $$;
ALTER FUNCTION pii.invalidate_llm_trace_private_copies() OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.invalidate_llm_trace_private_copies() FROM PUBLIC;
CREATE TRIGGER llm_trace_generation_revocation AFTER UPDATE OR DELETE
ON pii.user_knowledge_generations FOR EACH ROW
EXECUTE FUNCTION pii.invalidate_llm_trace_private_copies();
CREATE TRIGGER llm_trace_consent_revocation AFTER UPDATE OR DELETE
ON pii.user_knowledge_controls FOR EACH ROW
EXECUTE FUNCTION pii.invalidate_llm_trace_private_copies();
CREATE TRIGGER llm_trace_tracking_deletion AFTER UPDATE OF removed_at
ON pii.tracking FOR EACH ROW WHEN(NEW.removed_at IS NOT NULL)
EXECUTE FUNCTION pii.invalidate_llm_trace_private_copies();
CREATE TRIGGER llm_trace_research_revocation AFTER UPDATE OF revoked_at
ON pii.research_runs FOR EACH ROW WHEN(NEW.revoked_at IS NOT NULL)
EXECUTE FUNCTION pii.invalidate_llm_trace_private_copies();
CREATE FUNCTION pii.invalidate_llm_trace_restore() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pii,pg_temp AS $$
BEGIN
    DELETE FROM pii.llm_trace_payloads;
    RETURN NULL;
EXCEPTION WHEN OTHERS THEN
    RAISE WARNING 'llm_trace.cleanup_failed';
    RETURN NULL;
END $$;
ALTER FUNCTION pii.invalidate_llm_trace_restore() OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.invalidate_llm_trace_restore() FROM PUBLIC;
GRANT SELECT ON pii.knowledge_restore_gate TO pii_evidence_lifecycle;
CREATE TRIGGER llm_trace_restore_revocation AFTER UPDATE OR DELETE
ON pii.knowledge_restore_gate FOR EACH STATEMENT
EXECUTE FUNCTION pii.invalidate_llm_trace_restore();
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
GRANT SELECT,INSERT ON pii.llm_trace_invocations,pii.llm_trace_events,
    pii.llm_trace_payloads,pii.llm_trace_setting_audit,pii.llm_trace_dependency_refs,
    pii.llm_trace_evidence_refs TO pii_app;
GRANT SELECT ON pii.llm_trace_settings TO pii_app;
GRANT UPDATE(enabled,version) ON pii.llm_trace_settings TO pii_app;
GRANT USAGE ON SEQUENCE pii.llm_trace_events_id_seq TO pii_app;
END IF; END $$;
INSERT INTO pii.schema_migrations(version) VALUES(52);
