-- Control metadata only. Semantic plans remain in retention-governed research events.
CREATE TABLE pii.fulfilment_schedules (
    owner_scope text NOT NULL, tracking_ref text NOT NULL, schedule_ref text NOT NULL,
    body jsonb NOT NULL, updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,schedule_ref),
    FOREIGN KEY(owner_scope,tracking_ref) REFERENCES pii.tracking(owner_scope,id)
);
CREATE INDEX fulfilment_schedule_tracking ON pii.fulfilment_schedules(owner_scope,tracking_ref);
CREATE TABLE pii.fulfilment_occurrences (
    owner_scope text NOT NULL,schedule_ref text NOT NULL,occurrence_ref text NOT NULL,
    due_at timestamptz NOT NULL,status text NOT NULL,
    run_ref text,expected_run_ref text,expected_runtime_ref text,
    attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
    decision text NOT NULL,updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(owner_scope,occurrence_ref),
    UNIQUE(owner_scope,schedule_ref,due_at),
    FOREIGN KEY(owner_scope,schedule_ref) REFERENCES pii.fulfilment_schedules,
    FOREIGN KEY(owner_scope,run_ref) REFERENCES pii.research_runs
);
CREATE TABLE pii.fulfilment_transitions (
    sequence bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_scope text NOT NULL,schedule_ref text NOT NULL,status text NOT NULL,
    reason text NOT NULL,occurred_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY(owner_scope,schedule_ref) REFERENCES pii.fulfilment_schedules
);
CREATE TRIGGER fulfilment_transition_immutable BEFORE UPDATE OR DELETE ON pii.fulfilment_transitions
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();

CREATE FUNCTION pii.guard_fulfilment_schedule_identity() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='DELETE' THEN RAISE EXCEPTION 'schedule version identity is retained'; END IF;
    IF (NEW.owner_scope,NEW.tracking_ref,NEW.schedule_ref)
        IS DISTINCT FROM (OLD.owner_scope,OLD.tracking_ref,OLD.schedule_ref)
        OR NEW.body->'configuration_ref' IS DISTINCT FROM OLD.body->'configuration_ref'
        OR NEW.body->'canonical_ref' IS DISTINCT FROM OLD.body->'canonical_ref'
        OR NEW.body->'canonical_version' IS DISTINCT FROM OLD.body->'canonical_version'
        OR NEW.body->'edit_token' IS DISTINCT FROM OLD.body->'edit_token'
        OR NEW.body->'created_at' IS DISTINCT FROM OLD.body->'created_at'
        OR NEW.body->'version' IS DISTINCT FROM OLD.body->'version'
        OR (OLD.body->'recurrence'<>'null'::jsonb
            AND NEW.body->'recurrence' IS DISTINCT FROM OLD.body->'recurrence') THEN
        RAISE EXCEPTION 'schedule version cannot rewrite accepted execution meaning';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER fulfilment_schedule_identity BEFORE UPDATE OR DELETE ON pii.fulfilment_schedules
    FOR EACH ROW EXECUTE FUNCTION pii.guard_fulfilment_schedule_identity();

-- Trigger-only authority: the existing lifecycle role can tombstone tracking,
-- and this fixed-row trigger fences dependent schedules without new IAM grants.
CREATE FUNCTION pii.fence_fulfilment_tracking() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
BEGIN
    IF TG_TABLE_SCHEMA<>'pii' OR TG_TABLE_NAME<>'tracking' THEN
        RAISE EXCEPTION 'invalid fulfilment tracking trigger target';
    END IF;
    IF NEW.removed_at IS NOT NULL OR NEW.record->>'edit_token' IS DISTINCT FROM OLD.record->>'edit_token' THEN
        UPDATE pii.fulfilment_schedules SET body=jsonb_set(body,'{status}','"SUPERSEDED"'),
            updated_at=clock_timestamp() WHERE owner_scope=NEW.owner_scope AND tracking_ref=NEW.id
            AND body->>'status' NOT IN ('SUPERSEDED','COMPLETED');
        UPDATE pii.fulfilment_occurrences o SET status='CANCELLED',decision='Intent changed or removed',
            updated_at=clock_timestamp() FROM pii.fulfilment_schedules s
            WHERE s.owner_scope=NEW.owner_scope AND s.tracking_ref=NEW.id
            AND o.owner_scope=s.owner_scope AND o.schedule_ref=s.schedule_ref
            AND o.status IN ('QUEUED','DISPATCHING','RUNNING');
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER fulfilment_tracking_fence AFTER UPDATE ON pii.tracking
    FOR EACH ROW EXECUTE FUNCTION pii.fence_fulfilment_tracking();

CREATE FUNCTION pii.guard_fulfilment_occurrence() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='DELETE' THEN RAISE EXCEPTION 'occurrence identity is retained'; END IF;
    IF (NEW.owner_scope,NEW.schedule_ref,NEW.occurrence_ref,NEW.due_at)
        IS DISTINCT FROM (OLD.owner_scope,OLD.schedule_ref,OLD.occurrence_ref,OLD.due_at)
        OR NEW.attempts<OLD.attempts
        OR (OLD.run_ref IS NOT NULL AND NEW.run_ref IS DISTINCT FROM OLD.run_ref)
        OR (OLD.expected_run_ref IS NOT NULL AND NEW.expected_run_ref IS DISTINCT FROM OLD.expected_run_ref)
        OR (OLD.expected_runtime_ref IS NOT NULL AND NEW.expected_runtime_ref IS DISTINCT FROM OLD.expected_runtime_ref)
        OR (OLD.status IN ('MISSED','COMPLETED','FAILED','CANCELLED','BLOCKED')
            AND NEW IS DISTINCT FROM OLD) THEN
        RAISE EXCEPTION 'occurrence identity and terminal outcome are immutable';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER fulfilment_occurrence_identity BEFORE UPDATE OR DELETE ON pii.fulfilment_occurrences
    FOR EACH ROW EXECUTE FUNCTION pii.guard_fulfilment_occurrence();

-- Supersession from a new plan/programme also fences old work even when the
-- CanonicalIntent did not change. This is a trigger, not a callable authorization API.
CREATE FUNCTION pii.fence_fulfilment_schedule() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
BEGIN
    IF TG_TABLE_SCHEMA<>'pii' OR TG_TABLE_NAME<>'fulfilment_schedules' THEN
        RAISE EXCEPTION 'invalid fulfilment schedule trigger target';
    END IF;
    IF NEW.body->>'status' IS DISTINCT FROM OLD.body->>'status'
        AND NEW.body->>'status' IN ('PAUSED','COMPLETED','EXPIRED','SUPERSEDED') THEN
        UPDATE pii.fulfilment_occurrences SET status='CANCELLED',
            decision='Monitoring lifecycle stopped this occurrence',updated_at=clock_timestamp()
            WHERE owner_scope=NEW.owner_scope AND schedule_ref=NEW.schedule_ref
            AND status IN ('QUEUED','DISPATCHING','RUNNING');
        UPDATE pii.research_runs r SET revoked_at=COALESCE(revoked_at,clock_timestamp())
            FROM pii.research_launches l WHERE r.owner_scope=NEW.owner_scope
            AND l.owner_scope=r.owner_scope AND l.run_ref=r.run_ref AND r.published_at IS NULL
            AND (split_part(l.body->'start'->'input'->>'execution_key',':',1)=NEW.schedule_ref
                OR l.body->'start'->'input'->>'execution_key' IN (
                    SELECT occurrence_ref FROM pii.fulfilment_occurrences
                    WHERE owner_scope=NEW.owner_scope AND schedule_ref=NEW.schedule_ref));
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER fulfilment_schedule_fence AFTER UPDATE ON pii.fulfilment_schedules
    FOR EACH ROW EXECUTE FUNCTION pii.fence_fulfilment_schedule();

CREATE FUNCTION pii.record_fulfilment_transition() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
BEGIN
    IF TG_TABLE_SCHEMA<>'pii' OR TG_TABLE_NAME<>'fulfilment_schedules' THEN
        RAISE EXCEPTION 'invalid fulfilment history trigger target';
    END IF;
    IF TG_OP='INSERT' OR NEW.body->>'status' IS DISTINCT FROM OLD.body->>'status'
        OR NEW.body->>'plan_run_ref' IS DISTINCT FROM OLD.body->>'plan_run_ref'
        OR NEW.body->>'assessment_generation' IS DISTINCT FROM OLD.body->>'assessment_generation' THEN
        INSERT INTO pii.fulfilment_transitions(owner_scope,schedule_ref,status,reason)
            VALUES(NEW.owner_scope,NEW.schedule_ref,NEW.body->>'status',NEW.body->>'reason');
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER fulfilment_transition_history AFTER INSERT OR UPDATE ON pii.fulfilment_schedules
    FOR EACH ROW EXECUTE FUNCTION pii.record_fulfilment_transition();

CREATE FUNCTION pii.guard_scheduled_publication() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE occurrence_key text;
BEGIN
    SELECT body->'start'->'input'->>'execution_key' INTO occurrence_key
        FROM pii.research_launches WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref;
    IF occurrence_key IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM pii.fulfilment_occurrences o JOIN pii.fulfilment_schedules s
            USING(owner_scope,schedule_ref)
        WHERE o.owner_scope=NEW.owner_scope AND o.occurrence_ref=occurrence_key
        AND o.status IN ('DISPATCHING','RUNNING','COMPLETED') AND s.body->>'status'='ACTIVE'
        AND (s.body->'recurrence'->>'expires_at' IS NULL
            OR (s.body->'recurrence'->>'expires_at')::timestamptz>clock_timestamp())
    ) THEN RAISE EXCEPTION 'scheduled publication is no longer authorized'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER scheduled_completion_fence BEFORE INSERT ON pii.research_completions
    FOR EACH ROW EXECUTE FUNCTION pii.guard_scheduled_publication();
CREATE TRIGGER scheduled_final_brief_fence BEFORE INSERT ON pii.final_briefs
    FOR EACH ROW EXECUTE FUNCTION pii.guard_scheduled_publication();
INSERT INTO pii.schema_migrations(version) VALUES(20);
