-- Content-free child lineage, separate historical meaning/current authority.
CREATE TABLE pii.focused_research_bindings (
    owner_scope text NOT NULL,run_ref text NOT NULL,thread_ref text NOT NULL,turn_ref text NOT NULL,
    parent_brief_ref text NOT NULL,parent_canonical_ref text NOT NULL,parent_canonical_version int NOT NULL,
    current_canonical_ref text NOT NULL,current_canonical_version int NOT NULL,edit_token text NOT NULL,
    scope_fingerprint text NOT NULL,expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),UNIQUE(owner_scope,turn_ref),
    FOREIGN KEY(owner_scope,turn_ref) REFERENCES pii.conversation_executions(owner_scope,turn_ref)
);
CREATE TRIGGER focused_binding_immutable BEFORE UPDATE OR DELETE ON pii.focused_research_bindings
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TABLE pii.focused_research_cancellations (
    owner_scope text NOT NULL,run_ref text NOT NULL,cancelled_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(owner_scope,run_ref),FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.focused_research_bindings
);
CREATE TRIGGER focused_cancellation_immutable BEFORE UPDATE OR DELETE ON pii.focused_research_cancellations
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE FUNCTION pii.focused_binding_live(p_owner text,p_run text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT EXISTS(SELECT 1 FROM pii.focused_research_bindings f
        JOIN pii.conversation_executions e USING(owner_scope,turn_ref)
        JOIN pii.conversation_threads c ON c.owner_scope=f.owner_scope AND c.thread_ref=f.thread_ref
        JOIN pii.final_briefs b ON b.owner_scope=f.owner_scope AND b.brief_ref=f.parent_brief_ref
        JOIN pii.tracking t ON t.owner_scope=c.owner_scope AND t.id=c.tracking_ref
        WHERE f.owner_scope=p_owner AND f.run_ref=p_run AND f.expires_at>clock_timestamp()
        AND NOT EXISTS(SELECT 1 FROM pii.focused_research_cancellations x WHERE x.owner_scope=f.owner_scope AND x.run_ref=f.run_ref)
        AND e.thread_ref=f.thread_ref AND e.mode='INVESTIGATE'
        AND pii.conversation_execution_live(e.owner_scope,e.run_ref)
        AND t.record->>'canonical_ref'=f.current_canonical_ref
        AND (t.record->>'canonical_version')::int=f.current_canonical_version
        AND t.record->>'edit_token'=f.edit_token
        AND b.body->'intent'->>'canonical_ref'=f.parent_canonical_ref
        AND (b.body->'intent'->>'canonical_version')::int=f.parent_canonical_version
        AND (b.body->'intent'=c.fence->'current_intent' OR e.historical_authorized))
$$;
CREATE FUNCTION pii.guard_focused_binding() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE c6_tracking_ref text; thread_state text; deadline timestamptz;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(NEW.owner_scope||':retention',0));
    SELECT tracking_ref INTO c6_tracking_ref FROM pii.conversation_threads
        WHERE owner_scope=NEW.owner_scope AND thread_ref=NEW.thread_ref;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=NEW.owner_scope AND id=c6_tracking_ref FOR UPDATE;
    SELECT state,expires_at INTO thread_state,deadline FROM pii.conversation_threads
        WHERE owner_scope=NEW.owner_scope AND thread_ref=NEW.thread_ref FOR UPDATE;
    IF thread_state IS DISTINCT FROM 'ACTIVE' OR NEW.expires_at>deadline
       OR NOT pii.focused_binding_live(NEW.owner_scope,NEW.run_ref) THEN
        -- The new row is not visible before insertion; check its complete origin below.
        IF thread_state IS DISTINCT FROM 'ACTIVE' OR NEW.expires_at>deadline
           OR NEW.expires_at<=clock_timestamp() OR NOT EXISTS(
            SELECT 1 FROM pii.conversation_executions e JOIN pii.conversation_threads c
                USING(owner_scope,thread_ref)
            JOIN pii.final_briefs b ON b.owner_scope=c.owner_scope AND b.brief_ref=c.brief_ref
            WHERE e.owner_scope=NEW.owner_scope AND e.turn_ref=NEW.turn_ref
            AND e.thread_ref=NEW.thread_ref AND e.mode='INVESTIGATE' AND e.state='RUNNING'
            AND pii.conversation_execution_live(e.owner_scope,e.run_ref)
            AND c.brief_ref=NEW.parent_brief_ref AND NEW.expires_at<=e.expires_at
            AND NEW.expires_at<=b.expires_at
            AND b.body->'intent'->>'canonical_ref'=NEW.parent_canonical_ref
            AND (b.body->'intent'->>'canonical_version')::int=NEW.parent_canonical_version
            AND c.fence->'current_intent'->>'canonical_ref'=NEW.current_canonical_ref
            AND (c.fence->'current_intent'->>'canonical_version')::int=NEW.current_canonical_version
            AND c.fence->>'edit_token'=NEW.edit_token
            AND (b.body->'intent'=c.fence->'current_intent' OR e.historical_authorized)) THEN
            RAISE EXCEPTION 'focused investigation requires exact explicit origin and live fences';
        END IF;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER focused_binding_admission BEFORE INSERT ON pii.focused_research_bindings
    FOR EACH ROW EXECUTE FUNCTION pii.guard_focused_binding();

ALTER FUNCTION pii.check_research_live(text,text) RENAME TO check_research_live_v37;
CREATE FUNCTION pii.check_research_live(p_owner text,p_run text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE r pii.research_runs; f pii.focused_research_bindings;
BEGIN
    SELECT * INTO f FROM pii.focused_research_bindings WHERE owner_scope=p_owner AND run_ref=p_run;
    IF NOT FOUND THEN PERFORM pii.check_research_live_v37(p_owner,p_run); RETURN; END IF;
    SELECT * INTO r FROM pii.research_runs WHERE owner_scope=p_owner AND run_ref=p_run;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner AND id=r.tracking_ref FOR UPDATE;
    SELECT * INTO r FROM pii.research_runs WHERE owner_scope=p_owner AND run_ref=p_run FOR UPDATE;
    IF r.run_ref IS NULL OR r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp()
       OR NOT pii.focused_binding_live(p_owner,p_run)
       OR r.admission->>'focused_scope_ref' IS DISTINCT FROM p_run
       OR r.admission->>'focused_scope_fingerprint' IS DISTINCT FROM f.scope_fingerprint
       OR r.canonical_ref IS DISTINCT FROM f.parent_canonical_ref
       OR r.canonical_version IS DISTINCT FROM f.parent_canonical_version THEN
        RAISE EXCEPTION 'focused research unavailable';
    END IF;
END $$;

-- Existing parent guard preserved, with a distinct child INSERT branch only.
CREATE OR REPLACE FUNCTION pii.guard_research_run() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t pii.tracking; canonical jsonb; f pii.focused_research_bindings;
BEGIN
    IF TG_OP='DELETE' THEN RAISE EXCEPTION 'research revocation identity retained'; END IF;
    IF TG_OP='UPDATE' THEN
        IF to_jsonb(NEW)-ARRAY['revoked_at','published_at','publication_fingerprint']
           IS DISTINCT FROM to_jsonb(OLD)-ARRAY['revoked_at','published_at','publication_fingerprint']
           OR (OLD.revoked_at IS NOT NULL AND NEW.revoked_at IS DISTINCT FROM OLD.revoked_at)
           OR (OLD.published_at IS NOT NULL AND
               (NEW.published_at IS DISTINCT FROM OLD.published_at OR
                NEW.publication_fingerprint IS DISTINCT FROM OLD.publication_fingerprint)) THEN
            RAISE EXCEPTION 'immutable research admission';
        END IF;
        IF NEW.published_at IS DISTINCT FROM OLD.published_at THEN
            PERFORM pii.check_research_live(OLD.owner_scope,OLD.run_ref);
            IF OLD.admission->>'focused_scope_ref' IS NOT NULL OR NOT EXISTS(
                SELECT 1 FROM pii.research_publications WHERE owner_scope=OLD.owner_scope
                AND run_ref=OLD.run_ref) THEN RAISE EXCEPTION 'missing parent publication'; END IF;
        END IF;
        RETURN NEW;
    END IF;
    IF NEW.revoked_at IS NOT NULL OR NEW.published_at IS NOT NULL THEN
        RAISE EXCEPTION 'new research admission must be unpublished and live';
    END IF;
    SELECT * INTO t FROM pii.tracking WHERE owner_scope=NEW.owner_scope
        AND id=NEW.tracking_ref FOR UPDATE;
    IF NEW.admission->>'focused_scope_ref' IS NOT NULL THEN
        SELECT * INTO f FROM pii.focused_research_bindings
            WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref;
        IF NOT FOUND OR NOT pii.focused_binding_live(NEW.owner_scope,NEW.run_ref)
           OR NEW.admission->>'focused_scope_ref' IS DISTINCT FROM NEW.run_ref
           OR NEW.admission->>'focused_scope_fingerprint' IS DISTINCT FROM f.scope_fingerprint
           OR NEW.canonical_ref IS DISTINCT FROM f.parent_canonical_ref
           OR NEW.canonical_version IS DISTINCT FROM f.parent_canonical_version
           OR NEW.edit_token IS DISTINCT FROM f.edit_token
           OR t.record->>'canonical_ref' IS DISTINCT FROM f.current_canonical_ref
           OR (t.record->>'canonical_version')::int IS DISTINCT FROM f.current_canonical_version THEN
            RAISE EXCEPTION 'focused admission lineage unavailable';
        END IF;
        NEW.expires_at=least(NEW.expires_at,f.expires_at);
    ELSIF t.record->>'canonical_ref' IS DISTINCT FROM NEW.canonical_ref
       OR (t.record->>'canonical_version')::integer IS DISTINCT FROM NEW.canonical_version THEN
        RAISE EXCEPTION 'research canonical admission unavailable';
    END IF;
    IF t.removed_at IS NOT NULL OR t.record->>'state' IS DISTINCT FROM 'saved'
       OR t.record->>'edit_token' IS DISTINCT FROM NEW.edit_token
       OR t.record->'start'->'input'->>'conversation_id' IS DISTINCT FROM NEW.conversation_id
       OR EXISTS(SELECT 1 FROM pii.retention_run_revocations WHERE
           owner_scope=NEW.owner_scope AND run_id=NEW.runtime_run_ref) THEN
        RAISE EXCEPTION 'research admission unavailable';
    END IF;
    SELECT body INTO canonical FROM pii.canonical_versions WHERE owner_scope=NEW.owner_scope
        AND conversation_id=NEW.conversation_id AND version=NEW.canonical_version;
    IF NOT FOUND OR canonical->>'canonical_ref' IS DISTINCT FROM NEW.canonical_ref THEN
        RAISE EXCEPTION 'canonical research lineage unavailable';
    END IF;
    RETURN NEW;
END $$;

CREATE FUNCTION pii.forbid_child_parent_effect() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS(SELECT 1 FROM pii.focused_research_bindings f
        WHERE f.owner_scope=NEW.owner_scope AND f.run_ref=NEW.run_ref) THEN
        RAISE EXCEPTION 'focused investigation cannot create parent publication or world effect';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER child_no_parent_publication BEFORE INSERT ON pii.research_publications
    FOR EACH ROW EXECUTE FUNCTION pii.forbid_child_parent_effect();
CREATE TRIGGER child_no_final_brief BEFORE INSERT ON pii.final_briefs
    FOR EACH ROW EXECUTE FUNCTION pii.forbid_child_parent_effect();
CREATE TRIGGER child_no_composition BEFORE INSERT ON pii.brief_compositions
    FOR EACH ROW EXECUTE FUNCTION pii.forbid_child_parent_effect();
CREATE TRIGGER child_no_world_commit BEFORE INSERT ON pii.world_commits
    FOR EACH ROW EXECUTE FUNCTION pii.forbid_child_parent_effect();

-- Full scope lives only in purgeable launch/model records, never immutable admission.
CREATE TABLE pii.focused_retention_audit (
    owner_scope text NOT NULL,operation_ref text NOT NULL,purged_count integer NOT NULL,
    pending_count integer NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(owner_scope,operation_ref)
);
CREATE TRIGGER focused_retention_audit_guard BEFORE INSERT OR UPDATE OR DELETE ON pii.focused_retention_audit
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();
GRANT SELECT,INSERT ON pii.focused_retention_audit TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_research_artifacts(text,text) RENAME TO purge_research_artifacts_v37;
CREATE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE prior record; extra integer;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    SELECT * INTO prior FROM pii.focused_retention_audit
        WHERE owner_scope=p_owner AND operation_ref=p_operation;
    IF FOUND THEN RETURN QUERY SELECT prior.purged_count,prior.pending_count; RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    UPDATE pii.research_runs r SET revoked_at=coalesce(r.revoked_at,clock_timestamp())
        WHERE r.owner_scope=p_owner AND EXISTS(SELECT 1 FROM pii.focused_research_bindings f
            WHERE f.owner_scope=r.owner_scope AND f.run_ref=r.run_ref
            AND NOT pii.focused_binding_live(f.owner_scope,f.run_ref));
    DELETE FROM pii.research_launches l USING pii.research_runs r
        WHERE l.owner_scope=p_owner AND l.owner_scope=r.owner_scope AND l.run_ref=r.run_ref
        AND r.admission->>'focused_scope_ref' IS NOT NULL
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.runs x WHERE x.run_id=r.runtime_run_ref
            AND x.status IN ('CREATED','RUNNING','WAITING_FOR_USER'));
    GET DIAGNOSTICS extra=ROW_COUNT;
    SELECT * INTO prior FROM pii.purge_research_artifacts_v37(p_owner,p_operation);
    INSERT INTO pii.focused_retention_audit(owner_scope,operation_ref,purged_count,pending_count)
        VALUES(p_owner,p_operation,prior.purged_count+extra,prior.pending_count);
    RETURN QUERY SELECT prior.purged_count+extra,prior.pending_count;
END $$;
ALTER FUNCTION pii.purge_research_artifacts(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v37(text,text) FROM PUBLIC;
DO $$ DECLARE grant_record record; BEGIN
    FOR grant_record IN SELECT r.rolname FROM pg_proc p
        CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a
        JOIN pg_roles r ON r.oid=a.grantee
        WHERE p.oid='pii.purge_research_artifacts_v37(text,text)'::regprocedure
        AND a.privilege_type='EXECUTE' AND a.grantee<>p.proowner
    LOOP
        EXECUTE format('GRANT EXECUTE ON FUNCTION pii.purge_research_artifacts(text,text) TO %I',grant_record.rolname);
        EXECUTE format('REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v37(text,text) FROM %I',grant_record.rolname);
    END LOOP;
END $$;
GRANT SELECT ON pii.focused_research_bindings,pii.focused_research_cancellations TO pii_evidence_lifecycle;
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
    GRANT SELECT,INSERT ON pii.focused_research_bindings TO pii_app;
END IF; END $$;
INSERT INTO pii.schema_migrations(version) VALUES(38);

-- Conservatively bind every later response/history read to admitted child evidence.
-- No recursion: this inspects retained rights rows, never focused_binding_live.
ALTER FUNCTION pii.conversation_execution_live(text,text) RENAME TO conversation_execution_live_v37;
CREATE FUNCTION pii.conversation_execution_live(p_owner text,p_run text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT pii.conversation_execution_live_v37(p_owner,p_run) AND NOT EXISTS(
        SELECT 1 FROM pii.conversation_executions e
        JOIN pii.focused_research_bindings f USING(owner_scope,thread_ref)
        JOIN pii.research_runs r ON r.owner_scope=f.owner_scope AND r.run_ref=f.run_ref
        WHERE e.owner_scope=p_owner AND e.run_ref=p_run AND EXISTS(
            SELECT 1 FROM pii.conversation_artifacts a,
                LATERAL jsonb_array_elements(a.body->'manifest'->'entries') entry
            WHERE a.owner_scope=e.owner_scope AND a.turn_ref=e.turn_ref
            AND entry->'dependency_refs' ? f.run_ref)
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp() OR EXISTS(
            SELECT 1 FROM pii.research_source_permits p WHERE p.owner_scope=r.owner_scope
            AND p.run_ref=r.run_ref AND (p.body->>'expires_at')::timestamptz<=clock_timestamp())))
$$;

DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.focused_research_cancellations TO pii_app;
    END IF;
END $$;
