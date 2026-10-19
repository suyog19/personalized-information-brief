-- Content-free link to the existing Cluster 5 origin, captured atomically at explicit submission.
CREATE TABLE pii.conversation_feedback_bindings (
    owner_scope text NOT NULL,turn_ref text NOT NULL,feedback_ref text NOT NULL,
    PRIMARY KEY(owner_scope,turn_ref),UNIQUE(owner_scope,feedback_ref),
    FOREIGN KEY(owner_scope,turn_ref) REFERENCES pii.conversation_executions,
    FOREIGN KEY(owner_scope,feedback_ref) REFERENCES pii.feedback_learning_origins
);
CREATE TRIGGER conversation_feedback_binding_immutable BEFORE UPDATE OR DELETE
    ON pii.conversation_feedback_bindings FOR EACH ROW EXECUTE FUNCTION pii.reject_immutable_change();
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT,INSERT ON pii.conversation_feedback_bindings TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES(39);
