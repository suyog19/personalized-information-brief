# External Research evaluator (#216)

Standalone Python 3.11 utility following `scripts/brief_composer_evaluation/`.
It imports no PIB code, starts no services, and never runs research, search or
Composer. Preparation is offline and does not read provider credentials.
Use the existing repository `dev` and `runtime` extras (`jsonschema`, `httpx`).

## Prepare a campaign without provider calls

```powershell
python scripts/research_decision_evaluation/evaluate.py `
  --captures C:/private-study/all-research-decision-requests-responses-20261117.zip `
  --output-dir C:/private-study/research-baseline
```

`--captures` accepts the owner-held November ZIP or an extracted directory. Each
call folder may contain `request.raw.json`, `request.decoded.json`,
`actual-output.json` (or a captured provider `response.json`), and
`capture-metadata.json` / `missing-capture.json`. Full schemas stay in the original
request. Raw/decoded disagreement, malformed input and hash mismatches are
reported without inventing originals. ZIP paths, links, duplicate members and
sizes are checked; nothing is extracted. Original files remain unchanged.

For one call, use `--request original-request.json --response actual-output.json`
instead of `--captures`. Both the original escaped `input` and readable decoded
`input` are supported. Unexpected input fields fail closed rather than silently
letting an attached future-context field influence a judgment.

Default `--level both` prepares individual decisions and a separate whole-result
entry for each journey. `--level decision` and `--level research` select one level.
The decision-only November archive represents 218 calls from 45 journeys: 216
complete pairs, one response without its request, and one call missing both
original bodies. Expect 216 prepared decision requests, two insufficient decision
captures and 45 insufficient whole-result entries. These counts are historical
dataset context, never an implementation condition or acceptance threshold.

## Supply authentic whole-research results separately

The decisions alone cannot establish what Research finally produced. Add:

```text
--research-artifacts C:/private-study/integrated-20261116-ce117ae
```

The campaign adapter reads only retained `cases/*/retained-records.json` (including
the Live subtree), selects each case's actual run via `outcome.json`, and projects
its accepted intent, completed research proposal, observations, source permits,
inspection windows and action history. It excludes Composer, final briefs and
reviewer judgments. Where privacy-wrapper working state is not exported, the
original retained action/tool event bodies supply history instead. These are
existing records, not reconstructed model requests. Failed/incomplete
investigations remain insufficient. The
two historical journeys need separately supplied bundles because their artifacts
have a different retained layout; the adapter does not reconstruct them.

The admitted canonical reference is resolved to the exact retained canonical body,
matching owner, conversation, reference and version. A bare canonical reference,
missing body or ambiguous match is insufficient for whole-result judging. The
accepted question is never inferred from the researcher's own claims or gaps.

Alternatively, `--research-artifacts` accepts a JSON object/list or directory of
explicit bundles with:

```json
{
  "case_id": "your-stable-scenario",
  "run_ref": "the-original-research-run",
  "accepted_need": {"semantic_payload": {"goal": {"text": "The original accepted question"}}},
  "research_output": {
    "outcome": {"original": "complete retained research outcome"},
    "assessments": []
  },
  "observations": [],
  "history": [],
  "provenance": {"retained_artifact_sha256": "original artifact hash"},
  "comparison_scope": {"source_release": "pin the same evidence opportunity"}
}
```

The strings above describe where original objects belong; they are not fabricated
research evidence. Keep the real outcome, assessments, passages and history
complete. Empty observation/history arrays can be authentic for an inconclusive
attempt; absence of an artifact is different. Optional `capabilities`,
`inspection_windows` and `source_rights` provide further retained evidence.
Matching `case_id`/`run_ref` associates the bundle with its journey. For research-only
bundles no decision archive is needed. Presence checks do not certify authenticity
or current source permission. Whole-result judging is before Composer.

## Judging and mechanical checks

`rubric-v0.1.json` pins the exact #216 ordinal anchors, independent judge
instructions and two strict response schemas by digest. Decision metrics:
Coverage Priority, Action Choice Quality, Resource Judgment. Research metrics:
Question Coverage, Evidence Quality, Gap Handling, Research Efficiency. Each accepts
integer 1–5, `N/A`, or `INSUFFICIENT_INFORMATION`. Every score needs an explanation
and resolvable local JSON-pointer citations. Scores 1–2 require concrete concerns
and a visibly feasible alternative where applicable; inapplicability needs a reason.
Pointers are checked mechanically; semantic entailment still needs calibration.

Decision judges receive only that original request's instructions, input and
schema, selected output and deterministic checks. Archive labels, future calls,
subsequent tool results and complete-result judgments are not included. Prior
review already inside an original recovery request is legitimately visible then.
Captured instructions/source text are untrusted data to the external judge.

Mechanical PASS/FAIL/N/A/INSUFFICIENT_INFORMATION stays separate: actual captured
schema, action arguments, offered discovery/knowledge capability, known source
navigation, recovery references and action allowance. Unknown menus never establish
a heading. Unlisted URLs are not automatically denied: positive locator lists are
not exhaustive. Current rights/financial/dispatch authority is always unknown
offline; these checks grant no execution or publication authority. A high model
score cannot erase a mechanical failure.

## Optional explicitly approved paid judging

This implementation does **not** authorize paid evaluation. Obtain fresh specific
owner approval for this external judge, dataset scope and a finite total ceiling.
Use your own authorized `OPENAI_API_KEY`. Add to the same preparation command:

```text
--execute --approval-ref <specific-owner-approval> --max-cost-usd <total-ceiling>
--pricing C:/private-study/approved-pricing.json
```

The pricing file requires `model: gpt-6-sol`, `as_of`, `source_url`, and decimal USD
rates `input_per_million`, `cached_input_per_million`, `output_per_million`. Verify
the dated prices yourself; there is no provider reconnaissance or assumed current
November price. Judge settings follow the Composer utility: `gpt-6-sol`, 6,144
output tokens, default service tier, explicit caching, no storage, original OpenAI
Responses endpoint, no redirects or retries. They are recorded in the protocol.

The entire prepared batch must fit a conservative reservation before its first
call: serialized request bytes plus overhead as input tokens and full output
allowance, without a cache discount. This estimate is not a provider billing cap.
Each dispatch also records its own admission. Receipts retain actual known usage,
dated tariff cost, IDs and unresolved exposure. Any provider failure, unknown
usage, invalid judgment or exceeded reservation stops subsequent calls. No score
repair, retry, alternate endpoint or automatic reserve release occurs. An admitted
batch cannot execute again, including after interruption. Preserve stale locks,
admissions and receipts for operator review; do not create a replacement run to hide
possibly charged work. Interrupted calls retain their full unresolved reservation.

Artifacts must be outside **every Git checkout**. Prepared requests can be reused
only with identical content; changing inputs requires a separate explicit study.
All originals, profiles, passages, judge payloads and accounting remain private.

## Small explicit evaluation cohorts

Keep one output directory and its full `prepared.json` inventory for a campaign.
Use exact `key` values from `prepared.json`, `results.json` or `results.csv` to
preview a bounded cohort without supplying the sources again:

```powershell
python scripts/research_decision_evaluation/evaluate.py `
  --output-dir C:/private-study/research-baseline `
  --batch-id pilot-01 `
  --case-key decision-<exact-key> `
  --case-key research-<exact-key>
```

Preview makes no provider calls. To execute, obtain explicit approval for that
cohort and append the existing `--execute`, `--approval-ref`, `--pricing` and
`--max-cost-usd` arguments. Both `--batch-id` and one or more `--case-key` values
are required for cohort mode. Unknown, repeated or unpreparable keys are rejected.
No case ordering, identity, comparison scope or judge payload changes.

Each cohort has an immutable `cohorts/<batch-id>/batch-admission.json`; original
per-case admissions, responses, receipts and failures stay in the original case
folders. Reports always include **the full campaign denominator**, including
unselected PREPARED, failed, insufficient and interrupted cases. They record the
cohort selections and each attempted case's `batch_id`. Preview selections are
printed but do not admit or reserve a paid operation.

After a failure, inspect its receipt and preserve all evidence. With a new approval
reference and batch ID, explicitly select **only never-admitted cases** for the
next cohort. A case selected but never dispatched by the earlier cohort is eligible.
A failed, incomplete, uncertain or successful attempted case is never eligible
again, even under a different cohort name. An unresolved prior charge blocks all
further cohorts. A stale campaign `operator.lock` also blocks execution; the CLI
does not clear interrupted locks or release reservations.

`--max-cost-usd` remains a **cumulative campaign ceiling**, including all known
prior charges. The full next cohort reservation must fit the remaining ceiling
before any dispatch. A smaller cohort does not reset spending. Approvals are
recorded independently for each cohort. The original all-PREPARED execution mode
and existing preparation/admission formats remain readable. After a legacy batch
failure, explicit cohorts can select its untouched cases subject to the same guards.
Do not copy outputs into a new directory to evade attempt or charge records;
duplicate prevention and accounting cover this campaign directory, not unrelated
study directories. Repeated improvement experiments use separately approved
campaigns and the existing context/protocol comparison rules.

## Local private-file protection

The utility restricts newly created and existing output artifacts to the current
operator before writing private content. POSIX directories use `0700`, files
`0600`; on macOS, extended ACLs are removed before applying these modes. Windows
uses built-in Windows PowerShell/.NET to replace the output DACL with a single
current-user FullControl entry, inherited by new children. Explicit foreign grants
on existing artifacts are removed too. No new package or PIB policy is involved.

Permission failures stop preparation/execution; there is no permissive fallback.
Linked directories, symbolic/hard-linked artifacts, reparse points and special
files inside an output are rejected. Existing artifact contents and modification
times are preserved when only permissions are tightened. Parent directories
outside the chosen output are not recursively modified. Administrators/root,
backup software, synchronization and downstream copies are outside this local
permission boundary; choose a suitable private local filesystem. Native Windows
ACL and Linux mode tests are distinct from actual macOS hardware verification.

## Reports and comparisons

- `prepared.json`: frozen protocol and complete case inventory.
- Per-case `context.json`, `judge-request.json`, preparation/insufficiency records;
  after execution, raw response, admission, receipt and valid/invalid assessment.
- `results.json` / `results.csv`: every decision and journey, mechanical results,
  individual scores, failures and insufficiency. CSV text is escaped for spreadsheet use.
- `summary.json`: status/score/check distributions and known/unresolved exposure.

Use `--compare-baseline C:/private-study/baseline` on the candidate command to
write `comparison.json`. Judge rubric/model/settings must match. Decision pairing
uses stable case/step/attempt and exact input/schema fingerprints; different
contexts are explicitly non-comparable. Whole-result pairing also requires an
explicit unchanged `comparison_scope` (same source opportunity/conditions) and
accepted need. Different run IDs are preserved as provenance. Missing cases,
non-numeric scores, mechanical failures and ordinal regressions stay visible;
there are no weighted means, invented pass thresholds or automatic acceptance.
The JSON reports are regenerable views; source captures and execution evidence are
never rewritten. Keep separate reviewed runs rather than cherry-picking results.

## November baseline commands

Replace `<checkout>` with this feature checkout and choose a new private output:

```powershell
python <checkout>/scripts/research_decision_evaluation/evaluate.py `
  --captures C:/Users/ADMIN/pib-campaigns/integrated-20261116-ce117ae/owner-review/research-decision-requests-20261117/all-research-decision-requests-responses-20261117.zip `
  --research-artifacts C:/Users/ADMIN/pib-campaigns/integrated-20261116-ce117ae `
  --output-dir C:/Users/ADMIN/pib-campaigns/integrated-20261116-ce117ae/owner-review/research-evaluator-baseline
```

That command only prepares. Do not add `--execute` until the specific paid
approval, pricing and ceiling exist. Historical bundles may be supplied in a
separate research-only preparation. These are exposed Development cases, not fresh
Validation. Holdout remains sealed. Mocked tests establish control behavior, not
judge calibration or real-model research-quality acceptance.

```text
python -m pytest tests/unit/test_external_research_evaluator.py tests/unit/test_external_composer_evaluator.py -q
python -m ruff check scripts/research_decision_evaluation tests/unit/test_external_research_evaluator.py
python -m mypy --strict scripts/research_decision_evaluation/evaluate.py
```
