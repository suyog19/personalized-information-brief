-- Reapplied after local bootstrap's broad grants. Identity cannot be edited.
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE ALL ON pii.active_llm_configuration FROM pii_app, PUBLIC;
        REVOKE ALL(singleton,provider,version,updated_by,updated_at)
            ON pii.active_llm_configuration FROM pii_app, PUBLIC;
        GRANT SELECT ON pii.active_llm_configuration TO pii_app;
        GRANT UPDATE(provider,version,updated_by,updated_at)
            ON pii.active_llm_configuration TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(51) ON CONFLICT DO NOTHING;
