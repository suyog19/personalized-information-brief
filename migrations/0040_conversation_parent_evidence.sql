-- Hydrated original passages inherit the existing source-run lifecycle. No new
-- storage, duration, permission or publication authority. Summaries remain separate.
CREATE FUNCTION pii.conversation_parent_sources_live(p_owner text,p_thread text,p_body jsonb)
RETURNS boolean LANGUAGE sql VOLATILE AS $$
    SELECT NOT EXISTS(
        SELECT 1 FROM pii.conversation_threads c
        JOIN pii.final_briefs b ON b.owner_scope=c.owner_scope AND b.brief_ref=c.brief_ref
        CROSS JOIN LATERAL jsonb_array_elements(p_body->'manifest'->'entries') entry
        LEFT JOIN pii.research_runs r ON r.owner_scope=b.owner_scope AND r.run_ref=b.run_ref
        WHERE c.owner_scope=p_owner AND c.thread_ref=p_thread
        AND entry->>'information_class'='RESEARCH_EVIDENCE'
        AND entry->'dependency_refs' ? b.run_ref
        AND (r.run_ref IS NULL OR r.revoked_at IS NOT NULL
             OR r.expires_at<=clock_timestamp()
             OR NOT pii.world_context_live(p_owner,b.run_ref)))
$$;

ALTER FUNCTION pii.conversation_execution_live(text,text) RENAME TO conversation_execution_live_v38;
CREATE FUNCTION pii.conversation_execution_live(p_owner text,p_run text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT pii.conversation_execution_live_v38(p_owner,p_run) AND NOT EXISTS(
        SELECT 1 FROM pii.conversation_executions e
        JOIN pii.conversation_artifacts a USING(owner_scope,turn_ref)
        WHERE e.owner_scope=p_owner AND e.run_ref=p_run
        AND NOT pii.conversation_parent_sources_live(e.owner_scope,e.thread_ref,a.body))
$$;

-- Fence the first new copy too, not only subsequent reads and privileged purge.
CREATE OR REPLACE FUNCTION pii.fence_conversation_artifact() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE execution pii.conversation_executions; c6_tracking_ref text;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(NEW.owner_scope||':retention',0));
    SELECT c.tracking_ref INTO c6_tracking_ref FROM pii.conversation_executions e
        JOIN pii.conversation_threads c USING(owner_scope,thread_ref)
        WHERE e.owner_scope=NEW.owner_scope AND e.turn_ref=NEW.turn_ref;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=NEW.owner_scope AND id=c6_tracking_ref FOR UPDATE;
    SELECT * INTO STRICT execution FROM pii.conversation_executions
        WHERE owner_scope=NEW.owner_scope AND turn_ref=NEW.turn_ref FOR UPDATE;
    IF NOT pii.conversation_execution_live(NEW.owner_scope,execution.run_ref)
        OR NOT pii.conversation_parent_sources_live(NEW.owner_scope,execution.thread_ref,NEW.body)
        OR NEW.expires_at>execution.expires_at OR NEW.expires_at<=clock_timestamp() THEN
        RAISE EXCEPTION 'conversation artifact lifecycle denied';
    END IF;
    RETURN NEW;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(40);
