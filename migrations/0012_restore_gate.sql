-- Empty by default. Operator must reconcile an independent deletion ledger
-- before enabling a deployment, and rotate the external epoch after restore.
CREATE TABLE pii.knowledge_restore_gate (
    singleton boolean PRIMARY KEY CHECK(singleton), epoch text NOT NULL
);
REVOKE ALL ON pii.knowledge_restore_gate FROM PUBLIC;
INSERT INTO pii.schema_migrations(version) VALUES (12);
