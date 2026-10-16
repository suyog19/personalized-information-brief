-- Additive v0.7 review policy; unchanged response shape and no record rewrites.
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
            'independent-research-review-v0.5','independent-research-review-v0.6',
            'independent-research-review-v0.7')
        AND c.body->'proposal'->'world_knowledge'->'updates' @> jsonb_build_array(NEW.body->'update')
    ) THEN RAISE EXCEPTION 'world knowledge requires reviewed research'; END IF;
    IF EXISTS(SELECT 1 FROM pii.research_completions c
        WHERE c.owner_scope=NEW.owner_scope AND c.run_ref=NEW.run_ref
        AND c.body->'review'->>'assessment_version' IN (
            'independent-research-review-v0.5','independent-research-review-v0.6',
            'independent-research-review-v0.7')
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
    IF EXISTS(SELECT 1 FROM pii.research_completions c
        WHERE c.owner_scope=NEW.owner_scope AND c.run_ref=NEW.run_ref
        AND c.body->'review'->>'assessment_version' IN (
            'independent-research-review-v0.6','independent-research-review-v0.7')
        AND (jsonb_typeof(c.body->'review'->'historical_duplicates') IS DISTINCT FROM 'array'
            OR EXISTS(SELECT 1 FROM jsonb_array_elements(c.body->'review'->'historical_duplicates') d
                WHERE d->>'duplicate_ref'=d->>'original_ref'
                OR NOT EXISTS(SELECT 1 FROM jsonb_array_elements(
                    c.body->'proposal'->'world_knowledge'->'context') candidate
                    WHERE candidate->'update'->>'kind'='SIGNAL'
                    AND candidate->'update'->>'identity_ref'=d->>'duplicate_ref'
                    AND candidate->>'revision'=d->>'duplicate_version')
                OR NOT EXISTS(SELECT 1 FROM jsonb_array_elements(
                    c.body->'proposal'->'world_knowledge'->'context') candidate
                    WHERE candidate->'update'->>'kind'='SIGNAL'
                    AND candidate->'update'->>'identity_ref'=d->>'original_ref'
                    AND candidate->>'revision'=d->>'original_version'))
            OR EXISTS(SELECT 1 FROM jsonb_array_elements(c.body->'review'->'continuity_checks') k
                WHERE k->>'judgment'='ACKNOWLEDGED_DUPLICATE' AND NOT EXISTS(
                    SELECT 1 FROM jsonb_array_elements(c.body->'review'->'historical_duplicates') d
                    WHERE d->>'duplicate_ref'=k->>'candidate_ref'
                    AND d->>'duplicate_version'=k->>'candidate_version'
                    AND k->'proposed_signal_refs'=jsonb_build_array(d->>'original_ref')
                    AND EXISTS(SELECT 1 FROM jsonb_array_elements(
                        c.body->'review'->'continuity_checks') o
                        WHERE o->>'candidate_ref'=d->>'original_ref'
                        AND o->>'candidate_version'=d->>'original_version'
                        AND o->>'judgment'='CONTINUES'
                        AND o->'proposed_signal_refs'=jsonb_build_array(d->>'original_ref'))))))
    THEN RAISE EXCEPTION 'world historical duplicate requires exact reviewed relationship'; END IF;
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

INSERT INTO pii.schema_migrations(version) VALUES(26);
