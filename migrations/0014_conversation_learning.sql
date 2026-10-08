-- One reference-only admission receipt bridges accepted conversations to Runtime.
-- No new queue engine or personal-knowledge schema; no source prose stored here.
CREATE TABLE pii.conversation_learning_dispatches (
    owner_scope text NOT NULL,
    source_run_id text NOT NULL,
    request jsonb,
    outcome text NOT NULL,
    PRIMARY KEY(owner_scope,source_run_id)
);
INSERT INTO pii.schema_migrations(version) VALUES (14);
