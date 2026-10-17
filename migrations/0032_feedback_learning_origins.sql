-- Cluster 5: original feedback is not learning permission. No historical backfill.
CREATE TABLE pii.feedback_learning_origins (
    owner_scope text NOT NULL, feedback_ref text NOT NULL,
    tracking_ref text NOT NULL, edit_token text NOT NULL,
    canonical_ref text NOT NULL, canonical_version integer NOT NULL,
    captured_at timestamptz NOT NULL, capture_generation bigint,
    controls_revision bigint, evidence_cutoff timestamptz,
    PRIMARY KEY(owner_scope,feedback_ref)
);
CREATE TRIGGER feedback_origin_immutable BEFORE UPDATE OR DELETE
    ON pii.feedback_learning_origins FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();

CREATE FUNCTION pii.capture_feedback_eligibility() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE b pii.final_briefs; t pii.tracking; g record;
BEGIN
    SELECT * INTO STRICT b FROM pii.final_briefs
        WHERE owner_scope=NEW.owner_scope AND brief_ref=NEW.brief_ref;
    SELECT * INTO STRICT t FROM pii.tracking
        WHERE owner_scope=NEW.owner_scope AND id=b.tracking_ref FOR UPDATE;
    SELECT k.generation,k.evidence_cutoff,c.revision,c.learning_enabled INTO g
        FROM pii.user_knowledge_generations k JOIN pii.user_knowledge_controls c
        USING(tenant_scope,owner_scope) WHERE k.owner_scope=NEW.owner_scope FOR UPDATE OF k;
    INSERT INTO pii.feedback_learning_origins VALUES (
        NEW.owner_scope,NEW.feedback_ref,b.tracking_ref,t.record->>'edit_token',
        b.body->'intent'->>'canonical_ref',(b.body->'intent'->>'canonical_version')::integer,
        clock_timestamp(),CASE WHEN g.learning_enabled THEN g.generation END,
        g.revision,g.evidence_cutoff);
    RETURN NEW;
END $$;
CREATE TRIGGER capture_feedback_learning AFTER INSERT ON pii.attention_feedback
    FOR EACH ROW EXECUTE FUNCTION pii.capture_feedback_eligibility();

CREATE FUNCTION pii.feedback_origin_live(p_owner text,p_feedback text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT EXISTS(SELECT 1 FROM pii.feedback_learning_origins o
        JOIN pii.attention_feedback f USING(owner_scope,feedback_ref)
        JOIN pii.final_briefs b ON b.owner_scope=f.owner_scope AND b.brief_ref=f.brief_ref
        JOIN pii.tracking t ON t.owner_scope=o.owner_scope AND t.id=o.tracking_ref
        JOIN pii.user_knowledge_generations g ON g.owner_scope=o.owner_scope
        JOIN pii.user_knowledge_controls c ON c.tenant_scope=g.tenant_scope
            AND c.owner_scope=g.owner_scope
        WHERE o.owner_scope=p_owner AND o.feedback_ref=p_feedback
        AND o.capture_generation IS NOT NULL AND c.learning_enabled
        AND c.revision=o.controls_revision
        AND g.evidence_cutoff IS NOT DISTINCT FROM o.evidence_cutoff
        AND (g.evidence_cutoff IS NULL OR o.captured_at>g.evidence_cutoff)
        AND t.removed_at IS NULL AND t.record->>'edit_token'=o.edit_token
        AND t.record->>'canonical_ref'=o.canonical_ref
        AND (t.record->>'canonical_version')::integer=o.canonical_version
        AND b.tracking_ref=o.tracking_ref AND b.run_ref=f.run_ref
        AND b.expires_at>clock_timestamp() AND f.expires_at>clock_timestamp()
        AND NOT EXISTS(SELECT 1 FROM pii.final_brief_revocations v
            WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref)
        AND NOT EXISTS(SELECT 1 FROM pii.evidence_revocations v
            WHERE v.owner_scope=o.owner_scope AND v.evidence_ref=o.feedback_ref)
        AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(b.body->'permits') p
            WHERE (p->>'expires_at')::timestamptz<=clock_timestamp()))
$$;

CREATE TABLE pii.feedback_learning_evidence (
    owner_scope text NOT NULL,evidence_ref text NOT NULL,feedback_ref text NOT NULL,
    PRIMARY KEY(owner_scope,evidence_ref),
    FOREIGN KEY(owner_scope,feedback_ref) REFERENCES pii.feedback_learning_origins
);
CREATE TRIGGER feedback_evidence_origin_immutable BEFORE UPDATE OR DELETE
    ON pii.feedback_learning_evidence FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE FUNCTION pii.guard_feedback_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE deadline timestamptz;
BEGIN
    IF starts_with(NEW.source_ref,'atf_') THEN
        IF NOT pii.feedback_origin_live(NEW.owner_scope,NEW.source_ref) THEN
            RAISE EXCEPTION 'feedback learning origin unavailable';
        END IF;
        SELECT least(f.expires_at,b.expires_at),o.captured_at
            INTO deadline,NEW.source_occurred_at
            FROM pii.attention_feedback f JOIN pii.final_briefs b
            ON b.owner_scope=f.owner_scope AND b.brief_ref=f.brief_ref
            JOIN pii.feedback_learning_origins o ON o.owner_scope=f.owner_scope
                AND o.feedback_ref=f.feedback_ref
            WHERE f.owner_scope=NEW.owner_scope AND f.feedback_ref=NEW.source_ref;
        NEW.expires_at=least(NEW.expires_at,deadline);
        INSERT INTO pii.feedback_learning_evidence VALUES
            (NEW.owner_scope,NEW.evidence_ref,NEW.source_ref) ON CONFLICT DO NOTHING;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER feedback_evidence_guard BEFORE INSERT ON pii.learning_evidence
    FOR EACH ROW EXECUTE FUNCTION pii.guard_feedback_evidence();

CREATE FUNCTION pii.learning_origin_live(p_owner text,p_evidence text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT NOT EXISTS(SELECT 1 FROM pii.feedback_learning_evidence f
        WHERE f.owner_scope=p_owner AND f.evidence_ref=p_evidence
        AND NOT pii.feedback_origin_live(f.owner_scope,f.feedback_ref))
$$;

-- Reference-only reservations and outcomes, not another memory store or queue engine.
CREATE TABLE pii.feedback_effect_dispatches (
    owner_scope text NOT NULL,feedback_ref text NOT NULL,position integer NOT NULL CHECK(position>=0),
    request jsonb NOT NULL,PRIMARY KEY(owner_scope,feedback_ref,position),
    FOREIGN KEY(owner_scope,feedback_ref) REFERENCES pii.feedback_learning_origins
);
CREATE TRIGGER feedback_dispatch_immutable BEFORE UPDATE OR DELETE
    ON pii.feedback_effect_dispatches FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();

CREATE TABLE pii.feedback_dispatches (
    owner_scope text NOT NULL,feedback_ref text NOT NULL,request jsonb NOT NULL,
    PRIMARY KEY(owner_scope,feedback_ref),
    FOREIGN KEY(owner_scope,feedback_ref) REFERENCES pii.feedback_learning_origins
);
CREATE TRIGGER feedback_work_immutable BEFORE UPDATE OR DELETE
    ON pii.feedback_dispatches FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();

CREATE TABLE pii.feedback_effect_plans (
    owner_scope text NOT NULL,feedback_ref text NOT NULL,fingerprint text NOT NULL,
    plan jsonb NOT NULL,PRIMARY KEY(owner_scope,feedback_ref)
);
CREATE TABLE pii.feedback_effect_outcomes (
    owner_scope text NOT NULL,feedback_ref text NOT NULL,position integer NOT NULL,
    version integer NOT NULL,status text NOT NULL,operation_ref text,
    PRIMARY KEY(owner_scope,feedback_ref,position,version)
);
CREATE TRIGGER feedback_plan_immutable BEFORE UPDATE OR DELETE ON pii.feedback_effect_plans
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER feedback_outcome_immutable BEFORE UPDATE OR DELETE ON pii.feedback_effect_outcomes
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();

DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.feedback_learning_origins,pii.feedback_learning_evidence,
            pii.feedback_dispatches,pii.feedback_effect_dispatches,pii.feedback_effect_plans,
            pii.feedback_effect_outcomes TO pii_app;
    END IF;
END $$;

INSERT INTO pii.schema_migrations(version) VALUES (32);
