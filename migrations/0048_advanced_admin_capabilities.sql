-- Extend the existing installation controls; no historical body or audit rewrite.
ALTER TABLE pii.admin_capabilities
    ADD COLUMN enable_world_knowledge boolean NOT NULL DEFAULT false,
    ADD COLUMN enable_attention_intelligence boolean NOT NULL DEFAULT false,
    ADD COLUMN enable_personalized_research boolean NOT NULL DEFAULT false,
    ADD COLUMN enable_feedback_adaptation boolean NOT NULL DEFAULT false;

-- Capture is always allowed. This records eligibility for NEW adaptive work only.
-- Existing origins stay NULL, preventing historical feedback backlog admission.
ALTER TABLE pii.feedback_learning_origins ADD COLUMN adaptation_settings_version bigint
    REFERENCES pii.admin_capability_audit(version);
ALTER TABLE pii.attention_admissions ADD COLUMN capability_dependencies jsonb
    NOT NULL DEFAULT '{}'::jsonb;
CREATE FUNCTION pii.capture_feedback_adaptation_admission() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE settings pii.admin_capabilities;
BEGIN
    SELECT * INTO settings FROM pii.admin_capabilities FOR SHARE;
    NEW.adaptation_settings_version := CASE WHEN settings.enable_feedback_adaptation
        THEN settings.version ELSE NULL END;
    RETURN NEW;
END $$;
CREATE TRIGGER capture_feedback_adaptation BEFORE INSERT ON pii.feedback_learning_origins
FOR EACH ROW EXECUTE FUNCTION pii.capture_feedback_adaptation_admission();

-- No new adaptive operation from OFF-era feedback or an earlier disabled epoch.
-- Unrelated setting edits do not invalidate an admitted origin. Historical access
-- and source/provenance checks continue using their existing lifecycle functions.
CREATE FUNCTION pii.feedback_adaptation_admitted(p_owner text,p_feedback text) RETURNS boolean
LANGUAGE sql VOLATILE AS $$
    SELECT EXISTS (
        SELECT 1 FROM pii.feedback_learning_origins o
        JOIN pii.admin_capability_audit a ON a.version=o.adaptation_settings_version
        CROSS JOIN pii.admin_capabilities c
        WHERE o.owner_scope=p_owner AND o.feedback_ref=p_feedback
        AND c.enable_feedback_adaptation
        AND a.next_settings->>'enable_feedback_adaptation'='true'
        AND NOT EXISTS (
            SELECT 1 FROM pii.admin_capability_audit disabled
            WHERE disabled.version>o.adaptation_settings_version
            AND disabled.next_settings->>'enable_feedback_adaptation'='false'
        )
    )
$$;
-- Source eligibility and unfinished-investigation authority stay mandatory.
CREATE OR REPLACE FUNCTION pii.guard_world_dependency() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM pii.admin_capabilities WHERE enable_world_knowledge FOR SHARE;
    IF NOT FOUND THEN RAISE EXCEPTION 'world knowledge disabled'; END IF;
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.consumer_run_ref);
    PERFORM pii.check_research_live(NEW.owner_scope,NEW.source_run_ref);
    IF EXISTS(SELECT 1 FROM pii.research_completions c WHERE c.owner_scope=NEW.owner_scope
        AND c.run_ref=NEW.consumer_run_ref) OR NOT EXISTS(
        SELECT 1 FROM pii.research_launches l WHERE l.owner_scope=NEW.owner_scope
        AND l.run_ref=NEW.consumer_run_ref
    ) THEN RAISE EXCEPTION 'world consumption requires an unfinished investigation'; END IF;
    RETURN NEW;
END $$;
-- Financial approval alone does not assert that new research consumed personal context.
CREATE OR REPLACE FUNCTION pii.guard_personal_research_completion() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE expected text; approval text; configured boolean;
BEGIN
    SELECT l.body->'program'->>'personalization_approval_ref',
        COALESCE(l.body->'start'->'input'->'admin_capabilities' ? 'enable_personalized_research',false)
        INTO approval,configured
        FROM pii.research_launches l WHERE l.owner_scope=NEW.owner_scope AND l.run_ref=NEW.run_ref;
    SELECT context_fingerprint INTO expected FROM pii.personal_research_bindings
        WHERE owner_scope=NEW.owner_scope AND run_ref=NEW.run_ref;
    IF NOT configured AND approval IS NOT NULL AND expected IS NULL THEN
        RAISE EXCEPTION 'personalized research binding required';
    END IF;
    IF expected IS NOT NULL THEN
        PERFORM 1 FROM pii.user_knowledge_generations WHERE owner_scope=NEW.owner_scope FOR UPDATE;
        IF NOT pii.personal_research_live(NEW.owner_scope,NEW.run_ref) OR
            (TG_TABLE_NAME='research_completions' AND
            NEW.body->'review'->>'personalization_context_fingerprint' IS DISTINCT FROM expected)
        THEN RAISE EXCEPTION 'personalized research review stale or mismatched'; END IF;
    ELSIF TG_TABLE_NAME='research_completions' AND
        NEW.body->'review'->>'personalization_context_fingerprint' IS NOT NULL THEN
        RAISE EXCEPTION 'unadmitted research personalization';
    END IF;
    RETURN NEW;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (48);
