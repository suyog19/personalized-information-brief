-- Additive review-version compatibility. Preserve every existing admission guard.
CREATE OR REPLACE FUNCTION pii.guard_world_revision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE latest integer; prior_kind text;
BEGIN
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.run_ref);
    IF NOT pii.world_context_live(NEW.owner_scope,NEW.run_ref) OR NOT EXISTS(
        SELECT 1 FROM pii.research_completions c WHERE c.owner_scope=NEW.owner_scope
        AND c.run_ref=NEW.run_ref AND c.body->>'disposition'<>'WITHHELD'
        AND c.body->'review'->>'assessment_version' IN (
            'independent-research-review-v0.3','independent-research-review-v0.4')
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
