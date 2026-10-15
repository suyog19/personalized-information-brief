-- Accepted execution authority is control metadata, not retained model/source prose.
CREATE TABLE pii.fulfilment_plans (
    owner_scope text NOT NULL, schedule_ref text NOT NULL, plan_ref text NOT NULL,
    body jsonb NOT NULL, fingerprint text NOT NULL, revoked_at timestamptz,
    PRIMARY KEY(owner_scope,plan_ref), UNIQUE(owner_scope,schedule_ref),
    FOREIGN KEY(owner_scope,schedule_ref) REFERENCES pii.fulfilment_schedules,
    CHECK(body->>'plan_ref'=plan_ref AND body->>'schedule_ref'=schedule_ref),
    CHECK(body - ARRAY['version','plan_ref','schedule_ref','configuration_ref','tracking_ref',
        'canonical_ref','canonical_version','edit_token','planning_run_ref','proposal_fingerprint',
        'program_ref','program_fingerprint','research_versions_fingerprint','recurrence',
        'required_capabilities','basis_refs','accepted_at','valid_until']::text[] = '{}'::jsonb)
);
CREATE FUNCTION pii.guard_accepted_fulfilment_plan() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='DELETE' THEN RAISE EXCEPTION 'accepted plan identity is retained'; END IF;
    IF (to_jsonb(NEW)-'revoked_at') IS DISTINCT FROM (to_jsonb(OLD)-'revoked_at')
        OR (OLD.revoked_at IS NOT NULL AND NEW.revoked_at IS DISTINCT FROM OLD.revoked_at) THEN
        RAISE EXCEPTION 'accepted plan is immutable and revocation cannot be undone';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER accepted_fulfilment_plan_immutable BEFORE UPDATE OR DELETE ON pii.fulfilment_plans
    FOR EACH ROW EXECUTE FUNCTION pii.guard_accepted_fulfilment_plan();

CREATE FUNCTION pii.fulfilment_plan_valid(p_owner text,s jsonb) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT EXISTS (
        SELECT 1 FROM pii.fulfilment_plans p JOIN pii.research_programs g
            ON g.program_ref=p.body->>'program_ref'
        WHERE p.owner_scope=p_owner AND p.plan_ref=s->>'plan_ref'
        AND p.schedule_ref=s->>'schedule_ref' AND p.revoked_at IS NULL
        AND s->>'status' NOT IN ('SUPERSEDED','EXPIRED')
        AND p.body->>'version'='accepted-fulfilment-plan-v0.1'
        AND p.body->>'configuration_ref'=COALESCE(s->>'configuration_ref',s->>'schedule_ref')
        AND p.body->>'tracking_ref'=s->>'tracking_ref'
        AND p.body->>'canonical_ref'=s->>'canonical_ref'
        AND p.body->'canonical_version'=s->'canonical_version'
        AND p.body->>'edit_token'=s->>'edit_token'
        AND p.body->>'planning_run_ref'=s->>'plan_run_ref'
        AND p.body->>'proposal_fingerprint'=s->>'plan_fingerprint'
        AND p.body->'recurrence'=s->'recurrence'
        AND (p.body->>'valid_until')::timestamptz>clock_timestamp()
        AND (p.body->>'valid_until')::timestamptz<=(g.body->>'expires_at')::timestamptz
        AND (s->'recurrence'->>'expires_at' IS NULL
            OR (p.body->>'valid_until')::timestamptz<=(s->'recurrence'->>'expires_at')::timestamptz)
        AND g.fingerprint=p.body->>'program_fingerprint'
        AND g.body->>'recurring_approval_ref' IS NOT NULL
        AND g.body->>'brief_composition_approval_ref' IS NOT NULL
    )
$$;

-- Legacy rows are not automatically blessed or reconstructed from purged evidence.
-- Pause uses the existing cancellation/retention fence before marking them blocked.
DO $$ DECLARE s record; BEGIN
    FOR s IN SELECT owner_scope,schedule_ref FROM pii.fulfilment_schedules
        WHERE body->>'status'='ACTIVE' FOR UPDATE LOOP
        UPDATE pii.fulfilment_schedules SET body=jsonb_set(body,'{status}','"PAUSED"')
            WHERE owner_scope=s.owner_scope AND schedule_ref=s.schedule_ref;
        UPDATE pii.fulfilment_schedules SET body=jsonb_set(jsonb_set(body,'{status}','"BLOCKED"'),
            '{reason}','"An accepted execution plan is required; explicit reassessment is needed."')
            WHERE owner_scope=s.owner_scope AND schedule_ref=s.schedule_ref;
    END LOOP;
END $$;

CREATE FUNCTION pii.guard_fulfilment_activation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='UPDATE' AND OLD.body->>'plan_ref' IS NOT NULL AND (
        NEW.body->'plan_ref' IS DISTINCT FROM OLD.body->'plan_ref'
        OR NEW.body->'plan_run_ref' IS DISTINCT FROM OLD.body->'plan_run_ref'
        OR NEW.body->'plan_fingerprint' IS DISTINCT FROM OLD.body->'plan_fingerprint'
    ) THEN RAISE EXCEPTION 'accepted plan association is immutable'; END IF;
    IF NEW.body->>'status'='ACTIVE' AND NOT pii.fulfilment_plan_valid(NEW.owner_scope,NEW.body) THEN
        RAISE EXCEPTION 'a valid accepted fulfilment plan is required';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER accepted_fulfilment_activation BEFORE INSERT OR UPDATE ON pii.fulfilment_schedules
    FOR EACH ROW EXECUTE FUNCTION pii.guard_fulfilment_activation();

CREATE FUNCTION pii.revoke_accepted_fulfilment_plan() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
BEGIN
    IF TG_TABLE_SCHEMA<>'pii' OR TG_TABLE_NAME NOT IN ('tracking','fulfilment_schedules') THEN
        RAISE EXCEPTION 'invalid accepted-plan lifecycle trigger target';
    END IF;
    IF TG_TABLE_NAME='fulfilment_schedules' THEN
        IF NEW.body->>'status' IN ('SUPERSEDED','EXPIRED') THEN
            UPDATE pii.fulfilment_plans SET revoked_at=clock_timestamp()
                WHERE owner_scope=NEW.owner_scope AND schedule_ref=NEW.schedule_ref AND revoked_at IS NULL;
        END IF;
    ELSIF NEW.removed_at IS NOT NULL OR NEW.record->>'edit_token' IS DISTINCT FROM OLD.record->>'edit_token' THEN
        UPDATE pii.fulfilment_plans p SET revoked_at=clock_timestamp()
            FROM pii.fulfilment_schedules s WHERE s.owner_scope=NEW.owner_scope AND s.tracking_ref=NEW.id
            AND p.owner_scope=s.owner_scope AND p.schedule_ref=s.schedule_ref AND p.revoked_at IS NULL;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER accepted_plan_schedule_lifecycle AFTER UPDATE ON pii.fulfilment_schedules
    FOR EACH ROW EXECUTE FUNCTION pii.revoke_accepted_fulfilment_plan();
CREATE TRIGGER accepted_plan_tracking_lifecycle AFTER UPDATE ON pii.tracking
    FOR EACH ROW EXECUTE FUNCTION pii.revoke_accepted_fulfilment_plan();

CREATE FUNCTION pii.guard_accepted_plan_occurrence() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.status='DISPATCHING' AND NOT EXISTS (
        SELECT 1 FROM pii.fulfilment_schedules s WHERE s.owner_scope=NEW.owner_scope
        AND s.schedule_ref=NEW.schedule_ref AND s.body->>'status'='ACTIVE'
        AND pii.fulfilment_plan_valid(s.owner_scope,s.body)
    ) THEN RAISE EXCEPTION 'occurrence requires an active accepted plan'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER accepted_plan_occurrence BEFORE INSERT OR UPDATE ON pii.fulfilment_occurrences
    FOR EACH ROW EXECUTE FUNCTION pii.guard_accepted_plan_occurrence();

CREATE FUNCTION pii.guard_accepted_plan_publication() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE execution_key text;
BEGIN
    SELECT body->'start'->'input'->>'execution_key' INTO execution_key FROM pii.research_launches
        WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref;
    IF execution_key IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM pii.fulfilment_occurrences o JOIN pii.fulfilment_schedules s USING(owner_scope,schedule_ref)
        WHERE o.owner_scope=NEW.owner_scope AND o.occurrence_ref=execution_key
        AND pii.fulfilment_plan_valid(s.owner_scope,s.body)
    ) THEN RAISE EXCEPTION 'publication requires a valid accepted plan'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER accepted_plan_completion BEFORE INSERT ON pii.research_completions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_accepted_plan_publication();
CREATE TRIGGER accepted_plan_final_brief BEFORE INSERT ON pii.final_briefs
    FOR EACH ROW EXECUTE FUNCTION pii.guard_accepted_plan_publication();

DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.fulfilment_plans TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(21);
