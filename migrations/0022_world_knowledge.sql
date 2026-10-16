-- Owner-bounded derived world understanding. No cross-owner publication grant.
CREATE TABLE pii.world_versions (
    owner_scope text NOT NULL, identity_ref text NOT NULL CHECK(identity_ref ~ '^wld_[a-f0-9]{32}$'),
    revision integer NOT NULL,
    kind text NOT NULL, recorded_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,identity_ref,revision)
);
CREATE TRIGGER world_version_immutable BEFORE UPDATE OR DELETE ON pii.world_versions
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TABLE pii.world_revisions (
    owner_scope text NOT NULL, identity_ref text NOT NULL CHECK(identity_ref ~ '^wld_[a-f0-9]{32}$'),
    revision integer NOT NULL,
    run_ref text NOT NULL, kind text NOT NULL, body jsonb NOT NULL,
    PRIMARY KEY(owner_scope,identity_ref,revision),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs,
    CHECK(revision>0 AND body->'update'->>'identity_ref'=identity_ref),
    CHECK((body->>'revision')::integer=revision AND body->>'run_ref'=run_ref)
);
CREATE INDEX world_text ON pii.world_revisions USING gin(
    to_tsvector('simple', (body->'update'->>'title')||' '||(body->'update'->>'understanding')));
CREATE INDEX world_by_run ON pii.world_revisions(owner_scope,run_ref);
-- Flat, transitive provenance for both stored revisions and consuming executions.
-- No narrative/source content in these retained control identities.
CREATE TABLE pii.world_dependencies (
    owner_scope text NOT NULL, consumer_run_ref text NOT NULL, source_run_ref text NOT NULL,
    expires_at timestamptz NOT NULL,
    PRIMARY KEY(owner_scope,consumer_run_ref,source_run_ref),
    FOREIGN KEY(owner_scope,consumer_run_ref) REFERENCES pii.research_runs,
    FOREIGN KEY(owner_scope,source_run_ref) REFERENCES pii.research_runs,
    CHECK(consumer_run_ref<>source_run_ref)
);
CREATE TABLE pii.world_commits (
    owner_scope text NOT NULL, run_ref text NOT NULL, fingerprint text NOT NULL,
    status text NOT NULL CHECK(status IN ('COMMITTED','CONFLICT','WITHHELD')),
    PRIMARY KEY(owner_scope,run_ref),
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE FUNCTION pii.world_context_live(p_owner text,p_run text) RETURNS boolean
LANGUAGE sql STABLE AS $$
    SELECT NOT EXISTS(SELECT 1 FROM pii.world_dependencies d
        JOIN pii.research_runs r ON r.owner_scope=d.owner_scope AND r.run_ref=d.source_run_ref
        WHERE d.owner_scope=p_owner AND d.consumer_run_ref=p_run
        AND (d.expires_at<=statement_timestamp() OR r.expires_at<=statement_timestamp()
             OR r.revoked_at IS NOT NULL OR EXISTS(
                 SELECT 1 FROM pii.research_source_permits p
                 WHERE p.owner_scope=r.owner_scope AND p.run_ref=r.run_ref
                 AND (p.body->>'expires_at')::timestamptz<=statement_timestamp())))
$$;
CREATE FUNCTION pii.guard_world_revision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE latest integer; prior_kind text;
BEGIN
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.run_ref);
    IF NOT pii.world_context_live(NEW.owner_scope,NEW.run_ref) OR NOT EXISTS(
        SELECT 1 FROM pii.research_completions c WHERE c.owner_scope=NEW.owner_scope
        AND c.run_ref=NEW.run_ref AND c.body->>'disposition'<>'WITHHELD'
        AND c.body->'review'->>'assessment_version'='independent-research-review-v0.3'
        AND c.body->'proposal'->'world_knowledge'->'updates' @> jsonb_build_array(NEW.body->'update')
    ) THEN RAISE EXCEPTION 'world knowledge requires reviewed research'; END IF;
    SELECT coalesce(max(revision),0) INTO latest FROM pii.world_versions
        WHERE owner_scope=NEW.owner_scope AND identity_ref=NEW.identity_ref;
    IF NEW.revision<>latest+1 THEN RAISE EXCEPTION 'world revision conflict'; END IF;
    SELECT kind INTO prior_kind FROM pii.world_versions WHERE owner_scope=NEW.owner_scope
        AND identity_ref=NEW.identity_ref ORDER BY revision DESC LIMIT 1;
    IF prior_kind IS NOT NULL AND prior_kind<>NEW.kind THEN
        RAISE EXCEPTION 'world identity kind immutable';
    END IF;
    INSERT INTO pii.world_versions VALUES(NEW.owner_scope,NEW.identity_ref,NEW.revision,NEW.kind,
        (NEW.body->>'recorded_at')::timestamptz);
    RETURN NEW;
END $$;
CREATE TRIGGER world_admission BEFORE INSERT ON pii.world_revisions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_world_revision();
CREATE TRIGGER world_revision_immutable BEFORE UPDATE OR DELETE ON pii.world_revisions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_lifecycle_evidence();
CREATE TRIGGER world_dependency_immutable BEFORE UPDATE OR DELETE ON pii.world_dependencies
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE FUNCTION pii.guard_world_dependency() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.consumer_run_ref);
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.source_run_ref);
    IF EXISTS(SELECT 1 FROM pii.research_completions c WHERE c.owner_scope=NEW.owner_scope
        AND c.run_ref=NEW.consumer_run_ref) OR NOT EXISTS(
        SELECT 1 FROM pii.research_launches l WHERE l.owner_scope=NEW.owner_scope
        AND l.run_ref=NEW.consumer_run_ref
        AND l.body->'program'->>'world_knowledge_approval_ref' IS NOT NULL
    ) THEN RAISE EXCEPTION 'world consumption requires an unfinished approved investigation'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER world_dependency_admission BEFORE INSERT ON pii.world_dependencies
    FOR EACH ROW EXECUTE FUNCTION pii.guard_world_dependency();
CREATE TRIGGER world_commit_immutable BEFORE UPDATE OR DELETE ON pii.world_commits
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE FUNCTION pii.revoke_world_consumers() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.revoked_at IS NOT NULL AND OLD.revoked_at IS NULL THEN
        UPDATE pii.research_runs r SET revoked_at=coalesce(r.revoked_at,NEW.revoked_at)
            FROM pii.world_dependencies d WHERE d.owner_scope=NEW.owner_scope
            AND d.source_run_ref=NEW.run_ref AND r.owner_scope=d.owner_scope
            AND r.run_ref=d.consumer_run_ref AND r.revoked_at IS NULL;
        INSERT INTO pii.final_brief_revocations(owner_scope,brief_ref)
            SELECT b.owner_scope,b.brief_ref FROM pii.final_briefs b
            JOIN pii.world_dependencies d ON d.owner_scope=b.owner_scope
                AND d.consumer_run_ref=b.run_ref
            WHERE d.owner_scope=NEW.owner_scope AND d.source_run_ref=NEW.run_ref
            ON CONFLICT DO NOTHING;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER world_source_withdrawal AFTER UPDATE OF revoked_at ON pii.research_runs
    FOR EACH ROW EXECUTE FUNCTION pii.revoke_world_consumers();

-- Extend the existing controlled lifecycle. Never extend source retention or erase ledgers.
CREATE TABLE pii.world_retention_audit (
    owner_scope text NOT NULL, operation_ref text NOT NULL, purged_count integer NOT NULL,
    pending_count integer NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,operation_ref)
);
CREATE TRIGGER world_retention_guard BEFORE INSERT OR UPDATE OR DELETE
    ON pii.world_retention_audit FOR EACH ROW EXECUTE FUNCTION pii.guard_research_retention_audit();
ALTER FUNCTION pii.purge_research_artifacts(text,text) RENAME TO purge_research_artifacts_v21;
CREATE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE n integer; pending integer; extra integer;
BEGIN
    IF p_operation IS NULL OR btrim(p_operation)='' OR length(p_operation)>256 THEN
        RAISE EXCEPTION 'bounded operation required';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    RETURN QUERY SELECT a.purged_count,a.pending_count FROM pii.world_retention_audit a
        WHERE a.owner_scope=p_owner AND a.operation_ref=p_operation;
    IF FOUND THEN RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    UPDATE pii.research_runs r SET revoked_at=coalesce(r.revoked_at,now())
        WHERE r.owner_scope=p_owner AND r.revoked_at IS NULL AND (
            r.expires_at<=clock_timestamp() OR NOT pii.world_context_live(r.owner_scope,r.run_ref)
            OR EXISTS(SELECT 1 FROM pii.research_launches l WHERE l.owner_scope=r.owner_scope
                AND l.run_ref=r.run_ref
                AND (l.body->'program'->>'expires_at')::timestamptz<=clock_timestamp())
            OR EXISTS(SELECT 1 FROM pii.research_source_permits p
                WHERE p.owner_scope=r.owner_scope AND p.run_ref=r.run_ref
                AND (p.body->>'expires_at')::timestamptz<=clock_timestamp()));
    DELETE FROM pii.world_revisions w USING pii.research_runs r
        WHERE w.owner_scope=p_owner AND r.owner_scope=w.owner_scope AND r.run_ref=w.run_ref
        AND (r.revoked_at IS NOT NULL OR (w.body->>'expires_at')::timestamptz<=clock_timestamp());
    GET DIAGNOSTICS extra=ROW_COUNT;
    SELECT v.purged_count,v.pending_count INTO n,pending
        FROM pii.purge_research_artifacts_v21(p_owner,p_operation) v;
    INSERT INTO pii.world_retention_audit VALUES(p_owner,p_operation,n+extra,pending,now());
    RETURN QUERY SELECT n+extra,pending;
END $$;
GRANT SELECT,DELETE ON pii.world_revisions TO pii_evidence_lifecycle;
GRANT SELECT ON pii.world_dependencies TO pii_evidence_lifecycle;
GRANT INSERT ON pii.final_brief_revocations TO pii_evidence_lifecycle;
GRANT SELECT,INSERT ON pii.world_retention_audit TO pii_evidence_lifecycle;
ALTER FUNCTION pii.purge_research_artifacts(text,text) OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.world_revisions,pii.world_versions,pii.world_dependencies,pii.world_commits TO pii_app;
        REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v21(text,text) FROM pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(22);
