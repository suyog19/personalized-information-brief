-- Preserve the established lifecycle SECURITY DEFINER namespace contract.
-- No privileges, owners, receipts or payloads change.
ALTER FUNCTION pii.purge_expired_evidence(text,text) SET search_path=pg_catalog,pii;
ALTER FUNCTION pii.purge_llm_trace_payloads(text) SET search_path=pg_catalog,pii;
ALTER FUNCTION pii.invalidate_llm_trace_private_copies() SET search_path=pg_catalog,pii;
ALTER FUNCTION pii.invalidate_llm_trace_restore() SET search_path=pg_catalog,pii;
ALTER FUNCTION pii.erase_llm_trace_owner(text) SET search_path=pg_catalog,pii;
INSERT INTO pii.schema_migrations(version) VALUES(58);
