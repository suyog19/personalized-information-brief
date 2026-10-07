ALTER TABLE pii.tracking ADD COLUMN removed_at timestamptz;
-- Give existing product resources stable opaque HTTP preconditions.
UPDATE pii.tracking SET record=record || jsonb_build_object('edit_token',md5(id || random()::text));
CREATE INDEX tracking_owner_current_order ON pii.tracking(owner_scope,updated_at DESC,id DESC)
    WHERE removed_at IS NULL;
CREATE TABLE pii.tracking_changes (
    tracking_id text NOT NULL REFERENCES pii.tracking(id),
    expected_token text NOT NULL,
    command jsonb NOT NULL,
    PRIMARY KEY(tracking_id,expected_token)
);
INSERT INTO pii.schema_migrations(version) VALUES (5);
