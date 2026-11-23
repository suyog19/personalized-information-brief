-- Ask My Knowledge (Part 2, Phase 2a): owner-scoped private Library storage.
-- Uploaded documents, their versions, retrieval chunks, local embeddings and
-- cited answers. Separate from canonical intent, user knowledge narratives,
-- research observations and immutable evidence: nothing here is evidence.
-- Requires the pgvector image built from infra/postgres/Dockerfile.
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;

CREATE TABLE pii.library_collections (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    collection_id text NOT NULL,
    name text NOT NULL CHECK (length(btrim(name)) BETWEEN 1 AND 120),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, collection_id)
);
CREATE UNIQUE INDEX library_collections_owner_name
    ON pii.library_collections (tenant_scope, owner_scope, lower(btrim(name)));

CREATE TABLE pii.library_documents (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    document_id text NOT NULL,
    title text NOT NULL CHECK (length(btrim(title)) BETWEEN 1 AND 300),
    -- NULL until the first version is accepted; replacing a file adds a version.
    current_version integer CHECK (current_version > 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, document_id)
);

CREATE TABLE pii.library_collection_members (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    collection_id text NOT NULL,
    document_id text NOT NULL,
    added_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, collection_id, document_id),
    FOREIGN KEY (tenant_scope, owner_scope, collection_id)
        REFERENCES pii.library_collections ON DELETE CASCADE,
    FOREIGN KEY (tenant_scope, owner_scope, document_id)
        REFERENCES pii.library_documents ON DELETE CASCADE
);

-- One row per uploaded file. Limits mirror the product contract (25 MB/file).
CREATE TABLE pii.library_document_versions (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    document_id text NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    original_filename text NOT NULL CHECK (length(original_filename) BETWEEN 1 AND 255),
    media_type text NOT NULL CHECK (media_type IN (
        'application/pdf', 'text/plain', 'text/markdown',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/vnd.openxmlformats-officedocument.presentationml.presentation')),
    byte_size bigint NOT NULL CHECK (byte_size BETWEEN 1 AND 26214400),
    content_sha256 text NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    ingestion_status text NOT NULL DEFAULT 'PENDING' CHECK (ingestion_status IN (
        'PENDING', 'PROCESSING', 'READY', 'FAILED')),
    -- A stable safe code only; never raw parser output or document text.
    failure_code text CHECK (failure_code ~ '^[A-Z][A-Z0-9_]{0,63}$'),
    chunker_version text,
    page_count integer CHECK (page_count >= 0),
    chunk_count integer CHECK (chunk_count >= 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    processed_at timestamptz,
    PRIMARY KEY (tenant_scope, owner_scope, document_id, version),
    FOREIGN KEY (tenant_scope, owner_scope, document_id)
        REFERENCES pii.library_documents ON DELETE CASCADE,
    CHECK ((ingestion_status = 'FAILED') = (failure_code IS NOT NULL)),
    CHECK (ingestion_status <> 'READY' OR (chunk_count IS NOT NULL AND processed_at IS NOT NULL))
);
CREATE INDEX library_document_versions_pending
    ON pii.library_document_versions (created_at)
    WHERE ingestion_status IN ('PENDING', 'PROCESSING');

-- Original bytes are kept apart so listing and search never load them.
CREATE TABLE pii.library_document_contents (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    document_id text NOT NULL,
    version integer NOT NULL,
    content bytea NOT NULL,
    PRIMARY KEY (tenant_scope, owner_scope, document_id, version),
    FOREIGN KEY (tenant_scope, owner_scope, document_id, version)
        REFERENCES pii.library_document_versions ON DELETE CASCADE
);
ALTER TABLE pii.library_document_contents ALTER COLUMN content SET STORAGE EXTERNAL;

-- Retrieval passages. locator holds page/slide/heading so answers can cite.
CREATE TABLE pii.library_chunks (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    document_id text NOT NULL,
    version integer NOT NULL,
    chunk_no integer NOT NULL CHECK (chunk_no >= 0),
    body text NOT NULL CHECK (length(body) BETWEEN 1 AND 8000),
    locator jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(locator) = 'object'),
    search tsvector GENERATED ALWAYS AS (to_tsvector('english'::regconfig, body)) STORED,
    PRIMARY KEY (tenant_scope, owner_scope, document_id, version, chunk_no),
    FOREIGN KEY (tenant_scope, owner_scope, document_id, version)
        REFERENCES pii.library_document_versions ON DELETE CASCADE
);
CREATE INDEX library_chunks_search ON pii.library_chunks USING gin (search);
CREATE INDEX library_chunks_owner ON pii.library_chunks (tenant_scope, owner_scope);

-- Local embeddings (BAAI/bge-small-en-v1.5, 384 dimensions). The model and its
-- exact revision are recorded so a model change can re-embed side by side.
CREATE TABLE pii.library_embeddings (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    document_id text NOT NULL,
    version integer NOT NULL,
    chunk_no integer NOT NULL,
    model text NOT NULL CHECK (length(model) BETWEEN 1 AND 200),
    model_revision text NOT NULL CHECK (length(model_revision) BETWEEN 1 AND 200),
    embedding vector(384) NOT NULL,
    PRIMARY KEY (tenant_scope, owner_scope, document_id, version, chunk_no, model),
    FOREIGN KEY (tenant_scope, owner_scope, document_id, version, chunk_no)
        REFERENCES pii.library_chunks ON DELETE CASCADE
);
CREATE INDEX library_embeddings_cosine
    ON pii.library_embeddings USING hnsw (embedding vector_cosine_ops);
CREATE INDEX library_embeddings_owner
    ON pii.library_embeddings (tenant_scope, owner_scope, model);

-- Asked questions and their outcome. NOT_FOUND is a first-class honest result.
CREATE TABLE pii.library_answers (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    answer_id text NOT NULL,
    question text NOT NULL CHECK (length(btrim(question)) BETWEEN 1 AND 2000),
    outcome text NOT NULL CHECK (outcome IN ('ANSWERED', 'NOT_FOUND', 'FAILED')),
    answer_text text,
    prompt_version text NOT NULL,
    model_provider text,
    model_id text,
    model_run_id text,
    retrieval_version text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, answer_id),
    CHECK ((outcome = 'ANSWERED') = (answer_text IS NOT NULL))
);
CREATE INDEX library_answers_recent
    ON pii.library_answers (tenant_scope, owner_scope, created_at DESC);

-- Each claim cites a stored passage. Deleting a document removes its citations.
CREATE TABLE pii.library_answer_citations (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    answer_id text NOT NULL,
    citation_no integer NOT NULL CHECK (citation_no > 0),
    document_id text NOT NULL,
    version integer NOT NULL,
    chunk_no integer NOT NULL,
    quote text NOT NULL CHECK (length(quote) BETWEEN 1 AND 1000),
    PRIMARY KEY (tenant_scope, owner_scope, answer_id, citation_no),
    FOREIGN KEY (tenant_scope, owner_scope, answer_id)
        REFERENCES pii.library_answers ON DELETE CASCADE,
    FOREIGN KEY (tenant_scope, owner_scope, document_id, version, chunk_no)
        REFERENCES pii.library_chunks ON DELETE CASCADE
);
CREATE INDEX library_answer_citations_chunk
    ON pii.library_answer_citations (tenant_scope, owner_scope, document_id, version, chunk_no);

-- Owner-controlled data: the serving role may create, change and delete it.
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pii_app') THEN
        GRANT SELECT, INSERT, UPDATE, DELETE ON pii.library_collections,
            pii.library_documents, pii.library_collection_members,
            pii.library_document_versions, pii.library_document_contents,
            pii.library_chunks, pii.library_embeddings, pii.library_answers,
            pii.library_answer_citations TO pii_app;
    END IF;
END $$;
INSERT INTO pii.schema_migrations(version) VALUES (66);
