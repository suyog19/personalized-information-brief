ALTER TABLE pii.runs ADD CONSTRAINT run_record_projection CHECK (
    record->'snapshot'->>'agent_run_id' = run_id AND
    (record->'snapshot'->>'revision')::bigint = revision AND
    record->'snapshot'->>'status' = status
);
ALTER TABLE pii.operations ADD CONSTRAINT operation_record_projection CHECK (
    record->>'agent_run_id' = run_id AND
    record->>'operation_ref' = operation_ref AND
    record->>'request_fingerprint' = fingerprint
);
ALTER TABLE pii.canonical_heads ADD CONSTRAINT canonical_head_nonnegative CHECK (version >= 0);
ALTER TABLE pii.canonical_versions ADD CONSTRAINT canonical_version_positive CHECK (version > 0);
CREATE TRIGGER immutable_command BEFORE UPDATE OR DELETE ON pii.commands
    FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
INSERT INTO pii.schema_migrations(version) VALUES (3);
