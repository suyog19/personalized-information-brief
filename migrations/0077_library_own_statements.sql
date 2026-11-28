-- Ask My Knowledge 2c: statements the owner types themselves (additive).
--
-- Besides statements PIB finds (origin EXTRACTED, always with a verified quote), the
-- owner can add their own (origin OWNER), from a document's Assumption Watch or from a
-- cited answer sentence. No model call is made. An optional quote must occur in the
-- document's current text, which code checks; without one the statement is shown as
-- the owner's own. Watching still needs the owner's approved search words.

ALTER TABLE pii.library_assumptions
    ADD COLUMN origin text NOT NULL DEFAULT 'EXTRACTED'
        CHECK (origin IN ('EXTRACTED', 'OWNER')),
    ALTER COLUMN chunk_no DROP NOT NULL,
    ALTER COLUMN extraction_id DROP NOT NULL,
    ALTER COLUMN quote DROP NOT NULL,
    ALTER COLUMN locator DROP NOT NULL,
    ADD CONSTRAINT library_assumptions_origin_fields CHECK (
        (origin = 'EXTRACTED' AND extraction_id IS NOT NULL AND chunk_no IS NOT NULL
            AND quote IS NOT NULL AND locator IS NOT NULL)
        OR (origin = 'OWNER' AND extraction_id IS NULL
            AND (quote IS NULL) = (chunk_no IS NULL)
            AND (quote IS NULL) = (locator IS NULL))
    );

INSERT INTO pii.schema_migrations(version) VALUES (77);
