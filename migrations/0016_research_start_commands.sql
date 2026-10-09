-- Immutable application launch outbox. No provider or agent is enabled by migration.
CREATE TABLE pii.research_start_commands (
    owner_scope text NOT NULL,
    run_ref text NOT NULL,
    fingerprint text NOT NULL,
    body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE FUNCTION pii.guard_research_start_command() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r pii.research_runs;
BEGIN
    IF TG_OP='DELETE' THEN
        IF current_user='pii_evidence_lifecycle' THEN RETURN OLD; END IF;
        RAISE EXCEPTION 'controlled research command purge';
    END IF;
    IF TG_OP='UPDATE' THEN RAISE EXCEPTION 'immutable research start command'; END IF;
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.run_ref);
    SELECT * INTO r FROM pii.research_runs WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref;
    IF NEW.body->>'agent_run_id' IS DISTINCT FROM r.runtime_run_ref
       OR NEW.body->'input'->>'research_run_ref' IS DISTINCT FROM r.run_ref
       OR NEW.body->'input'->>'conversation_id' IS DISTINCT FROM r.conversation_id
       OR NEW.body->'input'->'intent'->>'canonical_ref' IS DISTINCT FROM r.canonical_ref
       OR (NEW.body->'input'->'intent'->>'canonical_version')::integer IS DISTINCT FROM r.canonical_version
       OR NEW.body->'input'->'canonical_intent' IS DISTINCT FROM
          (SELECT body FROM pii.canonical_versions WHERE owner_scope=r.owner_scope
           AND conversation_id=r.conversation_id AND version=r.canonical_version)
       OR NEW.body->'principal' IS DISTINCT FROM
          (SELECT record->'start'->'principal' FROM pii.tracking
           WHERE owner_scope=r.owner_scope AND id=r.tracking_ref) THEN
        RAISE EXCEPTION 'research command lineage mismatch';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER research_start_command_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.research_start_commands FOR EACH ROW EXECUTE FUNCTION pii.guard_research_start_command();
GRANT SELECT,INSERT,DELETE ON pii.research_start_commands TO pii_evidence_lifecycle;
-- Extend the existing controlled expiry to unpublished launch payloads.
CREATE OR REPLACE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE r pii.research_runs; c integer; n integer:=0; pending integer:=0;
BEGIN
    IF p_operation IS NULL OR btrim(p_operation)='' OR length(p_operation)>256 THEN
        RAISE EXCEPTION 'bounded operation required';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    RETURN QUERY SELECT a.purged_count,a.pending_count FROM pii.research_retention_audit a
        WHERE a.owner_scope=p_owner AND a.operation_ref=p_operation;
    IF FOUND THEN RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    FOR r IN SELECT * FROM pii.research_runs WHERE owner_scope=p_owner
        AND (revoked_at IS NOT NULL OR expires_at<=clock_timestamp()) ORDER BY run_ref FOR UPDATE LOOP
        UPDATE pii.research_runs SET revoked_at=coalesce(revoked_at,now())
            WHERE owner_scope=p_owner AND run_ref=r.run_ref;
        INSERT INTO pii.retention_run_revocations(owner_scope,run_id)
            VALUES(p_owner,r.runtime_run_ref) ON CONFLICT DO NOTHING;
        PERFORM 1 FROM pii.runs WHERE run_id=r.runtime_run_ref FOR UPDATE;
        IF EXISTS(SELECT 1 FROM pii.runs WHERE run_id=r.runtime_run_ref
                  AND status IN ('CREATED','RUNNING','WAITING_FOR_USER')) THEN
            pending:=pending+1; CONTINUE;
        END IF;
        DELETE FROM pii.research_observations WHERE owner_scope=p_owner AND run_ref=r.run_ref;
        GET DIAGNOSTICS c=ROW_COUNT; n:=n+c;
        DELETE FROM pii.research_publications WHERE owner_scope=p_owner AND run_ref=r.run_ref;
        GET DIAGNOSTICS c=ROW_COUNT; n:=n+c;
        DELETE FROM pii.research_start_commands WHERE owner_scope=p_owner AND run_ref=r.run_ref;
        GET DIAGNOSTICS c=ROW_COUNT; n:=n+c;
    END LOOP;
    INSERT INTO pii.research_retention_audit(owner_scope,operation_ref,purged_count,pending_count)
        VALUES(p_owner,p_operation,n,pending);
    RETURN QUERY SELECT n,pending;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (16);
