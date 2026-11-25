-- Reapply after DEV bootstrap's broad grants; serving keeps the limit history
-- append-only and can never delete admissions to make usage shrink.
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE ALL ON pii.library_answer_limit, pii.library_answer_limit_changes,
            pii.library_answer_admissions FROM pii_app, PUBLIC;
        GRANT SELECT, UPDATE ON pii.library_answer_limit TO pii_app;
        GRANT SELECT, INSERT ON pii.library_answer_limit_changes TO pii_app;
        GRANT SELECT, INSERT, UPDATE ON pii.library_answer_admissions TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(71) ON CONFLICT DO NOTHING;
