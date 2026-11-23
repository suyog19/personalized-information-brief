ALTER TABLE pii.admin_capabilities
    ADD COLUMN continue_after_review_rejection boolean NOT NULL DEFAULT false;

INSERT INTO pii.schema_migrations(version) VALUES (64);
