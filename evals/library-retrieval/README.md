# Ask My Knowledge retrieval evaluation

Measures how often PIB's search puts the passage that answers a question into the
results the answer writer sees. It measures **retrieval only**, not answer quality:
no model or provider is called, and it costs nothing.

## What it runs

`launch.py` starts a throwaway pgvector PostgreSQL on a private Docker network and
runs `run.py` inside a PIB runtime image (which carries the pinned embedding model),
with this checkout's source mounted read-only. `run.py` uses the real pipeline:
upload, extraction, chunking, embedding, storage and hybrid search. Containers,
network and database are removed afterwards. No demo or DEV installation is touched.

```bash
python3.11 evals/library-retrieval/launch.py --label baseline
```

Results are written to `results/<label>-<partition>.json`.

## Corpus

Eleven synthetic documents (no real people, companies or user records) in the five
supported formats, chosen for shapes that make retrieval hard:

- a long single-topic statute typeset as a plain PDF with no visual headings;
- contracts, policies, decks and board notes that deliberately resemble each other
  (two contracts, a handbook and a security policy, two board meetings, two decks);
- answers that exist only in slide speaker notes;
- unstructured prose with no headings.

Sources are plain text in `corpus/`; `render.py` turns them into PDF, Word,
PowerPoint, Markdown and text files deterministically. `corpus_digest` in each result
identifies exactly what was measured.

## Cases and partitions

Each case names its document and an exact **evidence** phrase. A result counts as
found when a returned passage from that document contains the evidence (case and
whitespace ignored), so scores stay comparable when chunking changes.

- `cases/development.jsonl`: used while improving search. Includes four questions
  with no answer anywhere (`absent`), reported for information only.
- `cases/holdout.jsonl`: held back. Measure it only at checkpoints (baseline and the
  end of each improvement step) and never tune against its individual cases.
  `--partition holdout --confirm-holdout`.

`tests/unit/test_library_retrieval_eval.py` checks offline that every evidence phrase
exists in its extracted document and that partitions share no questions.

## Metrics

- `hit@k`: share of cases whose evidence is in the top k results. **hit@8 matters
  most**: the answer writer receives the top 8 passages.
- `mrr@20`: mean reciprocal rank. With a small library, hit@8 saturates; hit@1, hit@3
  and MRR show how a larger library would push answers out of the top 8.
- `in_writer_context`: share of cases whose evidence is in what the answer writer
  actually receives: the top 8 results, each widened by its neighbouring passages in
  the same section. `writer_context_characters` is its average size.
- `diagnosis` (for misses): the evidence passage's rank in each half of the search
  (keyword and meaning) out of 200 candidates.
- `evidence_split_across_passages`: evidence cut between two passages, which no
  ranking can find whole (a chunking problem, not a ranking one).

## Private local documents (optional)

Put your own files and a `cases.jsonl` in `local/` (git-ignored) and add `--local`.
Results from such runs are written as `*-local.json` and are not committed.

## Results so far

| Measurement | Cases | Rank 1 | Top 3 | Top 8 | Reaches writer | MRR |
|---|---|---|---|---|---|---|
| Baseline, development | 60 | 0.85 | 0.93 | 0.97 | 0.97 | 0.90 |
| Steps 2–3, development | 60 | 0.87 | 0.93 | 0.97 | 0.98 | 0.91 |
| Baseline, development + one real 21-page statute (local) | 62 | 0.73 | 0.84 | 0.90 | 0.90 | 0.79 |
| Steps 2–3, development + the same statute (local) | 62 | 0.82 | 0.90 | 0.95 | 0.97 | 0.87 |
| Baseline, held back | 23 | 0.83 | 0.96 | 0.96 | 0.96 | 0.89 |
| Steps 2–3, held back | 23 | 0.74 | 0.91 | 1.00 | 1.00 | 0.84 |

PDF reading-order fix (`library-extract-v0.3`) measured unchanged on all three sets
(`results/reading-order-*.json`): none of these documents draws text out of order.

Section lead-ins in the writer context (`library-context-v0.2`) also leave retrieval
unchanged (`results/section-openings-*.json`); writer context grows by about 200
characters on the set with the real statute.

Before steps 2–3 the writer received exactly the top 8, so "reaches writer" equals
top 8 for the baselines. On the held-back set more answers now reach the writer, but
fewer rank first: the reranker step targets ranking order.

### Step 4: larger embedding model, measured and not adopted (25 November 2026)

`BAAI/bge-base-en-v1.5` (768 dimensions, MIT) against the current
`BAAI/bge-small-en-v1.5`, everything else unchanged (`results/bge-base-*.json`; they
say `library-search-v0.3`, which differs from v0.2 only by the per-model floor).
bge-base scores the same passages about 0.07 lower (median right passage 0.64 against
0.71 on the development questions), so with the bge-small floor of 0.55 it hid right
passages; its floor was set on development questions only to 0.45, the value that
leaves the same 3 of 56 right passages to the keyword signals.

| Set | Model | Rank 1 | Top 3 | Top 8 | Reaches writer | MRR |
|---|---|---|---|---|---|---|
| Development | small | 0.87 | 0.93 | 0.97 | 0.98 | 0.91 |
| Development | base | 0.78 | 0.93 | 0.98 | 1.00 | 0.86 |
| + real statute (local) | small | 0.82 | 0.90 | 0.95 | 0.97 | 0.87 |
| + real statute (local) | base | 0.74 | 0.90 | 0.95 | 0.97 | 0.83 |
| Held back | small | 0.74 | 0.91 | 1.00 | 1.00 | 0.84 |
| Held back | base | 0.78 | 0.91 | 1.00 | 1.00 | 0.86 |

Indexing took about 3 times as long (117 s against 37 s for the local set) and the
runtime image grew from 0.86 to 1.55 GB. It did not fix the 72-hour breach miss from
the real-model check (rank 9). Not adopted: bge-small stays the default and the only
model in the image. Kept: migration 0072 lets vectors of more than one model sit side
by side, and a background sweep re-embeds existing passages after a model change, so
a later switch needs no re-upload.

### Step 5: local reranker, adopted (25 November 2026)

`cross-encoder/ms-marco-MiniLM-L6-v2` (Apache-2.0, 91 MB, same tokenizer file as the
embedding model) reads each question with the 20 best fused passages and scores
them. `library-search-v0.4` blends its order with the fused order (a reciprocal-rank
term each), so a passage both searches put first is not displaced by the reranker
alone. On development questions this was compared with ordering by the reranker
alone, which ranked the real statute worse (rank 1 0.84, top 8 0.95), and the
blend was chosen (`results/rerank-*.json`).

| Set | Search | Rank 1 | Top 3 | Top 8 | Reaches writer | MRR |
|---|---|---|---|---|---|---|
| Development | v0.2 | 0.87 | 0.93 | 0.97 | 0.98 | 0.91 |
| Development | v0.4 | 0.85 | 0.97 | 0.97 | 0.98 | 0.90 |
| + real statute (local) | v0.2 | 0.82 | 0.90 | 0.95 | 0.97 | 0.87 |
| + real statute (local) | v0.4 | 0.87 | 0.92 | 0.97 | 0.98 | 0.90 |
| Held back (checkpoint) | v0.2 | 0.74 | 0.91 | 1.00 | 1.00 | 0.84 |
| Held back (checkpoint) | v0.4 | 0.78 | 0.96 | 1.00 | 1.00 | 0.86 |

The 72-hour breach question that the real-model check missed (dev-002 on the set with
the real statute) now reaches the writer. Reranking 20 passages takes about 1.1 s per
search on an Apple Silicon Mac running the amd64 image; the image grows by about
90 MB. Without the reranker files, search keeps its fused order and says so
(`reranker: null`).
