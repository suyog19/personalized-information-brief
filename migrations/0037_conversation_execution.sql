-- Reference-only execution admission and private, dependency-bound response records.
-- Preserve 0036 immutable unavailable receipts and original expressions unchanged.
CREATE TABLE pii.conversation_executions (
    owner_scope text NOT NULL,thread_ref text NOT NULL,turn_ref text NOT NULL,
    run_ref text NOT NULL,request jsonb NOT NULL,request_fingerprint text NOT NULL,
    state text NOT NULL CHECK(state IN ('ADMITTED','RUNNING','WAITING_FOR_USER','COMPLETED',
                                      'FAILED','CANCELLED','STALE')),
    mode text NOT NULL CHECK(mode IN ('QUESTION','INVESTIGATE','FEEDBACK')),
    historical_authorized boolean NOT NULL,expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,turn_ref),UNIQUE(run_ref),
    FOREIGN KEY(owner_scope,turn_ref) REFERENCES pii.conversation_turns(owner_scope,turn_ref)
);
CREATE UNIQUE INDEX conversation_one_semantic_turn ON pii.conversation_executions(owner_scope,thread_ref)
    WHERE state IN ('ADMITTED','RUNNING');
CREATE TABLE pii.conversation_artifacts (
    owner_scope text NOT NULL,turn_ref text NOT NULL,kind text NOT NULL
        CHECK(kind IN ('CONTEXT','RESPONSE')),
    fingerprint text NOT NULL,body jsonb NOT NULL,expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,turn_ref,kind),
    FOREIGN KEY(owner_scope,turn_ref) REFERENCES pii.conversation_executions(owner_scope,turn_ref)
);
CREATE TRIGGER conversation_artifact_immutable BEFORE UPDATE OR DELETE ON pii.conversation_artifacts
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();

CREATE TABLE pii.conversation_invalidations (
    owner_scope text NOT NULL,turn_ref text NOT NULL,
    reason_code text NOT NULL CHECK(reason_code='CONTEXT_UNAVAILABLE'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(owner_scope,turn_ref),
    FOREIGN KEY(owner_scope,turn_ref) REFERENCES pii.conversation_executions
);
CREATE TRIGGER conversation_invalidation_immutable BEFORE UPDATE OR DELETE ON pii.conversation_invalidations
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE FUNCTION pii.conversation_execution_live(p_owner text,p_run text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT EXISTS(SELECT 1 FROM pii.conversation_executions e
        JOIN pii.conversation_threads c USING(owner_scope,thread_ref)
        JOIN pii.tracking t ON t.owner_scope=c.owner_scope AND t.id=c.tracking_ref
        JOIN pii.final_briefs b ON b.owner_scope=c.owner_scope AND b.brief_ref=c.brief_ref
        WHERE e.owner_scope=p_owner AND e.run_ref=p_run
        AND NOT EXISTS(SELECT 1 FROM pii.conversation_invalidations v WHERE v.owner_scope=e.owner_scope AND v.turn_ref=e.turn_ref)
        AND e.state NOT IN ('CANCELLED','STALE') AND e.expires_at>clock_timestamp()
        AND c.state<>'UNAVAILABLE' AND c.expires_at>clock_timestamp()
        AND t.removed_at IS NULL AND t.record->>'edit_token'=c.fence->>'edit_token'
        AND t.record->>'canonical_ref'=c.fence->'current_intent'->>'canonical_ref'
        AND t.record->'canonical_version'=c.fence->'current_intent'->'canonical_version'
        AND b.tracking_ref=c.tracking_ref AND b.expires_at>clock_timestamp()
        AND NOT EXISTS(SELECT 1 FROM pii.final_brief_revocations v
            WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref)
        AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(b.body->'permits') p
            WHERE (p->>'expires_at')::timestamptz<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.conversation_artifacts a
            WHERE a.owner_scope=e.owner_scope AND a.turn_ref=e.turn_ref
            AND a.expires_at<=clock_timestamp()))
$$;
CREATE FUNCTION pii.guard_conversation_execution() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='DELETE' OR ROW(NEW.owner_scope,NEW.thread_ref,NEW.turn_ref,NEW.run_ref,NEW.request,
        NEW.request_fingerprint,NEW.mode,NEW.historical_authorized,NEW.expires_at)
       IS DISTINCT FROM ROW(OLD.owner_scope,OLD.thread_ref,OLD.turn_ref,OLD.run_ref,OLD.request,
        OLD.request_fingerprint,OLD.mode,OLD.historical_authorized,OLD.expires_at)
       OR OLD.state IN ('COMPLETED','FAILED','CANCELLED','STALE') AND NEW.state<>OLD.state THEN
        RAISE EXCEPTION 'immutable conversation execution attribution';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER conversation_execution_guard BEFORE UPDATE OR DELETE ON pii.conversation_executions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_conversation_execution();
CREATE FUNCTION pii.fence_conversation_artifact() RETURNS trigger LANGUAGE plpgsql AS $$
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
        OR NEW.expires_at>execution.expires_at OR NEW.expires_at<=clock_timestamp() THEN
        RAISE EXCEPTION 'conversation artifact lifecycle denied';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER conversation_artifact_fence BEFORE INSERT ON pii.conversation_artifacts
    FOR EACH ROW EXECUTE FUNCTION pii.fence_conversation_artifact();

-- Scrub private model copies on invalidation, including failed operations.
CREATE FUNCTION pii.fence_conversation_operation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS(SELECT 1 FROM pii.conversation_executions e WHERE e.run_ref=NEW.run_id
        AND NOT pii.conversation_execution_live(e.owner_scope,e.run_ref)) THEN
        NEW.record=jsonb_set(jsonb_set(NEW.record,'{result}','null'),'{request_snapshot}','null');
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER conversation_operation_fence BEFORE INSERT OR UPDATE ON pii.operations
    FOR EACH ROW EXECUTE FUNCTION pii.fence_conversation_operation();

ALTER FUNCTION pii.purge_expired_evidence(text,text) RENAME TO purge_expired_evidence_v36;
CREATE TABLE pii.conversation_execution_retention_audit (
    owner_scope text NOT NULL,operation_ref text NOT NULL,purged_count integer NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),PRIMARY KEY(owner_scope,operation_ref)
);
CREATE TRIGGER conversation_execution_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.conversation_execution_retention_audit FOR EACH ROW
    EXECUTE FUNCTION pii.guard_research_retention_audit();
CREATE FUNCTION pii.purge_expired_evidence(p_owner text,p_operation text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE total integer; extra integer:=0; count_rows integer; prior integer;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    SELECT purged_count INTO prior FROM pii.conversation_execution_retention_audit
        WHERE owner_scope=p_owner AND operation_ref=p_operation;
    IF FOUND THEN RETURN prior; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    -- Deny first. Terminal control receipts, operation usage and hashes survive.
    INSERT INTO pii.conversation_invalidations(owner_scope,turn_ref,reason_code)
        SELECT e.owner_scope,e.turn_ref,'CONTEXT_UNAVAILABLE' FROM pii.conversation_executions e
        WHERE e.owner_scope=p_owner AND NOT pii.conversation_execution_live(e.owner_scope,e.run_ref)
        ON CONFLICT DO NOTHING;
    UPDATE pii.conversation_executions e SET state='STALE'
        WHERE e.owner_scope=p_owner AND e.state IN ('ADMITTED','RUNNING','WAITING_FOR_USER')
        AND NOT pii.conversation_execution_live(e.owner_scope,e.run_ref);
    UPDATE pii.operations o SET record=jsonb_set(jsonb_set(o.record,'{result}','null'),
        '{request_snapshot}','null') FROM pii.conversation_executions e
        WHERE e.owner_scope=p_owner AND e.run_ref=o.run_id
        AND NOT pii.conversation_execution_live(e.owner_scope,e.run_ref);
    DELETE FROM pii.conversation_artifacts a USING pii.conversation_executions e
        WHERE a.owner_scope=p_owner AND e.owner_scope=a.owner_scope AND e.turn_ref=a.turn_ref
        AND NOT pii.conversation_execution_live(e.owner_scope,e.run_ref);
    GET DIAGNOSTICS count_rows=ROW_COUNT; extra:=extra+count_rows;
    total:=pii.purge_expired_evidence_v36(p_owner,p_operation);
    INSERT INTO pii.conversation_execution_retention_audit(owner_scope,operation_ref,purged_count)
        VALUES(p_owner,p_operation,total+extra);
    RETURN total+extra;
END $$;
ALTER FUNCTION pii.purge_expired_evidence(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence(text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence_v36(text,text) FROM PUBLIC;
DO $$ DECLARE grant_record record; BEGIN
    FOR grant_record IN SELECT r.rolname FROM pg_proc p
        CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a
        JOIN pg_roles r ON r.oid=a.grantee
        WHERE p.oid='pii.purge_expired_evidence_v36(text,text)'::regprocedure
        AND a.privilege_type='EXECUTE' AND a.grantee<>p.proowner
    LOOP
        EXECUTE format('GRANT EXECUTE ON FUNCTION pii.purge_expired_evidence(text,text) TO %I',
            grant_record.rolname);
        EXECUTE format('REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence_v36(text,text) FROM %I',
            grant_record.rolname);
    END LOOP;
END $$;
GRANT SELECT,UPDATE ON pii.conversation_executions TO pii_evidence_lifecycle;
GRANT SELECT,DELETE ON pii.conversation_artifacts TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.conversation_execution_retention_audit TO pii_evidence_lifecycle;
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
    GRANT SELECT,INSERT,UPDATE ON pii.conversation_executions TO pii_app;
    GRANT SELECT,INSERT ON pii.conversation_artifacts TO pii_app;
END IF; END $$;
INSERT INTO pii.schema_migrations(version) VALUES(37);

GRANT SELECT,INSERT ON pii.conversation_invalidations TO pii_evidence_lifecycle;
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
    GRANT SELECT,INSERT ON pii.conversation_invalidations TO pii_app;
END IF; END $$;
