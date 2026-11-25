-- Ask My Knowledge: let passage vectors from more than one local embedding model sit
-- side by side, so the Library can move from BAAI/bge-small-en-v1.5 (384 dimensions)
-- to BAAI/bge-base-en-v1.5 (768) and re-embed existing passages in the background
-- without deleting anything. Rows keep their model and revision (already part of the
-- key), each model's vectors have their own approximate-search index, and every
-- vector of a known model must have that model's size. Existing 384-dimension rows
-- are unchanged, and code that wrote or searched them keeps working.
DROP INDEX pii.library_embeddings_cosine;

ALTER TABLE pii.library_embeddings ALTER COLUMN embedding TYPE vector;

-- A vector from a known model must have that model's size (each index casts to it).
ALTER TABLE pii.library_embeddings
    ADD CONSTRAINT library_embeddings_model_dimensions CHECK (
        (model <> 'BAAI/bge-small-en-v1.5' OR vector_dims(embedding) = 384)
        AND (model <> 'BAAI/bge-base-en-v1.5' OR vector_dims(embedding) = 768)
    );

CREATE INDEX library_embeddings_cosine_small
    ON pii.library_embeddings USING hnsw ((embedding::vector(384)) vector_cosine_ops)
    WHERE model = 'BAAI/bge-small-en-v1.5';
CREATE INDEX library_embeddings_cosine_base
    ON pii.library_embeddings USING hnsw ((embedding::vector(768)) vector_cosine_ops)
    WHERE model = 'BAAI/bge-base-en-v1.5';

INSERT INTO pii.schema_migrations(version) VALUES (72);
