-- Ask My Knowledge: keep each draft sentence the independent check removed, with its
-- reason, so an answer that leaves something out can be diagnosed. Additive. The
-- text is the owner's own answer material (same privacy as `sentences`) and is
-- deleted with the answer. Earlier answers keep an empty list.
ALTER TABLE pii.library_answers
    ADD COLUMN removed jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(removed) = 'array');

INSERT INTO pii.schema_migrations(version) VALUES (71);
