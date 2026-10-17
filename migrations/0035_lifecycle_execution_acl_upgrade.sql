-- Restore the established lifecycle-only execution boundary for databases that
-- recorded 0033/0034 before their original pre-freeze ACL correction. Migration
-- admission is version-based; replaying corrected historical SQL is not an upgrade.
-- No owner, search path, role membership, data or legitimate grant changes here.
REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence(text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pii.purge_expired_evidence_v32(text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts_v33(text,text) FROM PUBLIC;
INSERT INTO pii.schema_migrations(version) VALUES (35);
