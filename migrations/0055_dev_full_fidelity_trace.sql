-- Owner correction to #134: diagnostic retention is independent of PIB admission.
CREATE TABLE pii.llm_trace_erasure(owner_scope text PRIMARY KEY,epoch bigint NOT NULL);
ALTER TABLE pii.llm_trace_invocations ADD COLUMN retention_epoch bigint NOT NULL DEFAULT 0;
-- Durable erasure intent is part of the existing authoritative mutation, so a
-- failure of optional diagnostic cleanup cannot make erased copies readable.
ALTER TABLE pii.user_knowledge_generations
    ADD COLUMN trace_erasure_generation bigint NOT NULL DEFAULT 0;
ALTER TABLE pii.user_knowledge_controls
    ADD COLUMN trace_withdrawal_epoch bigint NOT NULL DEFAULT 0;
ALTER TABLE pii.conversation_threads ADD COLUMN erased_at timestamptz;
ALTER TABLE pii.llm_trace_invocations
    ADD COLUMN owner_erasure_generation bigint NOT NULL DEFAULT 0,
    ADD COLUMN consent_erasure_epoch bigint NOT NULL DEFAULT 0;
CREATE FUNCTION pii.guard_trace_erasure_identity() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='DELETE' THEN
        RAISE EXCEPTION 'retained erasure identity cannot be deleted';
    END IF;
    IF TG_TABLE_NAME='user_knowledge_controls' THEN
        IF (OLD.learning_enabled AND NOT NEW.learning_enabled)
            OR (OLD.personalization_enabled AND NOT NEW.personalization_enabled) THEN
            NEW.trace_withdrawal_epoch=GREATEST(NEW.trace_withdrawal_epoch,
                                               OLD.trace_withdrawal_epoch+1);
        END IF;
    END IF;
    IF COALESCE((to_jsonb(NEW)->>'trace_erasure_generation')::bigint,0)
        <COALESCE((to_jsonb(OLD)->>'trace_erasure_generation')::bigint,0)
        OR COALESCE((to_jsonb(NEW)->>'trace_withdrawal_epoch')::bigint,0)
        <COALESCE((to_jsonb(OLD)->>'trace_withdrawal_epoch')::bigint,0)
        OR (to_jsonb(OLD)->>'erased_at' IS NOT NULL AND to_jsonb(NEW)->>'erased_at' IS NULL)
    THEN RAISE EXCEPTION 'erasure barrier cannot be reset'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER trace_owner_erasure_monotonic BEFORE UPDATE OR DELETE
    ON pii.user_knowledge_generations FOR EACH ROW EXECUTE FUNCTION pii.guard_trace_erasure_identity();
CREATE TRIGGER trace_consent_erasure_monotonic BEFORE UPDATE OR DELETE
    ON pii.user_knowledge_controls FOR EACH ROW EXECUTE FUNCTION pii.guard_trace_erasure_identity();
CREATE TRIGGER trace_conversation_erasure_monotonic BEFORE UPDATE
    ON pii.conversation_threads FOR EACH ROW EXECUTE FUNCTION pii.guard_trace_erasure_identity();
GRANT SELECT,INSERT,UPDATE ON pii.llm_trace_erasure TO pii_evidence_lifecycle;
CREATE FUNCTION pii.erase_llm_trace_owner(p_owner text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pii,pg_temp AS $$
BEGIN
    INSERT INTO pii.llm_trace_erasure VALUES(p_owner,1)
        ON CONFLICT(owner_scope) DO UPDATE SET epoch=pii.llm_trace_erasure.epoch+1;
    BEGIN
        DELETE FROM pii.llm_trace_payloads p USING pii.llm_trace_events e,
            pii.llm_trace_invocations t WHERE p.event_id=e.id AND e.trace_id=t.trace_id
            AND t.owner_scope=p_owner;
    EXCEPTION WHEN OTHERS THEN
        RAISE WARNING 'llm_trace.cleanup_failed';
    END;
END $$;
ALTER FUNCTION pii.erase_llm_trace_owner(text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.erase_llm_trace_owner(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION pii.erase_llm_trace_owner(text) TO pii_app,pii_evidence_lifecycle;
GRANT SELECT ON pii.llm_trace_erasure TO pii_app;
CREATE OR REPLACE FUNCTION pii.invalidate_llm_trace_private_copies() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pii,pg_temp AS $$
BEGIN
    PERFORM pii.erase_llm_trace_owner(OLD.owner_scope);
    RETURN NULL;
EXCEPTION WHEN OTHERS THEN
    RAISE WARNING 'llm_trace.cleanup_failed';
    RETURN NULL;
END $$;
DROP TRIGGER llm_trace_generation_revocation ON pii.user_knowledge_generations;
CREATE TRIGGER llm_trace_generation_deletion AFTER DELETE ON pii.user_knowledge_generations
    FOR EACH ROW EXECUTE FUNCTION pii.invalidate_llm_trace_private_copies();
DROP TRIGGER llm_trace_consent_revocation ON pii.user_knowledge_controls;
CREATE TRIGGER llm_trace_consent_withdrawal AFTER UPDATE ON pii.user_knowledge_controls
    FOR EACH ROW WHEN ((OLD.learning_enabled AND NOT NEW.learning_enabled)
        OR (OLD.personalization_enabled AND NOT NEW.personalization_enabled))
    EXECUTE FUNCTION pii.invalidate_llm_trace_private_copies();
CREATE TRIGGER llm_trace_consent_deletion AFTER DELETE ON pii.user_knowledge_controls
    FOR EACH ROW EXECUTE FUNCTION pii.invalidate_llm_trace_private_copies();
-- Revoked research also means edit/pause/supersession, not necessarily erasure.
DROP TRIGGER llm_trace_research_revocation ON pii.research_runs;

CREATE OR REPLACE FUNCTION pii.llm_trace_live(p_trace text) RETURNS boolean
LANGUAGE sql VOLATILE SET jit=off AS $$
    WITH dependencies AS MATERIALIZED (SELECT run_ref FROM pii.llm_trace_dependencies(p_trace))
    SELECT EXISTS(SELECT 1 FROM pii.llm_trace_invocations t
        LEFT JOIN pii.llm_trace_erasure e ON e.owner_scope=t.owner_scope
        LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=t.owner_scope
        LEFT JOIN pii.user_knowledge_controls c ON c.owner_scope=t.owner_scope
        WHERE t.trace_id=p_trace AND t.expires_at>clock_timestamp()
        AND t.retention_epoch=COALESCE(e.epoch,0)
        AND t.owner_erasure_generation=COALESCE(g.trace_erasure_generation,0)
        AND t.consent_erasure_epoch=COALESCE(c.trace_withdrawal_epoch,0)
        AND t.restore_epoch IS NOT DISTINCT FROM (SELECT epoch FROM pii.knowledge_restore_gate)
        AND NOT EXISTS(SELECT 1 FROM pii.llm_trace_evidence_refs d
            WHERE d.trace_id=t.trace_id AND NOT CASE d.kind
            WHEN 'conversation' THEN EXISTS(SELECT 1 FROM pii.evidence v
                WHERE v.owner_scope=t.owner_scope AND v.evidence_ref=d.evidence_ref
                AND v.created_at>clock_timestamp()-interval '30 days')
            WHEN 'context' THEN EXISTS(SELECT 1 FROM pii.context_evidence v
                WHERE v.owner_scope=t.owner_scope AND v.evidence_ref=d.evidence_ref
                AND v.created_at>clock_timestamp()-interval '30 days')
            WHEN 'learning' THEN EXISTS(SELECT 1 FROM pii.learning_evidence v
                WHERE v.owner_scope=t.owner_scope AND v.evidence_ref=d.evidence_ref
                AND v.expires_at>clock_timestamp()) ELSE false END)
        AND (t.tracking_ref IS NULL OR EXISTS(SELECT 1 FROM pii.tracking k
            WHERE k.owner_scope=t.owner_scope AND k.id=t.tracking_ref AND k.removed_at IS NULL))
        AND NOT EXISTS(SELECT 1 FROM dependencies d
            LEFT JOIN pii.research_runs r ON r.owner_scope=t.owner_scope AND r.run_ref=d.run_ref
            LEFT JOIN pii.tracking k ON k.owner_scope=r.owner_scope AND k.id=r.tracking_ref
            WHERE r.run_ref IS NULL OR r.expires_at<=clock_timestamp()
                OR k.id IS NULL OR k.removed_at IS NOT NULL)
        AND NOT EXISTS(SELECT 1 FROM pii.personal_research_bindings b
            JOIN dependencies d USING(run_ref)
            WHERE b.owner_scope=t.owner_scope AND b.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.research_source_permits p
            JOIN dependencies d USING(run_ref)
            WHERE p.owner_scope=t.owner_scope AND
                (p.body->>'expires_at')::timestamptz<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.operations o JOIN pii.research_runs r
            ON r.runtime_run_ref=o.run_id AND r.owner_scope=t.owner_scope
            JOIN dependencies d USING(run_ref)
            WHERE o.record->'attribution'->>'tool'='research.inspect' AND
                (o.record->'result'->'content'->>'retention_until')::timestamptz<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.final_briefs b
            JOIN dependencies d USING(run_ref)
            WHERE b.owner_scope=t.owner_scope AND (b.expires_at<=clock_timestamp()
                OR EXISTS(SELECT 1 FROM pii.final_brief_revocations v
                    WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref)))
        AND NOT EXISTS(SELECT 1 FROM pii.conversation_executions x
            JOIN pii.conversation_threads c USING(owner_scope,thread_ref)
            WHERE x.owner_scope=t.owner_scope AND x.run_ref=t.runtime_run_ref
                AND (x.expires_at<=clock_timestamp() OR c.expires_at<=clock_timestamp()
                    OR c.erased_at IS NOT NULL))
        AND NOT EXISTS(SELECT 1 FROM pii.attention_admissions a
            WHERE a.owner_scope=t.owner_scope AND a.runtime_run_ref=t.runtime_run_ref
                AND a.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.feedback_private_dependencies d
            JOIN pii.attention_feedback f USING(owner_scope,feedback_ref)
            WHERE d.owner_scope=t.owner_scope AND d.run_id=t.runtime_run_ref
                AND (f.expires_at<=clock_timestamp() OR EXISTS(
                    SELECT 1 FROM pii.evidence_revocations v WHERE v.owner_scope=d.owner_scope
                        AND v.evidence_ref=d.feedback_ref))))
$$;
INSERT INTO pii.schema_migrations(version) VALUES(55);
