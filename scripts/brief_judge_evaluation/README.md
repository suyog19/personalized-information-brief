# Cross-model brief judge (Phase 1)

Standalone Python 3.11 utility that scores PIB's finished briefs with a Claude judge,
following the pattern of `scripts/brief_composer_evaluation/`. It imports no PIB
application code. Scope, budget and plan: the team's *PIB Cross-Model LLM-as-a-Judge:
Scope and Implementation Plan* document.

The judge is deliberately a different provider from PIB's generator (OpenAI), so it
does not grade its own model's work. It is evaluation only: it has no publication
authority and changes nothing in PIB.

## Commands

| Command | Paid? | What it does |
| --- | --- | --- |
| `export` | No | Reads your retained runs from a **localhost** Academic Demo through the Research Workbench API and saves each run unchanged. |
| `prepare` | No | Normalizes cases, computes mechanical metrics, builds every judge request and estimates cost. Reads no credential and makes no provider call. |
| `run` | **Yes** | Sends prepared cases to Claude. Requires an approval reference, a cost ceiling and dated pricing. |

All output must be outside every Git checkout; the tool refuses otherwise.

### Export (unpaid)

Research Workbench must be enabled for your demo account
(`PIB_RESEARCH_WORKBENCH_DEV_OWNERS`, see `docs/development/teammate-demo-setup.md`).
The sign-in email is read from an environment variable so it stays out of shell history:

```sh
PIB_DEMO_EMAIL=you@example.com python scripts/brief_judge_evaluation/evaluate.py \
  export --output-dir ~/pib-judge-work/baseline
```

Only `http://127.0.0.1`, `localhost` or `::1` APIs are accepted. Each run is saved as
`raw/<run_id>.json` and is never overwritten.

### Prepare (unpaid)

```sh
python scripts/brief_judge_evaluation/evaluate.py prepare \
  --cases ~/pib-judge-work/baseline \
  --output-dir ~/pib-judge-work/baseline-prepared \
  --pricing ~/pib-judge-work/pricing-opus-5-5.json
```

Pricing is a dated, source-attributed file you maintain:

```json
{"model": "claude-opus-5-5", "as_of": "2026-11-03",
 "source_url": "https://platform.claude.com/docs/en/about-claude/pricing",
 "input_per_million": 4, "cache_write_per_million": 5,
 "cache_read_per_million": 0.2, "output_per_million": 20}
```

`prepare-summary.json` lists per-case metrics, an input-token estimate, a typical cost
and a conservative reservation (full `max_tokens` output).

### Run (paid; needs an approved budget)

```sh
ANTHROPIC_API_KEY="$(security find-generic-password -a "$USER" -s anthropic-api-key -w)" \
python scripts/brief_judge_evaluation/evaluate.py run \
  --cases ~/pib-judge-work/baseline --output-dir ~/pib-judge-work/judgments \
  --pricing ~/pib-judge-work/pricing-opus-5-5.json \
  --max-cost-usd 10 --approval-ref "<who approved, when>" --repeats 1
```

Requires the `anthropic` Python SDK in your own environment (`pip install anthropic`);
it is imported only by `run`. Safeguards:

- One attempt per case and repeat; SDK retries are off. A folder with an
  `admission.json` is never re-sent, so an uncertain charge is never repeated.
- Before each call a conservative reservation is checked against the ceiling, counting
  prior spend and unresolved reservations from `ledger.jsonl`.
- Every call appends tokens, cost, request ID, stop reason and validation result to
  `ledger.jsonl`. An unknown charge keeps its full reservation.
- The judge's JSON is validated against the rubric schema and rules; invalid output is
  kept as `invalid-assessment.json`, never repaired.

Judge model: `claude-opus-5-5` (default, effort `medium`) or `claude-sonnet-5-5` for the
comparison pass. Server-side model fallback is deliberately not enabled: a judgment must
come from the named judge model, so a refusal is recorded as a failed judgment instead.

## What the judge sees

`accepted_intent`, `publication` (published or withheld, and the recorded reason), the
published `brief` or the research agent's `proposed_findings`, `sources_read` (excerpts
with observation references), `retrieval_record` (searches, candidate counts, pages read)
and `mechanical_metrics`. PIB's own reviewer and Fidelity verdicts are kept in the case
file for later comparison but are **not** sent to the judge, so it is not anchored on them.

Exa candidate URLs are not retained by PIB, so "relevant candidates not read" is reported
only as counts.

**Source excerpts.** By default the Workbench shows excerpts without a display grant as
`[Source passage withheld]`, so the judge can't check grounding or citations and marks
findings `NOT_CHECKABLE`. To evaluate your own runs, start the demo with
`PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS=1` (PR #271), then export. In the 8-run
pilot this raised exact agreement with human scores from 67% to 86%, with every score
within 1 point. Keep exports and judgments private; they contain source text.

With rubric v0.2 the judge also sees every page-read attempt with its outcome (OK, DENIED,
UNAVAILABLE) and reason, and an optional `reference_answer`.

### Reference answers (v0.2, optional)

`--references DIR` adds an answer to the same request from another system (for example a
public LLM), one `<run_id>.md` per case; every case needs one, or none. The judge treats
it as unverified: it may only flag possible coverage gaps, never decide whether a claim
is true, and it lists points only the reference makes and points only the brief makes.
Judgments with references are stored under a separate `-ref` label, and each admission
records the reference's digest.

## Rubric

Each `rubric-v*.json` holds the judge instructions, eight dimensions with anchors, the
failure sources (RETRIEVAL, SYNTHESIS, WRITING, NONE) and the strict output schema. Its
instructions, dimensions and schema are digest-locked in `evaluate.py`: any change needs
a new rubric file and version, never an edit in place. Select one with `--rubric`.

| Version | Status | Notes |
| --- | --- | --- |
| `v0.1` | Kept | Scores 1 to 5 for every dimension. |
| `v0.2` | Default | From the 8-request pilot (22 Nov 2026). Scores are `"1"`-`"5"` or `"N/A"`. N/A is required, and only allowed, for grounding and citations when there are no findings and for recency when no page was read (enforced in code). Over-hedging lowers uncertainty honesty; repeated caveats are named under clarity; an honest "cannot answer" still scores 1 for coverage. |

## Limits

Unit tests use synthetic fixtures and establish control-path behaviour only, not judge
quality. Judge agreement with human labels is established in Phase 1 steps 7 to 9.
