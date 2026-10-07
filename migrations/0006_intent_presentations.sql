-- Independently disposable derived state. No FK/cascade into canonical truth.
CREATE TABLE pii.intent_presentations (
    owner_scope text NOT NULL,
    presentation_key text NOT NULL,
    key_metadata jsonb NOT NULL,
    body jsonb,
    lease_token text NOT NULL,
    lease_until timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (owner_scope, presentation_key)
);
CREATE INDEX intent_presentations_pending_canonical ON pii.intent_presentations
    (owner_scope, (key_metadata->>'canonical_ref'), (key_metadata->>'canonical_version'))
    WHERE body IS NULL;
INSERT INTO pii.schema_migrations(version) VALUES (6);
