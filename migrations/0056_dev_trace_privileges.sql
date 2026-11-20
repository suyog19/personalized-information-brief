-- Reapply after local bootstrap's broad grants; erasure barriers cannot be reset by app SQL.
REVOKE ALL ON pii.llm_trace_erasure FROM pii_app,PUBLIC;
GRANT SELECT ON pii.llm_trace_erasure TO pii_app;
REVOKE ALL ON FUNCTION pii.erase_llm_trace_owner(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION pii.erase_llm_trace_owner(text) TO pii_app;
INSERT INTO pii.schema_migrations(version) VALUES(56) ON CONFLICT DO NOTHING;
