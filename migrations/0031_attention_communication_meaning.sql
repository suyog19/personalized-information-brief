-- Append-only admission for reviewed communication meaning; no new rights or storage.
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
         ((p->>'version'='attention-v0.4'
           AND p->>'review_version' IN ('attention-review-v0.4','attention-review-v0.5','attention-review-v0.6')
           AND jsonb_typeof(p->'proposal'->'communication_meanings')='array'
           AND jsonb_typeof(p->'review'->'checked_meaning_refs')='array'
           AND jsonb_typeof(p->'review'->'checked_qualification_refs')='array'))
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
        p->>'version' NOT IN ('attention-v0.3','attention-v0.4') OR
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
    IF p->>'version'='attention-v0.4' AND (
        jsonb_array_length(p->'proposal'->'communication_meanings') <>
          (SELECT count(DISTINCT m->>'need_ref')
           FROM jsonb_array_elements(p->'proposal'->'communication_meanings') m)
        OR jsonb_array_length(p->'review'->'checked_meaning_refs') <>
          (SELECT count(DISTINCT r) FROM jsonb_array_elements_text(p->'review'->'checked_meaning_refs') r)
        OR EXISTS(
          (SELECT m->>'need_ref' FROM jsonb_array_elements(p->'proposal'->'communication_meanings') m
           EXCEPT SELECT r FROM jsonb_array_elements_text(p->'review'->'checked_meaning_refs') r)
          UNION ALL
          (SELECT r FROM jsonb_array_elements_text(p->'review'->'checked_meaning_refs') r
           EXCEPT SELECT m->>'need_ref' FROM jsonb_array_elements(p->'proposal'->'communication_meanings') m)
          UNION ALL
          (SELECT n->>'need_ref' FROM jsonb_array_elements(p->'proposal'->'needs') n
           EXCEPT SELECT m->>'need_ref' FROM jsonb_array_elements(p->'proposal'->'communication_meanings') m)
          UNION ALL
          (SELECT m->>'need_ref' FROM jsonb_array_elements(p->'proposal'->'communication_meanings') m
           EXCEPT SELECT n->>'need_ref' FROM jsonb_array_elements(p->'proposal'->'needs') n)
        )) THEN
        RAISE EXCEPTION 'attention meaning lacks independently reviewed need coverage';
    END IF;
    RETURN NEW;
END $$;

-- 0028-0030 installed successive versions of this function but omitted their
-- applied-version receipts. Without these markers migrate_all() would replay
-- 0030 after 0031 and silently restore the old admission fence. Those historic
-- SQL files stay untouched; this forward migration supersedes all three fences.
INSERT INTO pii.schema_migrations(version) VALUES(28),(29),(30) ON CONFLICT DO NOTHING;
INSERT INTO pii.schema_migrations(version) VALUES(31);
