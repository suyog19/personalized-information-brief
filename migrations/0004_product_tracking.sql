-- Product linkage and immutable dispatch commands; canonical meaning stays in
-- the existing domain tables. No bearer credentials enter these records.
CREATE TABLE pii.tracking (
    id text PRIMARY KEY,
    owner_scope text NOT NULL,
    record jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE pii.tracking_responses (
    tracking_id text NOT NULL REFERENCES pii.tracking(id),
    question_id text NOT NULL,
    owner_scope text NOT NULL,
    command jsonb NOT NULL,
    PRIMARY KEY (tracking_id, question_id)
);
INSERT INTO pii.schema_migrations(version) VALUES (4);
