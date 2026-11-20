-- Preserve historical denial when moving from v0.1 retention to DEV v0.2.
-- Old cleanup could fail while the old predicate still denied retained bytes.
-- That denial must not disappear merely because new erasure counters start at zero.
ALTER TABLE pii.llm_trace_invocations
    ADD COLUMN legacy_retention_denied boolean NOT NULL DEFAULT false;
-- This temporary function is the exact 0054 predicate, used only for legacy audit.
CREATE FUNCTION pg_temp.legacy_llm_trace_live(p_trace text) RETURNS boolean
LANGUAGE sql VOLATILE SET jit=off AS $$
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
            OR t.runtime_run_ref LIKE 'presentation:%' OR t.execution_kind='APPLICATION')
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

UPDATE pii.llm_trace_invocations t SET legacy_retention_denied=true
WHERE NOT EXISTS(SELECT 1 FROM pii.llm_trace_events e WHERE e.trace_id=t.trace_id
    AND e.event->>'version'='llm-execution-trace:v0.2')
AND NOT pg_temp.legacy_llm_trace_live(t.trace_id);
DROP FUNCTION pg_temp.legacy_llm_trace_live(text);
-- A legacy denial is a retained tombstone, not mutable application metadata.
CREATE FUNCTION pii.guard_legacy_trace_denial() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.legacy_retention_denied AND NOT NEW.legacy_retention_denied THEN
        RAISE EXCEPTION 'legacy trace denial cannot be reset';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER legacy_trace_denial_monotonic BEFORE UPDATE
    ON pii.llm_trace_invocations FOR EACH ROW EXECUTE FUNCTION pii.guard_legacy_trace_denial();
CREATE OR REPLACE FUNCTION pii.llm_trace_live(p_trace text) RETURNS boolean
LANGUAGE sql VOLATILE SET jit=off AS $$
    WITH dependencies AS MATERIALIZED (SELECT run_ref FROM pii.llm_trace_dependencies(p_trace))
    SELECT EXISTS(SELECT 1 FROM pii.llm_trace_invocations t
        LEFT JOIN pii.llm_trace_erasure e ON e.owner_scope=t.owner_scope
        LEFT JOIN pii.user_knowledge_generations g ON g.owner_scope=t.owner_scope
        LEFT JOIN pii.user_knowledge_controls c ON c.owner_scope=t.owner_scope
        WHERE t.trace_id=p_trace AND NOT t.legacy_retention_denied
        AND t.expires_at>clock_timestamp()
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
INSERT INTO pii.schema_migrations(version) VALUES(57);
