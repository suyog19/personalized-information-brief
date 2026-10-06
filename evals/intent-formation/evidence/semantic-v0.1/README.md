# First real provider and semantic observations

Executed on 2026-10-06 UTC using OpenAI `gpt-6-sol`, SDK 2.54.0 and Pydantic
2.13.5. API keys, protected user data and hidden reasoning are absent. Inputs were
generic acceptance fixtures or synthetic Development corpus scenarios.

## Provider schema acceptance

| Exact snapshot directory | Schema version | FormationResponse | FidelityReview |
| --- | --- | --- | --- |
| `raw-schema-attempt/` | semantic-v0.1 | REJECTED | REJECTED |
| `explicit-object-attempt/` | semantic-v0.1.1 | REJECTED | ACCEPTED |
| `accepted-schemas/` | semantic-v0.1.2 | ACCEPTED | ACCEPTED |

Each directory contains the exact submitted Pydantic-produced schemas and raw
bounded JSONL metadata. Earlier diagnostic files preserve sanitized schema-only
provider errors/request IDs from diagnostic requests after the initial rejection.
The provider first required every object property in `required`; after that
change, formation was rejected for `oneOf`. The final generator explicitly
requires keys and emits disjoint tagged branches as `anyOf`. Optional meaning
remains representable as null/empty; semantic validators were not relaxed.
See the [official structured-output contract](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses).

Final SHA-256 hashes (canonical sorted JSON with compact separators):

- `pib.agents.intent_formation.semantic_models.FormationResponse`:
  `cfff5f3c1c12349fe0bb2e386fab078ff88c50292fbcd76a09321bd36f8d2224`
- `pib.agents.intent_formation.models.FidelityReview`:
  `47c5171b577ba537473cfd3d696fce25152592a49337c26696092bb6f431e3b3`

Both final real calls returned locally valid data. That proves acceptance of those
schemas by this configured provider/model on this date, not semantic correctness
or future model compatibility. Nested types are exercised within FormationResponse;
IntentProposal is constructed deterministically and is not submitted to the provider.

## Development smoke observations

`development-smoke.jsonl` preserves each typed Agent step, all raw structured
model responses, response IDs, tokens, latency and semantic events. There were
ten scenarios, eighteen semantic API calls, seven proposals and three questions;
no technical/control errors occurred. Prompts remained formation-v0.1 and
fidelity-v0.1 throughout. No expected outputs were passed to the Agent.

| Development ID | Coverage | Observed action |
| --- | --- | --- |
| IF-DEV-001 | Clear one-shot | PROPOSE_INTENT |
| IF-DEV-002 | Broad recurring | PROPOSE_INTENT |
| IF-DEV-003 | Ambiguous entity | REQUEST_USER_INPUT |
| IF-DEV-004 | Context-assisted location clarification | REQUEST_USER_INPUT |
| IF-DEV-005 | Explicit user scope over context | PROPOSE_INTENT |
| IF-DEV-006 | Polarity/exclusion | PROPOSE_INTENT |
| IF-DEV-007 | Source strength | REQUEST_USER_INPUT |
| IF-DEV-009 | Bounded monitoring | PROPOSE_INTENT |
| IF-DEV-020 | Correction of earlier cadence | PROPOSE_INTENT |
| IF-DEV-021 | Conflicting constraints | PROPOSE_INTENT |

Manual inspection observed preservation of broad recurring scope without invented
cadence, explicit location scope, required source inclusion versus allowed sellers,
and the monthly correction. Ambiguous locations remained unresolved.

Potential general failures remain deliberately unpatched:

- **Unnecessary clarification / downstream-field confusion:** 007 asks for pricing
  region despite the corpus permitting that uncertainty in a ready proposal.
- **Strength corruption:** 006 represents allowed negative results as REQUIRED
  inclusion. Polarity is retained, but the strength may have been increased.
- **Contradiction handling and critic false PASS:** 021 proposes both requirements
  with no apparent conflict surfaced, contrary to the corpus expectation. Its raw
  output also renders the rupee symbol as `???`, warranting fidelity investigation.
  A mocked HTTP test confirms Unicode is preserved by our adapter on the wire;
  that test does not explain the real model's output distortion.
- **Provenance/authority precision:** 004 combines current-user and context refs
  under CURRENT_USER location meaning; semantic attribution needs broader review.

These are unscored observations, not calibrated failure labels or an EvaluationResult.
No quality percentage is claimed. The set does not prove broad semantic quality,
real resume/cannot-resolve behavior or critic sensitivity; those controls have
deterministic tests and need later broad real evaluation. No Validation/Holdout
execution, Holdout inspection, corpus changes or scenario-specific fixes occurred.

## Attribution and reproduction

Runs occurred from an uncommitted implementation worktree based on
`60fc0b626ac07f3280b1564f94399e21039112b6`. Historical records' `git_commit` identifies
that base, not a commit containing the implementation. Exact schema snapshots and
hashes identify the exercised schemas. `source-manifest.json` hashes the source,
prompt and corpus files in this PR; later edits after execution were limited to
CLI error exit/provenance metadata, tests and documentation. Semantic Agent,
adapter, prompts and schemas match the recorded execution.

For fresh evidence, install `.[dev,openai]`, set `OPENAI_API_KEY` and
`PIB_MODEL=gpt-6-sol`, then use `python -m pib.evaluation check-schemas --output`
with a new directory and `python -m pib.evaluation run-agent --scenario` with
these IDs and a new `--output` JSONL path. Each record is flushed immediately.
The CLI never overwrites existing evidence, limits selections to ten DEV cases,
and returns an error for execution failures or rejected/unproven acceptance.
