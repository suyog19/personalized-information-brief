-- Reapply after DEV bootstrap's broad grants: serving may record and complete
-- checks but never delete them, so a charged check cannot disappear from history.
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE ALL ON pii.brief_judgments FROM pii_app, PUBLIC;
        GRANT SELECT, INSERT, UPDATE ON pii.brief_judgments TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(79) ON CONFLICT DO NOTHING;
