-- Preserve migration 0018. Expiry must revoke research before composition purge.
-- The original purge retains financial barriers and defers active-worker copies.
CREATE OR REPLACE FUNCTION pii.purge_research_artifacts(p_owner text,p_operation text)
RETURNS TABLE(purged_count integer,pending_count integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pii AS $$
DECLARE base_count integer; pending integer; extra integer:=0; c integer;
BEGIN
    IF p_operation IS NULL OR btrim(p_operation)='' OR length(p_operation)>256 THEN
        RAISE EXCEPTION 'bounded operation required';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtextextended(p_owner||':retention',0));
    RETURN QUERY SELECT a.purged_count,a.pending_count FROM pii.final_brief_retention_audit a
        WHERE a.owner_scope=p_owner AND a.operation_ref=p_operation;
    IF FOUND THEN RETURN; END IF;
    PERFORM 1 FROM pii.tracking WHERE owner_scope=p_owner ORDER BY id FOR UPDATE;
    DELETE FROM pii.final_briefs b USING pii.tracking t
        WHERE b.owner_scope=p_owner AND t.owner_scope=b.owner_scope AND t.id=b.tracking_ref
        AND (t.removed_at IS NOT NULL OR b.expires_at<=clock_timestamp()
             OR EXISTS(SELECT 1 FROM pii.final_brief_revocations v
                 WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref));
    GET DIAGNOSTICS c=ROW_COUNT; extra:=extra+c;
    -- v17 marks expired run/programme/source permits revoked before deleting them.
    -- No new lifecycle authority or retention extension is introduced here.
    SELECT v.purged_count,v.pending_count INTO base_count,pending
        FROM pii.purge_research_artifacts_v17(p_owner,p_operation) v;
    DELETE FROM pii.brief_compositions b USING pii.research_runs r
        WHERE b.owner_scope=p_owner AND r.owner_scope=b.owner_scope AND r.run_ref=b.run_ref
        AND (r.revoked_at IS NOT NULL OR r.expires_at<=clock_timestamp())
        AND NOT EXISTS(SELECT 1 FROM pii.runs x WHERE x.run_id=r.runtime_run_ref
            AND x.status IN ('CREATED','RUNNING','WAITING_FOR_USER'));
    GET DIAGNOSTICS c=ROW_COUNT; extra:=extra+c;
    INSERT INTO pii.final_brief_retention_audit VALUES
        (p_owner,p_operation,base_count+extra,pending,now());
    RETURN QUERY SELECT base_count+extra,pending;
END $$;
-- CREATE OR REPLACE preserves the controlled lifecycle owner and execute grants.
REVOKE ALL ON FUNCTION pii.purge_research_artifacts(text,text) FROM PUBLIC;
INSERT INTO pii.schema_migrations(version) VALUES (19);
