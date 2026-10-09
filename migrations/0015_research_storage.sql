-- Dormant research artifact family. No research execution or IAM permission.
CREATE UNIQUE INDEX tracking_owner_identity ON pii.tracking(owner_scope,id);
CREATE TABLE pii.research_runs (
    owner_scope text NOT NULL,
    run_ref text NOT NULL,
    tracking_ref text NOT NULL,
    conversation_id text NOT NULL,
    canonical_ref text NOT NULL,
    canonical_version integer NOT NULL CHECK(canonical_version>0),
    edit_token text NOT NULL,
    runtime_run_ref text NOT NULL UNIQUE,
    idempotency_key text NOT NULL,
    fingerprint text NOT NULL,
    admission jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL DEFAULT now()+interval '30 days',
    revoked_at timestamptz,
    published_at timestamptz,
    publication_fingerprint text,
    PRIMARY KEY(owner_scope,run_ref),
    UNIQUE(owner_scope,tracking_ref,idempotency_key),
    FOREIGN KEY(owner_scope,tracking_ref) REFERENCES pii.tracking(owner_scope,id),
    FOREIGN KEY(owner_scope,conversation_id,canonical_version)
        REFERENCES pii.canonical_versions(owner_scope,conversation_id,version),
    CHECK(expires_at>created_at AND expires_at<=created_at+interval '30 days'),
    CHECK((published_at IS NULL)=(publication_fingerprint IS NULL))
);
CREATE TABLE pii.research_observations (
    owner_scope text NOT NULL, run_ref text NOT NULL, observation_ref text NOT NULL,
    fingerprint text NOT NULL, body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref,observation_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE TABLE pii.research_publications (
    owner_scope text NOT NULL, run_ref text NOT NULL,
    body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,run_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE TABLE pii.research_retention_audit (
    owner_scope text NOT NULL, operation_ref text NOT NULL,
    purged_count integer NOT NULL, pending_count integer NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,operation_ref)
);
CREATE FUNCTION pii.guard_research_retention_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='INSERT' AND current_user='pii_evidence_lifecycle' THEN RETURN NEW; END IF;
    RAISE EXCEPTION 'controlled research retention audit';
END $$;
CREATE TRIGGER research_retention_audit_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.research_retention_audit FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();

-- Lock tracking first, then research, matching normal edit/remove transactions.
CREATE FUNCTION pii.check_research_live(p_owner text,p_run text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE r pii.research_runs; t pii.tracking;
BEGIN
    SELECT * INTO r FROM pii.research_runs WHERE owner_scope=p_owner AND run_ref=p_run;
    IF NOT FOUND THEN RAISE EXCEPTION 'research unavailable'; END IF;
    SELECT * INTO t FROM pii.tracking WHERE owner_scope=p_owner AND id=r.tracking_ref FOR UPDATE;
    SELECT * INTO r FROM pii.research_runs WHERE owner_scope=p_owner AND run_ref=p_run FOR UPDATE;
    IF t.removed_at IS NOT NULL OR t.record->>'state' IS DISTINCT FROM 'saved'
       OR t.record->>'edit_token' IS DISTINCT FROM r.edit_token
       OR t.record->>'canonical_ref' IS DISTINCT FROM r.canonical_ref
       OR (t.record->>'canonical_version')::integer IS DISTINCT FROM r.canonical_version
       OR r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp() THEN
        RAISE EXCEPTION 'research unavailable';
    END IF;
END $$;

CREATE FUNCTION pii.guard_research_run() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE t pii.tracking; canonical jsonb;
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
            IF NOT EXISTS(SELECT 1 FROM pii.research_publications
                WHERE owner_scope=OLD.owner_scope AND run_ref=OLD.run_ref) THEN
                RAISE EXCEPTION 'missing research publication';
            END IF;
        END IF;
        RETURN NEW;
    END IF;
    IF NEW.revoked_at IS NOT NULL OR NEW.published_at IS NOT NULL THEN
        RAISE EXCEPTION 'new research admission must be unpublished and live';
    END IF;
    SELECT * INTO t FROM pii.tracking WHERE owner_scope=NEW.owner_scope
        AND id=NEW.tracking_ref FOR UPDATE;
    IF NOT FOUND OR t.removed_at IS NOT NULL OR t.record->>'state' IS DISTINCT FROM 'saved'
       OR t.record->>'edit_token' IS DISTINCT FROM NEW.edit_token
       OR t.record->>'canonical_ref' IS DISTINCT FROM NEW.canonical_ref
       OR (t.record->>'canonical_version')::integer IS DISTINCT FROM NEW.canonical_version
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
CREATE TRIGGER research_run_guard BEFORE INSERT OR UPDATE OR DELETE ON pii.research_runs
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_run();

CREATE FUNCTION pii.guard_research_artifact() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.run_ref);
    IF EXISTS(SELECT 1 FROM pii.research_runs WHERE owner_scope=NEW.owner_scope
        AND run_ref=NEW.run_ref AND published_at IS NOT NULL) THEN
        RAISE EXCEPTION 'published research is immutable';
    END IF;
    IF TG_TABLE_NAME='research_observations' AND (SELECT count(*)
        FROM pii.research_observations WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref)>=100 THEN
        RAISE EXCEPTION 'research observation bound';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER research_observation_admission BEFORE INSERT ON pii.research_observations
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_artifact();
CREATE TRIGGER research_publication_admission BEFORE INSERT ON pii.research_publications
    FOR EACH ROW EXECUTE FUNCTION pii.guard_research_artifact();
CREATE TRIGGER research_observation_immutable BEFORE UPDATE OR DELETE ON pii.research_observations
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER research_publication_immutable BEFORE UPDATE OR DELETE ON pii.research_publications
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();

-- Edit admission invalidates the old run immediately, even if an edit later fails.
-- Tombstone and exact-version reads never relabel a historical result as current.
CREATE FUNCTION pii.revoke_tracking_research() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.removed_at IS NOT NULL OR NEW.record->>'state' IS DISTINCT FROM 'saved'
       OR NEW.record->>'edit_token' IS DISTINCT FROM OLD.record->>'edit_token'
       OR NEW.record->>'canonical_ref' IS DISTINCT FROM OLD.record->>'canonical_ref'
       OR NEW.record->>'canonical_version' IS DISTINCT FROM OLD.record->>'canonical_version' THEN
        UPDATE pii.research_runs SET revoked_at=coalesce(revoked_at,now())
            WHERE owner_scope=NEW.owner_scope AND tracking_ref=NEW.id;
        INSERT INTO pii.retention_run_revocations(owner_scope,run_id)
            SELECT owner_scope,runtime_run_ref FROM pii.research_runs
            WHERE owner_scope=NEW.owner_scope AND tracking_ref=NEW.id ON CONFLICT DO NOTHING;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tracking_research_fence AFTER UPDATE ON pii.tracking
    FOR EACH ROW EXECUTE FUNCTION pii.revoke_tracking_research();

-- Separate narrow entry point owned by the existing NOLOGIN lifecycle role.
-- No default EXECUTE grant; deployment must explicitly authorize its worker.
CREATE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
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
    END LOOP;
    INSERT INTO pii.research_retention_audit(owner_scope,operation_ref,purged_count,pending_count)
        VALUES(p_owner,p_operation,n,pending);
    RETURN QUERY SELECT n,pending;
END $$;
GRANT SELECT,INSERT,UPDATE,DELETE ON pii.research_runs,pii.research_observations,
    pii.research_publications,pii.research_retention_audit TO pii_evidence_lifecycle;
GRANT SELECT ON pii.canonical_versions TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_research_artifacts(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
INSERT INTO pii.schema_migrations(version) VALUES (15);
