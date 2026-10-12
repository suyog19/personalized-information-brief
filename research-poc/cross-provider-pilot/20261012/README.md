# Isolated PII research-intelligence pilot

Start with [actual results](REPORT.md). Synthesis [PR #71](https://github.com/suyog19/personalized-information-brief/pull/71) remains the reference; this directory does not modify its documents or original Atlas evidence.

## Read-only validation

From this directory, Python 3.11+; standard library only:

```powershell
python -m unittest -v test_pilot
python verify.py
python pilot.py budget
```

`verify.py` reads the committed ledger snapshot and evidence. `budget` reads the
persistent local shared ledger at `%LOCALAPPDATA%/PII-Research-Budgets/cross-provider-pilot-20261012/ledger.jsonl`.
Tests use temporary, explicitly synthetic records and never dispatch.

## Frozen live execution, already completed

Original exact commands: `python pilot.py execute --case SF-01 --arm C`, then A,
then B, followed by `python repair.py`. **Do not rerun paid requests.** All run IDs
already exist; immutable run directories and shared operation IDs deny replay.
An ambiguous response leaves its hold and fences all subsequent paid dispatch.
Only SF-01 is admitted; the other five frozen intents are not executable cases.

The default CLI has no reset, top-up, arbitrary endpoint or managed-job command.
`prepare.py` was used once before execution; exclusive-create artifacts prevent
overwriting frozen configuration. `configuration.json` pins exact original inputs;
`repair-configuration.json` pins the separately registered evidence-gap diagnostic.
Research skill and evaluator are plain guidance files, not a new skill framework.

## Evidence boundaries

`evidence/<run>/result.json` contains actual choices/proposal/evaluator verdict,
separate from the operator audit in `source-claim-verification.json`. The evaluator
wrongly approved A/C; do not report all four results as verified successes.
Provider request/response/manifest/readable bundles are actual permitted projections,
not synthetic fixtures. Their raw wire hashes are distinct from file integrity hashes.
PostgreSQL original-source observations are licensed; see `POSTGRESQL-LICENSE.txt`.
Provider snippets and raw model source-input content are not retained.

No production imports, service deployment, new dependencies, historical credit
reuse or original dossier mutations. No holdout corpus was inspected. These
unit tests establish controls; they are not semantic-quality evidence.
