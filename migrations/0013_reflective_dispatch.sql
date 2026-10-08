-- Admission order is allocated under the existing owner generation lock.
-- Unlike a transaction-start timestamp, it cannot skip a late-committing append.
ALTER TABLE pii.learning_evidence ADD COLUMN admission_order bigint GENERATED ALWAYS AS IDENTITY;
ALTER TABLE pii.learning_evidence ADD COLUMN source_occurred_at timestamptz;
CREATE UNIQUE INDEX learning_evidence_order ON pii.learning_evidence(owner_scope,admission_order);
-- Reference-only dispatch reservation bridges a crash before Runtime admission.
-- Existing Runtime/outbox remains execution and recovery authority.
CREATE TABLE pii.reflection_dispatches (
    owner_scope text PRIMARY KEY,
    request jsonb NOT NULL,
    generation bigint NOT NULL,
    reserved_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO pii.schema_migrations(version) VALUES (13);
