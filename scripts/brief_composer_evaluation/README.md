# External Brief Composer evaluator

Issue #212 reference utility, extracted from the owner's 17 November 2026 external
instruction study. It imports no PIB application code and needs no running PIB
application. Install the repository's existing `dev` and `runtime` extras on Python
3.11 for `jsonschema` and `httpx`.

`rubric-v0.2.json` preserves the latest study's exact evaluator instructions, JSON
schema, seven score definitions and five separate integrity gates. The evaluator
uses `gpt-6-sol`, a strict `ExternalBriefAssessmentV02` response, 6,144 output tokens,
default pricing tier, no storage and explicit caching without breakpoints. The
instruction and canonical schema digests are checked by the utility. Changing the
rubric requires a new explicit version, not relabeling historical judgments.

Scores consider only the evidence and reader context supplied to Composer. Every
score below 5 requires a cited defect, reader impact and improvement feasible with
that same input. Upstream gaps are separate. Mandatory copies across qualification
fields alone are not clutter; unnecessarily long or avoidably repeated prose still
is. Unsupported claims and lost qualifications remain integrity defects. This
utility is not PIB's independent Fidelity reviewer or publication authority.

## Prepare without a provider call

Supply the original captured Composer HTTP request body and the parsed
`QualifiedBriefContent` output. The request must include its original `input` string
and `text.format.schema`. Preparation does not change either artifact, read an API
key or use the network. It rejects remote schema references.

```powershell
python scripts/brief_composer_evaluation/evaluate.py `
  --composer-request C:/private-study/original-request.json `
  --brief C:/private-study/brief.json `
  --output-dir C:/private-study/review-1
```

Output must be **outside every Git checkout**. No private corpus, profiles,
requests, responses, pricing approvals or financial ledgers are included here.
Optional `--historical-rights <file.json>` accepts the study's list of historical
rights records (observation reference, display permission, expiry, attribution and
license URL). Absence of that evidence is not permission; current product
publication authorization remains `NOT_EXERCISED`.

## One explicitly approved paid evaluation

AGENTS.md requires fresh applicable approval and a finite cost ceiling. Earlier
study approvals and its stopped state do not authorize running this utility. After
approval, set your own `OPENAI_API_KEY` through your authorized credential source,
then add these arguments to the preparation command:

```text
--execute --approval-ref <owner-approval-reference> --max-cost-usd <ceiling>
--pricing C:/private-study/approved-pricing.json
```

The pricing JSON must supply `model`, `as_of`, `source_url`, and decimal
`input_per_million`, `cached_input_per_million`, `output_per_million` rates in USD.
The operator must verify the dated prices; the utility does not discover them or
silently assume the November study rates remain current. Reservation conservatively
uses serialized request bytes plus overhead as input tokens and the entire output
allowance, without a cache discount. This is an admission estimate, not a provider
billing guarantee.

There is at most **one provider call per output directory**, no automatic retries,
no alternate endpoint and no automatic reserve release. Admission precedes dispatch.
Requests, receipts, usage, price provenance, failures, raw responses and assessment
validation are retained privately. An interrupted call without a usage receipt keeps
its entire reservation unresolved. A stale operator lock requires operator review;
do not delete ledgers, reuse the directory or create replacement calls to hide a
possibly charged operation. Prepared requests can be explicitly executed later in
the same directory only if the request bytes still match and no admission exists.

## Comparing candidates

Keep Composer input, schema and model settings fixed. Version the writing
instructions separately. Use the same evaluator version/settings for unchanged
baseline and candidate; do not interpret a rubric change as a Composer improvement.
For confirmation, request two independent reviews into separate explicitly approved
directories, keeping both. Preserve every case in the declared denominator; retain
the lower score per metric and do not average away a failed or unassessable core
integrity gate. An unresolved evaluator disagreement is not a fabricated acceptance.
Report privacy/source-rights and publication authorization separately.

Frozen official Development, Validation and sealed Holdout policies still apply.
Reusing inspected cases is not fresh Validation or population-wide acceptance.
Synthetic transport tests prove accounting and control paths, not semantic quality.
