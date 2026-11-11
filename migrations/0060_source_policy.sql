-- Application source authority; no funding, original evidence or IAM policy mutation.
CREATE TABLE pii.source_grant_versions (
    rights_ref text PRIMARY KEY, grant_id text NOT NULL, revision bigint NOT NULL,
    digest text NOT NULL, body jsonb NOT NULL, UNIQUE(grant_id, revision)
);
CREATE TABLE pii.source_policy_revisions (
    policy_id text NOT NULL, revision bigint NOT NULL, digest text NOT NULL,
    body jsonb NOT NULL, PRIMARY KEY(policy_id, revision)
);
CREATE TABLE pii.source_policy_bindings (
    program_ref text PRIMARY KEY REFERENCES pii.research_programs,
    epoch bigint NOT NULL CHECK(epoch>0), digest text NOT NULL, body jsonb NOT NULL
);
CREATE TABLE pii.source_policy_transitions (
    transition_id text PRIMARY KEY, program_ref text NOT NULL REFERENCES pii.research_programs,
    epoch bigint NOT NULL, digest text NOT NULL, body jsonb NOT NULL,
    command_key text NOT NULL UNIQUE,
    UNIQUE(program_ref, epoch)
);
CREATE TABLE pii.source_policy_revocations (
    program_ref text NOT NULL REFERENCES pii.research_programs,
    rights_ref text NOT NULL REFERENCES pii.source_grant_versions,
    transition_id text NOT NULL REFERENCES pii.source_policy_transitions,
    PRIMARY KEY(program_ref,rights_ref)
);
CREATE TRIGGER source_grant_immutable BEFORE UPDATE OR DELETE OR TRUNCATE
    ON pii.source_grant_versions FOR EACH STATEMENT EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER source_policy_revision_immutable BEFORE UPDATE OR DELETE OR TRUNCATE
    ON pii.source_policy_revisions FOR EACH STATEMENT EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER source_policy_transition_immutable BEFORE UPDATE OR DELETE OR TRUNCATE
    ON pii.source_policy_transitions FOR EACH STATEMENT EXECUTE FUNCTION pii.reject_immutable_change();
CREATE TRIGGER source_policy_revocation_immutable BEFORE UPDATE OR DELETE OR TRUNCATE
    ON pii.source_policy_revocations FOR EACH STATEMENT EXECUTE FUNCTION pii.reject_immutable_change();
-- Serving role cannot enroll, activate, revoke or alter protected operator authority.
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT ON pii.source_grant_versions, pii.source_policy_revisions,
            pii.source_policy_bindings, pii.source_policy_transitions,
            pii.source_policy_revocations TO pii_app;
        GRANT INSERT ON pii.source_grant_versions, pii.source_policy_revisions TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (60);
