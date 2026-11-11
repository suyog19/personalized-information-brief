-- Reapply after local bootstrap's broad grants. Payload deletion is lifecycle-only.
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
    REVOKE ALL ON pii.llm_trace_invocations,pii.llm_trace_events,pii.llm_trace_payloads,
        pii.llm_trace_settings,pii.llm_trace_setting_audit,pii.llm_trace_dependency_refs,
        pii.llm_trace_evidence_refs FROM pii_app,PUBLIC;
    GRANT SELECT,INSERT ON pii.llm_trace_invocations,pii.llm_trace_events,
        pii.llm_trace_payloads,pii.llm_trace_setting_audit,pii.llm_trace_dependency_refs,
        pii.llm_trace_evidence_refs TO pii_app;
    GRANT SELECT ON pii.llm_trace_settings TO pii_app;
    GRANT UPDATE(enabled,version) ON pii.llm_trace_settings TO pii_app;
END IF; END $$;
INSERT INTO pii.schema_migrations(version) VALUES(53) ON CONFLICT DO NOTHING;
