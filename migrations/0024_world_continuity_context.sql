-- Additive review-version compatibility. Preserve every existing admission guard.
CREATE OR REPLACE FUNCTION pii.guard_world_revision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE latest integer; prior_kind text;
BEGIN
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.run_ref);
    IF NOT pii.world_context_live(NEW.owner_scope,NEW.run_ref) OR NOT EXISTS(
        SELECT 1 FROM pii.research_completions c WHERE c.owner_scope=NEW.owner_scope
        AND c.run_ref=NEW.run_ref AND c.body->>'disposition'<>'WITHHELD'
        AND c.body->'review'->>'assessment_version' IN (
            'independent-research-review-v0.3','independent-research-review-v0.4',
            'independent-research-review-v0.5')
        AND c.body->'proposal'->'world_knowledge'->'updates' @> jsonb_build_array(NEW.body->'update')
    ) THEN RAISE EXCEPTION 'world knowledge requires reviewed research'; END IF;
    IF EXISTS(SELECT 1 FROM pii.research_completions c
        WHERE c.owner_scope=NEW.owner_scope AND c.run_ref=NEW.run_ref
        AND c.body->'review'->>'assessment_version'='independent-research-review-v0.5'
        AND (jsonb_typeof(c.body->'review'->'continuity_checks') IS DISTINCT FROM 'array'
            OR EXISTS(SELECT 1 FROM jsonb_array_elements(c.body->'review'->'continuity_checks') k
                WHERE k->>'judgment' IN ('DUPLICATE','UNRESOLVED'))
            OR EXISTS(SELECT 1 FROM jsonb_array_elements(
                c.body->'proposal'->'world_knowledge'->'context') candidate
                WHERE candidate->'update'->>'kind'='SIGNAL' AND NOT EXISTS(
                    SELECT 1 FROM jsonb_array_elements(c.body->'review'->'continuity_checks') k
                    WHERE k->>'candidate_ref'=candidate->'update'->>'identity_ref'
                    AND (k->>'candidate_version')::integer=(candidate->>'revision')::integer))
            OR EXISTS(SELECT 1 FROM jsonb_array_elements(
                c.body->'proposal'->'world_knowledge'->'context') candidate
                CROSS JOIN jsonb_array_elements(
                    c.body->'proposal'->'world_knowledge'->'updates') proposed
                WHERE candidate->'update'->>'kind'='SIGNAL' AND proposed->>'kind'='SIGNAL'
                AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(
                    c.body->'review'->'continuity_checks') k
                    WHERE k->>'candidate_ref'=candidate->'update'->>'identity_ref'
                    AND (k->>'candidate_version')::integer=(candidate->>'revision')::integer
                    AND k->'proposed_signal_refs' ? (proposed->>'identity_ref')))))
    THEN RAISE EXCEPTION 'world continuity requires evaluated candidates'; END IF;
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

-- Owner-scoped generation fences candidate selection against concurrent commits.
CREATE TABLE pii.world_continuity_epochs (
    owner_scope text PRIMARY KEY, revision bigint NOT NULL CHECK(revision>=0)
);
INSERT INTO pii.world_continuity_epochs SELECT DISTINCT owner_scope,1 FROM pii.world_versions;
CREATE FUNCTION pii.advance_world_continuity_epoch() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
BEGIN
    INSERT INTO pii.world_continuity_epochs(owner_scope,revision)
        VALUES(CASE WHEN TG_OP='DELETE' THEN OLD.owner_scope ELSE NEW.owner_scope END,1)
        ON CONFLICT(owner_scope) DO UPDATE SET revision=pii.world_continuity_epochs.revision+1;
    RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION pii.advance_world_continuity_epoch() FROM PUBLIC;
CREATE TRIGGER world_continuity_generation AFTER INSERT OR DELETE ON pii.world_revisions
    FOR EACH ROW EXECUTE FUNCTION pii.advance_world_continuity_epoch();
CREATE INDEX world_continuity_runs ON pii.world_revisions(owner_scope,run_ref);
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT ON pii.world_continuity_epochs TO pii_app;
    END IF;
END $$;
-- 0023 omitted its marker; record it here without rewriting the historic file.
INSERT INTO pii.schema_migrations(version) VALUES(23) ON CONFLICT DO NOTHING;
INSERT INTO pii.schema_migrations(version) VALUES(24);
