-- Append-only source-catalog version fence; no new grants or retention authority.
-- Existing v0.1 decisions and immutable history retain their original semantics.
CREATE OR REPLACE FUNCTION pii.guard_attention_decision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE p jsonb;
BEGIN
    SELECT body INTO p FROM pii.attention_private WHERE owner_scope=NEW.owner_scope
        AND decision_ref=NEW.decision_ref;
    IF p IS NULL OR NOT coalesce(
         (p->>'version'='attention-v0.1' AND p->>'review_version'='attention-review-v0.1'
          AND NOT (p->'proposal' ? 'qualification_coverage')
          AND NOT (p->'review' ? 'checked_qualification_refs'))
         OR
         (((p->>'version'='attention-v0.2' AND p->>'review_version'='attention-review-v0.2')
          OR (p->>'version'='attention-v0.3' AND p->>'review_version'='attention-review-v0.3'))
          AND jsonb_typeof(p->'proposal'->'qualification_coverage')='array'
          AND jsonb_typeof(p->'review'->'checked_qualification_refs')='array'), false)
       OR p->'review'->>'verdict' IS DISTINCT FROM 'ACCEPT'
       OR EXISTS(SELECT 1 FROM jsonb_array_elements(p->'review'->'objections') o
                 WHERE o->>'severity' IN ('MATERIAL','CRITICAL'))
       OR NOT EXISTS(SELECT 1 FROM pii.attention_admissions a WHERE a.owner_scope=NEW.owner_scope
         AND a.decision_ref=NEW.decision_ref AND a.context_fingerprint=p->>'context_fingerprint') THEN
        RAISE EXCEPTION 'attention decision lacks independently accepted admission';
    END IF;
    IF p ? 'qualification_catalog_version' AND (
        p->>'version' IS DISTINCT FROM 'attention-v0.3' OR
        p->>'qualification_catalog_version' IS DISTINCT FROM 'qualification-catalog-v0.3') THEN
        RAISE EXCEPTION 'source-scope catalog requires explicit attention v0.3';
    END IF;
    IF p->>'version' IN ('attention-v0.2', 'attention-v0.3') THEN
        IF p->>'version'='attention-v0.2' AND EXISTS(
            SELECT 1 FROM jsonb_array_elements(p->'proposal'->'qualification_coverage') q
            WHERE q->>'scope'='PARTITIONED') THEN
            RAISE EXCEPTION 'qualification partitions require attention v0.3';
        END IF;
        IF jsonb_array_length(p->'proposal'->'qualification_coverage') <>
           (SELECT count(DISTINCT q->>'qualification_ref')
            FROM jsonb_array_elements(p->'proposal'->'qualification_coverage') q)
           OR jsonb_array_length(p->'review'->'checked_qualification_refs') <>
              (SELECT count(DISTINCT q) FROM jsonb_array_elements_text(p->'review'->'checked_qualification_refs') q)
           OR EXISTS(
             (SELECT q->>'qualification_ref' FROM jsonb_array_elements(p->'proposal'->'qualification_coverage') q
              EXCEPT SELECT q FROM jsonb_array_elements_text(p->'review'->'checked_qualification_refs') q)
             UNION ALL
             (SELECT q FROM jsonb_array_elements_text(p->'review'->'checked_qualification_refs') q
              EXCEPT SELECT q->>'qualification_ref' FROM jsonb_array_elements(p->'proposal'->'qualification_coverage') q)) THEN
            RAISE EXCEPTION 'attention qualification review lacks exact coverage';
        END IF;
    END IF;
    RETURN NEW;
END $$;
