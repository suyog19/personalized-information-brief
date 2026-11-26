# Ask My Knowledge real-model answer check

**Paid.** `live_check.py` asks real questions through a running local demo, so each
question makes up to two model calls through the demo's configured provider. Run it
only with the owner's approval and a cost cap. The provider key stays inside the demo.

It signs in as its own Academic Demo user (`answer-check@example.test`, simulated
email), never the owner's account. It uploads the synthetic retrieval corpus (plus
any `../library-retrieval/local/*.pdf`) to that user's library and asks each case in
`cases.jsonl` (plus `local/answer-cases.jsonl`). Before each question it stops if the
answer's worst case ($0.18) could take recorded spend past `--max-usd`, and it stops
on any uncertain charge.

```bash
python3.11 evals/library-answers/live_check.py --prepare-only          # free: sign in, upload, index
python3.11 evals/library-answers/live_check.py --confirm-spend --max-usd 1
```

Results (answers, citations, removed sentences, cost) go to `results/`, which is
git-ignored. Grading is by hand. `evidence_quoted` and `cited_expected_document` are
only hints: look-alike documents are deliberate, so a correct answer may cite another
document.

## 24 November 2026: 20 questions, $0.157 (writer v0.2, checker v0.1, context v0.2)

| Result | Cases |
|---|---|
| Correct, cited answer | 14 of 18 answerable (one from the deliberately look-alike synthetic statute) |
| Honest "not found" for unanswerable questions | 2 of 2 |
| Invented facts | 0 |
| Correct sentences wrongly removed by the check | live-06 (2 sentences): the checker sees passage text but not the document name, so "Under the Master Services Agreement, ..." could not be confirmed |
| Retrieval missed the answer | live-02 (72-hour rule ranked 10th, the look-alike law answered instead), live-11 ("churn target" vs "Key Metrics 2027") |
| PDF table split into columns | local-live-02: the penalty amounts of the DPDP Schedule are separated from their rows |
| Gap overstated | live-02 and local-live-02 say "the documents do not specify" when only the passages searched do not |

### Fixes after this check (not yet re-measured with a real model)

- Checker `library-answer-checker-v0.2` receives each cited passage's document name and
  location, so a sentence that names its source document can be confirmed; quotes are
  still copied only from passage text.
- Writer `library-answer-writer-v0.3` describes a gap as what the passages found do not
  state, never what the documents do not contain; the answer shows it as "Not found in
  the passages searched".
- Retrieval misses and the split PDF table are left for later steps.

## 25 November 2026: same 20 questions, $0.165 (writer v0.3, checker v0.2, search v0.4)

After the checker and gap-wording fixes and the reranker. Graded by hand.

| Result | 24 Nov | 25 Nov |
|---|---|---|
| Correct, cited answer (18 answerable) | 14 | **17** (two from the look-alike synthetic statute) |
| Honest "not found" (2 unanswerable) | 2 | 2 |
| Invented facts | 0 | 0 |
| Correct sentences wrongly removed | 2 | **0** (live-06 now answers from both contracts) |
| Gap wording overstated | 2 | **0**: every gap now says "The passages found do not state ..." |

- live-02 (72-hour breach rule) is now answered from the synthetic statute, and the
  DPDP gap correctly says the passages found give no deadline.
- live-11 ("churn target" against a slide titled "Key Metrics 2027") is still not found:
  the remaining retrieval miss.
- local-live-02 is now answered from the look-alike synthetic statute (250 million
  crowns). The DPDP amount is still unreachable because its Schedule table is extracted
  column by column (PDF table rows, not yet done).
