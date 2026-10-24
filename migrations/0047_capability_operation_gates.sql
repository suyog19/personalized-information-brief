-- Preserve accepted authority and historical fingerprints. Availability is current Admin state.
CREATE OR REPLACE FUNCTION pii.fulfilment_plan_valid(p_owner text,s jsonb) RETURNS boolean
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
    )
$$;

CREATE FUNCTION pii.require_recurring_capability() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE enabled boolean;
BEGIN
    -- Owner stop/history updates do not depend on installation availability.
    IF TG_TABLE_NAME='fulfilment_schedules' THEN
        IF NEW.body->>'status' NOT IN ('ASSESSING','ACTIVE') THEN RETURN NEW; END IF;
        IF TG_OP='UPDATE' AND NEW.body->>'status' IS NOT DISTINCT FROM OLD.body->>'status'
            THEN RETURN NEW; END IF;
    ELSIF NEW.status<>'DISPATCHING' THEN
        RETURN NEW;
    END IF;
    -- Only actual admission takes the short fence against Admin updates.
    SELECT enable_recurring_monitoring INTO enabled FROM pii.admin_capabilities FOR SHARE;
    IF enabled IS DISTINCT FROM true THEN
        RAISE EXCEPTION 'recurring monitoring disabled';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER recurring_capability_activation BEFORE INSERT OR UPDATE ON pii.fulfilment_schedules
FOR EACH ROW EXECUTE FUNCTION pii.require_recurring_capability();
CREATE TRIGGER recurring_capability_dispatch BEFORE INSERT OR UPDATE ON pii.fulfilment_occurrences
FOR EACH ROW EXECUTE FUNCTION pii.require_recurring_capability();
INSERT INTO pii.schema_migrations(version) VALUES (47);
