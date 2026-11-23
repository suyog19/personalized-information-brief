-- Ask My Knowledge 2a step 4: cited answers, independent check and cost record.
-- Additive. Answers are the owner's private records: not evidence, not canonical
-- intent and not user-knowledge narratives. Deleting a document removes its
-- citations (0066 cascade); the answer then shows "source deleted" for them.

ALTER TABLE pii.library_answers
    ADD COLUMN failure_code text
        CHECK (failure_code IS NULL OR failure_code ~ '^[A-Z][A-Z_]{0,63}$'),
    ADD COLUMN checker_version text CHECK (length(checker_version) BETWEEN 1 AND 200),
    -- Kept sentences in order: [{"text": ..., "citations": [citation_no, ...]}].
    ADD COLUMN sentences jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(sentences) = 'array'),
    ADD COLUMN unanswered_part text CHECK (length(unanswered_part) BETWEEN 1 AND 600),
    ADD COLUMN removed_sentences integer NOT NULL DEFAULT 0 CHECK (removed_sentences >= 0),
    ADD COLUMN previous_answer_id text,
    -- Search scope only (collection/document identifiers), never text.
    ADD COLUMN scope jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(scope) = 'object'),
    ADD COLUMN model_calls integer NOT NULL DEFAULT 0 CHECK (model_calls BETWEEN 0 AND 10),
    ADD COLUMN input_tokens bigint CHECK (input_tokens >= 0),
    ADD COLUMN output_tokens bigint CHECK (output_tokens >= 0),
    ADD COLUMN cost_usd numeric(14, 8) CHECK (cost_usd >= 0),
    -- KNOWN: every call reported usage; UNKNOWN: a call may have been charged
    -- without a usable report (recorded, never discarded); NONE: no model call.
    ADD COLUMN cost_status text NOT NULL DEFAULT 'NONE'
        CHECK (cost_status IN ('NONE', 'KNOWN', 'UNKNOWN')),
    ADD CONSTRAINT library_answers_failure_coherent
        CHECK ((outcome = 'FAILED') = (failure_code IS NOT NULL)),
    ADD CONSTRAINT library_answers_cost_coherent
        CHECK ((cost_status = 'NONE') = (model_calls = 0));

ALTER TABLE pii.library_answer_citations
    ADD COLUMN sentence_no integer NOT NULL DEFAULT 0 CHECK (sentence_no >= 0);

INSERT INTO pii.schema_migrations(version) VALUES (68);
