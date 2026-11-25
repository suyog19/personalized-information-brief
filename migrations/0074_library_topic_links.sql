-- Ask My Knowledge 2b: the owner can link Library documents and collections to a
-- thing they follow (a tracking item). Links are owner-scoped, carry no document
-- text and vanish with the document or collection. A link never changes the tracked
-- intent, the research or a published brief: briefs show passages from linked
-- documents beside the reviewed content, found by local search at read time.
-- tracking_id is checked against the owner's live tracking items by the application;
-- removed tracking items keep their row (soft removal), so their links are ignored.
CREATE TABLE pii.library_topic_documents (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    tracking_id text NOT NULL CHECK (tracking_id ~ '^trk_[a-f0-9]{32}$'),
    document_id text NOT NULL,
    linked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, tracking_id, document_id),
    FOREIGN KEY (tenant_scope, owner_scope, document_id)
        REFERENCES pii.library_documents ON DELETE CASCADE
);
CREATE INDEX library_topic_documents_document
    ON pii.library_topic_documents (tenant_scope, owner_scope, document_id);

CREATE TABLE pii.library_topic_collections (
    tenant_scope text NOT NULL,
    owner_scope text NOT NULL,
    tracking_id text NOT NULL CHECK (tracking_id ~ '^trk_[a-f0-9]{32}$'),
    collection_id text NOT NULL,
    linked_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_scope, owner_scope, tracking_id, collection_id),
    FOREIGN KEY (tenant_scope, owner_scope, collection_id)
        REFERENCES pii.library_collections ON DELETE CASCADE
);

INSERT INTO pii.schema_migrations(version) VALUES (74);
