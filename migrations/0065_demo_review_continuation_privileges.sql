DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT UPDATE(continue_after_review_rejection) ON pii.admin_capabilities TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (65) ON CONFLICT DO NOTHING;
