-- Row locking needs UPDATE privilege, but the app must not certify a restore.
-- The existing non-login lifecycle owner may lock only the checked singleton
-- column; it cannot change the externally managed epoch. No role membership or
-- restore-gate DML is granted to the application login.
GRANT UPDATE(singleton) ON pii.knowledge_restore_gate TO pii_evidence_lifecycle;
CREATE FUNCTION pii.lock_llm_trace_restore() RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
BEGIN
    PERFORM 1 FROM pii.knowledge_restore_gate FOR SHARE;
END $$;
ALTER FUNCTION pii.lock_llm_trace_restore() OWNER TO pii_evidence_lifecycle;
REVOKE ALL ON FUNCTION pii.lock_llm_trace_restore() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION pii.lock_llm_trace_restore() TO pii_app;
INSERT INTO pii.schema_migrations(version) VALUES(59);
