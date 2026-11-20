-- Reapply after DEV bootstrap's broad grants; serving cannot advance source authority.
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE ALL ON pii.source_grant_versions, pii.source_policy_revisions,
            pii.source_policy_bindings, pii.source_policy_transitions,
            pii.source_policy_revocations FROM pii_app, PUBLIC;
        GRANT SELECT ON pii.source_grant_versions, pii.source_policy_revisions,
            pii.source_policy_bindings, pii.source_policy_transitions,
            pii.source_policy_revocations TO pii_app;
        GRANT INSERT ON pii.source_grant_versions, pii.source_policy_revisions TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(61) ON CONFLICT DO NOTHING;
