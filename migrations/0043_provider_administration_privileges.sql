-- Append-only correction: obsolete prototype financial records remain read-only.
-- Bootstrap also reapplies this self-contained policy after its broad DML grant.
DO $$
DECLARE
    relation_name text;
    column_names text;
BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        FOREACH relation_name IN ARRAY ARRAY[
            'provider_administration', 'operator_provider_controls',
            'operator_provider_usage', 'operator_provider_control_audit'
        ] LOOP
            EXECUTE format(
                'REVOKE ALL PRIVILEGES ON TABLE pii.%I FROM pii_app, PUBLIC', relation_name
            );
            -- Table revocation alone does not remove independent column grants.
            SELECT string_agg(format('%I', attname), ', ' ORDER BY attnum)
              INTO column_names FROM pg_attribute
             WHERE attrelid=format('pii.%I', relation_name)::regclass
               AND attnum>0 AND NOT attisdropped;
            EXECUTE format(
                'REVOKE ALL PRIVILEGES (%s) ON TABLE pii.%I FROM pii_app, PUBLIC',
                column_names, relation_name
            );
            EXECUTE format('GRANT SELECT ON TABLE pii.%I TO pii_app', relation_name);
        END LOOP;
        GRANT UPDATE(enabled, budget_usd, model_id, version, updated_by, updated_at)
            ON pii.provider_administration TO pii_app;
        GRANT INSERT ON pii.operator_provider_control_audit TO pii_app;
        REVOKE ALL PRIVILEGES ON SEQUENCE pii.operator_provider_control_audit_audit_id_seq
            FROM pii_app, PUBLIC;
        GRANT USAGE ON SEQUENCE pii.operator_provider_control_audit_audit_id_seq TO pii_app;
    END IF;
END $$;
-- Idempotent because bootstrap enforces this policy even at the current schema.
INSERT INTO pii.schema_migrations(version) VALUES(43) ON CONFLICT DO NOTHING;
