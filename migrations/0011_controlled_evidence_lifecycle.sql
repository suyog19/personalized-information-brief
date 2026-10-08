-- A dedicated NOLOGIN function owner supplies DELETE authority. Ordinary writers
-- cannot opt into purge by setting a session variable or disabling a trigger.
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='pii_evidence_lifecycle') THEN
        CREATE ROLE pii_evidence_lifecycle NOLOGIN;
    END IF;
END $$;
ALTER TABLE pii.context_evidence ADD COLUMN created_at timestamptz;
ALTER TABLE pii.context_evidence ALTER COLUMN created_at SET DEFAULT now();
CREATE TABLE pii.evidence_revocations (
    owner_scope text NOT NULL, evidence_ref text NOT NULL, kind text NOT NULL,
    revoked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,evidence_ref,kind)
);
CREATE TABLE pii.retention_audit (
    owner_scope text NOT NULL, operation_ref text NOT NULL, purged_count integer NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(owner_scope,operation_ref)
);
CREATE TABLE pii.retention_run_revocations (
    owner_scope text NOT NULL, run_id text NOT NULL, PRIMARY KEY(owner_scope,run_id)
);
CREATE FUNCTION pii.guard_retention_command() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='UPDATE' AND current_user='pii_evidence_lifecycle'
       AND to_jsonb(NEW)-'outcome'=to_jsonb(OLD)-'outcome'
       AND EXISTS (SELECT 1 FROM pii.runs r WHERE r.run_id=OLD.run_id
            AND r.status IN ('COMPLETED','FAILED','CANCELLED')
            AND NEW.outcome=r.record->'snapshot') THEN RETURN NEW; END IF;
    RAISE EXCEPTION 'immutable PII command';
END $$;
DROP TRIGGER immutable_command ON pii.commands;
CREATE TRIGGER immutable_command BEFORE UPDATE OR DELETE ON pii.commands
    FOR EACH ROW EXECUTE FUNCTION pii.guard_retention_command();
CREATE OR REPLACE FUNCTION pii.guard_lifecycle_evidence() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='DELETE' AND current_user='pii_evidence_lifecycle' THEN RETURN OLD; END IF;
    RAISE EXCEPTION 'immutable PII evidence';
END $$;
-- Replace only the evidence guards; canonical task state stays immutable.
DROP TRIGGER immutable_evidence ON pii.evidence;
CREATE TRIGGER immutable_evidence BEFORE UPDATE OR DELETE ON pii.evidence
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
DROP TRIGGER immutable_context ON pii.context_evidence;
CREATE TRIGGER immutable_context BEFORE UPDATE OR DELETE ON pii.context_evidence
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
DROP TRIGGER immutable_learning_evidence ON pii.learning_evidence;
CREATE TRIGGER immutable_learning_evidence BEFORE UPDATE OR DELETE ON pii.learning_evidence
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE FUNCTION pii.reject_revoked_evidence_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM pii.evidence_revocations
               WHERE owner_scope=NEW.owner_scope AND evidence_ref=NEW.evidence_ref
               AND kind=TG_TABLE_NAME) THEN
        RAISE EXCEPTION 'revoked evidence identity';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER no_evidence_resurrection BEFORE INSERT ON pii.evidence
    FOR EACH ROW EXECUTE FUNCTION pii.reject_revoked_evidence_insert();
CREATE TRIGGER no_context_resurrection BEFORE INSERT ON pii.context_evidence
    FOR EACH ROW EXECUTE FUNCTION pii.reject_revoked_evidence_insert();
CREATE TRIGGER no_learning_resurrection BEFORE INSERT ON pii.learning_evidence
    FOR EACH ROW EXECUTE FUNCTION pii.reject_revoked_evidence_insert();

CREATE FUNCTION pii.purge_expired_evidence(p_owner text, p_operation text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE n integer := 0; c integer; prior integer;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    SELECT purged_count INTO prior FROM pii.retention_audit
        WHERE owner_scope=p_owner AND operation_ref=p_operation;
    IF FOUND THEN RETURN prior; END IF;
    -- Serialize cancellation, new starts, resumes and purge for this owner.
    PERFORM 1 FROM pii.runs WHERE owner_scope=p_owner FOR UPDATE;
    -- An admission that never obtained a Runtime run still contains raw input.
    -- Revoke its run identity before removing the source copy, so a late
    -- dispatcher cannot recreate it from a held command.
    INSERT INTO pii.retention_run_revocations(owner_scope,run_id)
        SELECT t.owner_scope,t.record->'start'->>'agent_run_id' FROM pii.tracking t
        WHERE t.owner_scope=p_owner AND (t.record->>'created_at')::timestamptz<=now()-interval '30 days'
        AND NOT EXISTS(SELECT 1 FROM pii.runs r WHERE r.run_id=t.record->'start'->>'agent_run_id')
        ON CONFLICT DO NOTHING;
    UPDATE pii.tracking t SET removed_at=coalesce(t.removed_at,now()),
        record=jsonb_set(jsonb_set(jsonb_set(t.record,'{start,input}',
            jsonb_build_object('conversation_id',t.record->'start'->'input'->'conversation_id')),
            '{removed_at}',to_jsonb(now())),'{removal_completed}','true')
        WHERE t.owner_scope=p_owner AND EXISTS(SELECT 1 FROM pii.retention_run_revocations d
            WHERE d.owner_scope=p_owner AND d.run_id=t.record->'start'->>'agent_run_id')
        AND NOT EXISTS(SELECT 1 FROM pii.runs r WHERE r.run_id=t.record->'start'->>'agent_run_id');
    UPDATE pii.tracking_changes c SET command=jsonb_set(c.command,'{record,start,input}',
        jsonb_build_object('conversation_id',c.command->'record'->'start'->'input'->'conversation_id'))
        WHERE EXISTS(SELECT 1 FROM pii.retention_run_revocations d
            WHERE d.owner_scope=p_owner AND d.run_id=c.command->'record'->'start'->>'agent_run_id')
        AND NOT EXISTS(SELECT 1 FROM pii.runs r
            WHERE r.run_id=c.command->'record'->'start'->>'agent_run_id');
    INSERT INTO pii.retention_run_revocations(owner_scope,run_id)
        SELECT r.owner_scope,r.run_id FROM pii.runs r WHERE r.owner_scope=p_owner AND (
            EXISTS(SELECT 1 FROM pii.evidence e WHERE e.owner_scope=p_owner
                AND e.conversation_id=r.conversation_id AND e.created_at<=now()-interval '30 days')
            OR EXISTS(SELECT 1 FROM pii.context_evidence e WHERE e.owner_scope=p_owner
                AND e.created_at<=now()-interval '30 days')
            OR (r.record->>'agent_definition'='knowledge-learning-v0.1' AND EXISTS(
                SELECT 1 FROM pii.learning_evidence e JOIN pii.learning_evidence_admission a
                USING(owner_scope,evidence_ref) WHERE e.owner_scope=p_owner
                AND (e.expires_at<=now() OR a.revoked)))) ON CONFLICT DO NOTHING;
    INSERT INTO pii.evidence_revocations(owner_scope,evidence_ref,kind)
        SELECT e.owner_scope,e.evidence_ref,'evidence' FROM pii.evidence e
        WHERE e.owner_scope=p_owner AND e.created_at<=now()-interval '30 days'
        AND NOT EXISTS (SELECT 1 FROM pii.runs r WHERE r.owner_scope=p_owner
            AND r.conversation_id=e.conversation_id
            AND r.status IN ('CREATED','RUNNING','WAITING_FOR_USER')) ON CONFLICT DO NOTHING;
    DELETE FROM pii.evidence e USING pii.evidence_revocations d
        WHERE e.owner_scope=p_owner AND d.owner_scope=e.owner_scope
        AND d.evidence_ref=e.evidence_ref AND d.kind='evidence';
    GET DIAGNOSTICS c=ROW_COUNT; n:=n+c;
    IF NOT EXISTS (SELECT 1 FROM pii.runs WHERE owner_scope=p_owner
                   AND status IN ('CREATED','RUNNING','WAITING_FOR_USER')) THEN
        INSERT INTO pii.evidence_revocations(owner_scope,evidence_ref,kind)
            SELECT owner_scope,evidence_ref,'context_evidence' FROM pii.context_evidence
            WHERE owner_scope=p_owner AND created_at<=now()-interval '30 days'
            ON CONFLICT DO NOTHING;
        DELETE FROM pii.context_evidence e USING pii.evidence_revocations d
            WHERE e.owner_scope=p_owner AND d.owner_scope=e.owner_scope
            AND d.evidence_ref=e.evidence_ref AND d.kind='context_evidence';
        GET DIAGNOSTICS c=ROW_COUNT; n:=n+c;
    END IF;
    INSERT INTO pii.evidence_revocations(owner_scope,evidence_ref,kind)
        SELECT e.owner_scope,e.evidence_ref,'learning_evidence' FROM pii.learning_evidence e
        JOIN pii.learning_evidence_admission a USING(owner_scope,evidence_ref)
        WHERE e.owner_scope=p_owner AND (e.expires_at<=now() OR a.revoked)
        AND NOT EXISTS (SELECT 1 FROM pii.runs WHERE owner_scope=p_owner
            AND status IN ('CREATED','RUNNING','WAITING_FOR_USER'))
        ON CONFLICT DO NOTHING;
    UPDATE pii.learning_evidence_admission a SET revoked=true
        FROM pii.evidence_revocations d WHERE a.owner_scope=p_owner
        AND d.owner_scope=a.owner_scope AND d.evidence_ref=a.evidence_ref
        AND d.kind='learning_evidence';
    DELETE FROM pii.learning_evidence e USING pii.evidence_revocations d
        WHERE e.owner_scope=p_owner AND d.owner_scope=e.owner_scope
        AND d.evidence_ref=e.evidence_ref AND d.kind='learning_evidence';
    GET DIAGNOSTICS c=ROW_COUNT; n:=n+c;
    -- Technical recovery data is disposable after terminal completion + 30 days.
    DELETE FROM pii.operations o USING pii.runs r WHERE r.owner_scope=p_owner
        AND o.run_id=r.run_id AND r.status IN ('COMPLETED','FAILED','CANCELLED')
        AND (r.created_at<=now()-interval '30 days' OR EXISTS (
            SELECT 1 FROM pii.retention_run_revocations d WHERE d.owner_scope=p_owner AND d.run_id=r.run_id));
    DELETE FROM pii.interactions i USING pii.runs r WHERE r.owner_scope=p_owner
        AND i.run_id=r.run_id AND r.status IN ('COMPLETED','FAILED','CANCELLED')
        AND (r.created_at<=now()-interval '30 days' OR EXISTS (
            SELECT 1 FROM pii.retention_run_revocations d WHERE d.owner_scope=p_owner AND d.run_id=r.run_id));
    UPDATE pii.runs SET record=jsonb_set(record,'{working_state}','{}')
        WHERE owner_scope=p_owner AND status IN ('COMPLETED','FAILED','CANCELLED')
        AND (created_at<=now()-interval '30 days' OR EXISTS (
            SELECT 1 FROM pii.retention_run_revocations d WHERE d.owner_scope=p_owner AND d.run_id=pii.runs.run_id));
    UPDATE pii.commands c SET outcome=r.record->'snapshot'
        FROM pii.runs r WHERE c.run_id=r.run_id AND r.owner_scope=p_owner
        AND r.status IN ('COMPLETED','FAILED','CANCELLED')
        AND (r.created_at<=now()-interval '30 days' OR EXISTS (
            SELECT 1 FROM pii.retention_run_revocations d WHERE d.owner_scope=p_owner AND d.run_id=r.run_id));
    -- Product admission/response records duplicate raw conversational input.
    -- Keep task identity, canonical linkage and fingerprints; remove source text
    -- only after the associated execution is terminal and eligible for expiry.
    UPDATE pii.tracking t SET record=jsonb_set(t.record,'{start,input}',
        jsonb_build_object('conversation_id',t.record->'start'->'input'->'conversation_id'))
        FROM pii.runs r WHERE t.owner_scope=p_owner AND r.owner_scope=p_owner
        AND t.record->'start'->>'agent_run_id'=r.run_id
        AND r.status IN ('COMPLETED','FAILED','CANCELLED')
        AND EXISTS(SELECT 1 FROM pii.retention_run_revocations d
            WHERE d.owner_scope=p_owner AND d.run_id=r.run_id);
    UPDATE pii.tracking_responses c SET command=jsonb_set(
        jsonb_set(c.command,'{request,response,payload}','{}'),'{dispatched}','true')
        FROM pii.runs r WHERE c.owner_scope=p_owner AND r.owner_scope=p_owner
        AND c.command->'request'->>'agent_run_id'=r.run_id
        AND r.status IN ('COMPLETED','FAILED','CANCELLED')
        AND EXISTS(SELECT 1 FROM pii.retention_run_revocations d
            WHERE d.owner_scope=p_owner AND d.run_id=r.run_id);
    UPDATE pii.tracking_changes c SET command=jsonb_set(c.command,'{record,start,input}',
        jsonb_build_object('conversation_id',c.command->'record'->'start'->'input'->'conversation_id'))
        FROM pii.runs r WHERE r.owner_scope=p_owner
        AND c.command->'record'->'start'->>'agent_run_id'=r.run_id
        AND r.status IN ('COMPLETED','FAILED','CANCELLED')
        AND EXISTS(SELECT 1 FROM pii.retention_run_revocations d
            WHERE d.owner_scope=p_owner AND d.run_id=r.run_id);
    DELETE FROM pii.user_knowledge_history WHERE owner_scope=p_owner
        AND retired_at<=now()-interval '30 days';
    INSERT INTO pii.retention_audit(owner_scope,operation_ref,purged_count)
        VALUES(p_owner,p_operation,n);
    RETURN n;
END $$;
GRANT USAGE ON SCHEMA pii TO pii_evidence_lifecycle;
GRANT SELECT,INSERT,UPDATE,DELETE ON pii.evidence,pii.context_evidence,
    pii.learning_evidence,pii.learning_evidence_admission,pii.evidence_revocations,
    pii.retention_audit,pii.runs,pii.operations,pii.interactions,pii.commands,
    pii.user_knowledge_history,pii.retention_run_revocations,pii.tracking,
    pii.tracking_responses,pii.tracking_changes TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_expired_evidence(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_expired_evidence(text,text) FROM PUBLIC;
-- Deployment must grant EXECUTE only to its authenticated retention worker role.
INSERT INTO pii.schema_migrations(version) VALUES (11);
