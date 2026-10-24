-- Also reapplied after bootstrap's broad application grants.
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        REVOKE ALL ON pii.admin_capabilities, pii.admin_capability_audit FROM pii_app, PUBLIC;
        GRANT SELECT ON pii.admin_capabilities, pii.admin_capability_audit TO pii_app;
        GRANT UPDATE(allow_fetch_all_public, allow_inspect_all_public,
            allow_store_all_public, enable_brief_composition, enable_recurring_monitoring,
            version, updated_by, updated_at) ON pii.admin_capabilities TO pii_app;
        GRANT INSERT ON pii.admin_capability_audit TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (46) ON CONFLICT DO NOTHING;
