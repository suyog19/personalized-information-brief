-- Pilot-history policy: phase2 review/handoff section 7 (approved 8 October).
-- No new IAM action or role membership. Separate private state, never C1 evidence.
CREATE TABLE pii.conversation_threads (
    owner_scope text NOT NULL, thread_ref text NOT NULL, tracking_ref text NOT NULL,
    brief_ref text NOT NULL, request_key text NOT NULL, request_fingerprint text NOT NULL,
    fence jsonb NOT NULL, state text NOT NULL CHECK (state IN ('ACTIVE','CLOSED','UNAVAILABLE')),
    revision bigint NOT NULL DEFAULT 0 CHECK(revision>=0),
    policy_ref text NOT NULL CHECK(policy_ref=
      'user-understanding-phase2-review-and-phase3-handoff-v0.1:section-7:pilot-history'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(), expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,thread_ref), UNIQUE(owner_scope,tracking_ref,brief_ref,request_key),
    CHECK(expires_at>created_at AND expires_at<=created_at+interval '30 days')
);
CREATE TABLE pii.conversation_turns (
    owner_scope text NOT NULL,thread_ref text NOT NULL,turn_ref text NOT NULL,
    request_key text NOT NULL,request_fingerprint text NOT NULL,revision bigint NOT NULL,
    admitted_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    state text NOT NULL CHECK(state IN ('ADMITTED','RUNNING','WAITING_FOR_USER','COMPLETED',
                                     'FAILED','CANCELLED','STALE')),
    response_code text NOT NULL CHECK(response_code IN
        ('UNAVAILABLE','WITHHELD','RECONCILIATION_REQUIRED')),
    PRIMARY KEY(owner_scope,turn_ref), UNIQUE(owner_scope,thread_ref,request_key),
    UNIQUE(owner_scope,thread_ref,revision),
    FOREIGN KEY(owner_scope,thread_ref) REFERENCES pii.conversation_threads(owner_scope,thread_ref)
);
CREATE TABLE pii.conversation_expressions (
    owner_scope text NOT NULL,turn_ref text NOT NULL,expression text NOT NULL,
    CHECK(length(expression) BETWEEN 1 AND 8000),
    PRIMARY KEY(owner_scope,turn_ref),
    FOREIGN KEY(owner_scope,turn_ref) REFERENCES pii.conversation_turns(owner_scope,turn_ref)
);
CREATE TRIGGER conversation_expression_immutable BEFORE UPDATE OR DELETE
    ON pii.conversation_expressions FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER conversation_turn_immutable BEFORE UPDATE OR DELETE
    ON pii.conversation_turns FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();

CREATE FUNCTION pii.guard_conversation_thread() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF ROW(NEW.owner_scope,NEW.thread_ref,NEW.tracking_ref,NEW.brief_ref,NEW.request_key,
           NEW.request_fingerprint,NEW.fence,NEW.policy_ref,NEW.created_at,NEW.expires_at)
       IS DISTINCT FROM ROW(OLD.owner_scope,OLD.thread_ref,OLD.tracking_ref,OLD.brief_ref,
           OLD.request_key,OLD.request_fingerprint,OLD.fence,OLD.policy_ref,OLD.created_at,OLD.expires_at)
       OR OLD.state='UNAVAILABLE' AND NEW.state<>'UNAVAILABLE'
       OR NEW.revision<>OLD.revision+1 THEN
        RAISE EXCEPTION 'immutable conversation admission or invalid revision';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER conversation_thread_guard BEFORE UPDATE ON pii.conversation_threads
    FOR EACH ROW EXECUTE FUNCTION pii.guard_conversation_thread();
CREATE TRIGGER conversation_thread_no_delete BEFORE DELETE ON pii.conversation_threads
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();

CREATE FUNCTION pii.fence_conversation_expression() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE selected_thread text; selected_tracking text;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(NEW.owner_scope||':retention',0));
    SELECT t.thread_ref,c.tracking_ref INTO selected_thread,selected_tracking
        FROM pii.conversation_turns t JOIN pii.conversation_threads c USING(owner_scope,thread_ref)
        WHERE t.owner_scope=NEW.owner_scope AND t.turn_ref=NEW.turn_ref;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=NEW.owner_scope AND id=selected_tracking FOR UPDATE;
    PERFORM 1 FROM pii.conversation_threads WHERE owner_scope=NEW.owner_scope
        AND thread_ref=selected_thread FOR UPDATE;
    IF NOT EXISTS(SELECT 1 FROM pii.conversation_turns t JOIN pii.conversation_threads c
        USING(owner_scope,thread_ref) WHERE t.owner_scope=NEW.owner_scope AND t.turn_ref=NEW.turn_ref
        AND c.state='ACTIVE' AND c.expires_at>clock_timestamp()) THEN
        RAISE EXCEPTION 'unavailable conversation';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER conversation_expression_fence BEFORE INSERT ON pii.conversation_expressions
    FOR EACH ROW EXECUTE FUNCTION pii.fence_conversation_expression();

CREATE TABLE pii.conversation_retention_audit (
    owner_scope text NOT NULL,operation_ref text NOT NULL,purged_count integer NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(owner_scope,operation_ref)
);
CREATE TRIGGER conversation_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.conversation_retention_audit FOR EACH ROW
    EXECUTE FUNCTION pii.guard_research_retention_audit();

-- Extend the EXISTING privileged lifecycle. Content-free turn receipts survive purge.
ALTER FUNCTION pii.purge_expired_evidence(text,text) RENAME TO purge_expired_evidence_v35;
CREATE FUNCTION pii.purge_expired_evidence(p_owner text,p_operation text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE total integer; extra integer; prior integer;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    SELECT purged_count INTO prior FROM pii.conversation_retention_audit
        WHERE owner_scope=p_owner AND operation_ref=p_operation;
    IF FOUND THEN RETURN prior; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    UPDATE pii.conversation_threads c SET state='UNAVAILABLE',revision=revision+1
        WHERE c.owner_scope=p_owner AND c.state<>'UNAVAILABLE'
        AND (c.expires_at<=clock_timestamp()
          OR NOT EXISTS(SELECT 1 FROM pii.tracking t WHERE t.owner_scope=c.owner_scope
                        AND t.id=c.tracking_ref AND t.removed_at IS NULL)
          OR NOT EXISTS(SELECT 1 FROM pii.final_briefs b WHERE b.owner_scope=c.owner_scope
                        AND b.brief_ref=c.brief_ref AND b.expires_at>clock_timestamp())
          OR EXISTS(SELECT 1 FROM pii.final_brief_revocations r WHERE r.owner_scope=c.owner_scope
                    AND r.brief_ref=c.brief_ref));
    DELETE FROM pii.conversation_expressions e USING pii.conversation_turns t,
        pii.conversation_threads c WHERE e.owner_scope=p_owner
        AND t.owner_scope=e.owner_scope AND t.turn_ref=e.turn_ref
        AND c.owner_scope=t.owner_scope AND c.thread_ref=t.thread_ref AND c.state='UNAVAILABLE';
    GET DIAGNOSTICS extra=ROW_COUNT;
    total:=pii.purge_expired_evidence_v35(p_owner,p_operation);
    INSERT INTO pii.conversation_retention_audit(owner_scope,operation_ref,purged_count)
        VALUES(p_owner,p_operation,total+extra);
    RETURN total+extra;
END $$;
ALTER FUNCTION pii.purge_expired_evidence(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence(text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence_v35(text,text) FROM PUBLIC;
-- Transfer only the prior narrow entry point's existing non-PUBLIC execution ACL.
-- No new principal obtains lifecycle authority; remove obsolete direct entry.
DO $$ DECLARE grant_record record; BEGIN
    FOR grant_record IN
        SELECT r.rolname FROM pg_proc p
        CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a
        JOIN pg_roles r ON r.oid=a.grantee
        WHERE p.oid='pii.purge_expired_evidence_v35(text,text)'::regprocedure
        AND a.privilege_type='EXECUTE' AND a.grantee<>p.proowner
    LOOP
        EXECUTE format('GRANT EXECUTE ON FUNCTION pii.purge_expired_evidence(text,text) TO %I',
                       grant_record.rolname);
        EXECUTE format('REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence_v35(text,text) FROM %I',
                       grant_record.rolname);
    END LOOP;
END $$;
GRANT SELECT,UPDATE ON pii.conversation_threads TO pii_evidence_lifecycle;
GRANT SELECT ON pii.conversation_turns TO pii_evidence_lifecycle;
GRANT SELECT,DELETE ON pii.conversation_expressions TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.conversation_retention_audit TO pii_evidence_lifecycle;
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT,UPDATE ON pii.conversation_threads TO pii_app;
        GRANT SELECT,INSERT ON pii.conversation_turns,pii.conversation_expressions TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(36);
