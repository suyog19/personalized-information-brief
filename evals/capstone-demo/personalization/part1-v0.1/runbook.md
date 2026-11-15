# Part 1 baseline execution

**Preparation only; do not execute Stage A under the package-authoring approval.**
Use [scenarios.json](scenarios.json), [rubric.md](rubric.md) and
[report-template.md](report-template.md). Commands below are existing commands at
`f39fc8e`; setup and final-source selection require re-verification after #194.
Use Python 3.11 (`python` below means the activated 3.11 environment; Windows may
use `py -3.11`). Host offline PIB commands/tests require the existing development
dependencies and this checkout's `src` on PYTHONPATH; startup itself uses containers.

## 1 Freeze authority and source opportunity

Before any live journey, obtain explicit Stage A scope and inclusive cost ceiling,
name an independent assessor, and accept the scenario/rubric versions. Record
separate decisions before B and C; do not chain stages. The proposed Stage A
USD12 allowance is not authorization. A failed smoke stops progression.

Wait for #194's reviewed complete release. In a new developer clone, check the
approved execution revision and cleanliness with `git rev-parse HEAD` and
`git status --short`. Compare Research/Composer/prompt/contract changes since
`f39fc8e`; re-inspect material differences. Retain the package commit separately
from the application execution commit. Never work inside another managed demo or
the #194 checkout. Clone commands for a new, nonexisting destination are:

```powershell
git -c core.longpaths=true clone --branch main https://github.com/suyog19/personalized-information-brief.git ../pib-188-stage-a
Set-Location ../pib-188-stage-a
git checkout --detach <approved-full-execution-commit>
git status --short
git rev-parse HEAD
```

Replace the explicit commit placeholder before execution. Record repository
remote, application/package SHAs, manifest/rubric file hashes, approval, expiry and
assessor in a new private freeze record. Store records below ignored
`local-dev-private/issue188/<study-id>/`; do not overwrite prior records.

Take R from #194's completed ingestion manifest. In PowerShell, with this clone's
development environment activated:

```powershell
$env:PYTHONPATH = 'src'
$t0Release = (Get-Content evals/capstone-demo/t0/ingestion-manifest.json -Raw | ConvertFrom-Json).release_sha256
python scripts/pib_snapshot.py --root evals/capstone-demo/t0 validate --release $t0Release
@'
import json, sys
from pathlib import Path
from pib.snapshots import SnapshotLibrary
root = Path('evals/capstone-demo/t0')
m = json.loads((root / 'ingestion-manifest.json').read_text(encoding='utf-8'))
expected = {f'PY-{i:02}' for i in range(1, 7)} | {f'CR-{i:02}' for i in range(1, 7)}
expected |= {'AI-01', 'AI-02', 'AI-03', 'AI-04', 'AI-05', 'AI-07'}
assert m['complete'] is True and m['admitted_count'] == m['target_count'] == 18
assert len(m['records']) == 18 and {r['id'] for r in m['records']} == expected
assert all(r['status'] == 'PASS' for r in m['records'])
library = SnapshotLibrary(root, sys.argv[1])
library.validate()
assert len(library.release.documents) == 18
assert {d.version_id for d in library.release.documents} == {r['version_id'] for r in m['records']}
assert all(d.kind == 'authorized_excerpt' for d in library.release.documents)
print('Complete release bytes and membership verified:', library.digest)
'@ | python - $t0Release
```

This verifies existing canonical release hashing, asset bytes, expiry and membership;
it does not independently approve licences or installed permissions. **The ingestion
manifest field names above and final reproduction command are pending #194
verification.** If its format changes, use its reviewed verifier and document the
equivalent checks; do not guess fields or waive the 18-record check. The current
`python -m scripts.verify_snapshot_t0` is historical-cutoff-specific and must not
be presented as the final verifier before #194 updates it.

Pin R, exact membership/asset hashes, chronology and #194 rights/acceptance references
in the private freeze. Preserve both the release identity and release-file SHA256;
they are different hashes. Do not overwrite historical releases, activate a release
manually, or add sources/rubrics to the serving library. All arms/stages use R.

## 2 Prepare a fresh Academic Demo

Git, Python 3.11 and a running Docker Linux engine with Compose v2 are prerequisites.
Ports below are example first-install assignments; check they are unused without
stopping other services. Each `clean_history_group` requires a separate fresh clone
and installation. Within one group, every listed owner receives only its first
task. Do not reuse Stage A owners for B's replication or C's changed intents.

**Pending #194:** verify that default fresh setup selects R and prepares its replay
rights. This command uses only current supported options, but is not a complete-T0
setup command on inspected `main` (whose default is Cedar):

```powershell
python dev.py up --demo --providers simulated --demo-budget-usd 12 --web-port 15188 --api-port 18188
python dev.py status
python dev.py knowledge-preflight
```

Run it only after #194 confirms the final default/selection. If #194 requires an
explicit selection, copy its documented supported option/value and record the
actual command in the freeze. Do not use today's `t0-v1` partial release, invent
`t0-v2`, or hand-edit installation authority. Startup under simulation is unpaid;
AI capabilities are unavailable, not successful substitutes for the live smoke.

The initializer owns funding/source defaults. Verify the installed source digest
and membership through its retained readiness information and the first run's
source binding, not just the repository's active file. Stop if installed selection
cannot be verified. Source-policy/witness/restore failures require existing operator
recovery; no manual grants, store replacement or automatic repair.

## 3 Seed and verify reviewed users

From the current new installation checkout, after startup:

```powershell
python scripts/demo_users.py seed
python scripts/demo_users.py seed --cohort user2-off
python scripts/demo_users.py seed --cohort user2-on
python scripts/demo_users.py verify
python scripts/demo_users.py verify --cohort user2-off
python scripts/demo_users.py verify --cohort user2-on
```

Keep the ten primary profiles and all 45 statements exact. Optional cohorts copy
the existing user-2 knowledge under separate owner identities; use no maintenance
variant in this packet. Preserve fixture digest, import receipts, incarnation,
generation, controls revision and consumption outcome. Verify OFF=DISABLED/no
narratives and ON=AVAILABLE/eligible narratives; later confirm actual model inputs.
The fixture verification task is not proof of Research task consumption.

Before each owner's first request, verify empty saved needs/research/briefs,
conversation/feedback history and no active/unsettled owner work through authorized
views. Record the initial state. Do not create a test intent to check readiness.
No `reset --seed`, `reset-data`, deletion or ledger reset is part of this runbook.
Fixture reset is not clean-history isolation.

## 4 Verify flags, provider and financial preflight

Inspect Administration and Knowledge without changing a running installation.
For a newly approved study installation, defaults/imports should already yield:

| Setting | Required |
| --- | --- |
| Personalized Research availability and Brief Composition | ON |
| Personalization consent | Manifest value for the signed-in owner |
| Learning | OFF for every owner and conversation |
| Attention, World Knowledge, Feedback Adaptation, recurring monitoring | OFF |
| Source mode | Snapshot Library, R |
| External discovery configuration | DISABLED; local snapshot metadata search available |

Record actual settings/version, programme/expiry and optional capability pins.
Availability flags alone confer no consent, source rights or funding. If settings
differ, HOLD for a specific authorized correction; do not silently repair them.
Retain the normal Reference/quote, privacy and publication checks.

After paid approval, add the developer's own funded key through Administration →
LLM Providers. Record enabled provider/model (`openai` / `gpt-6-sol` on inspected
main), configured tariff and current official price verification without model
probing. Key storage makes no model call. Never export credentials or bearer
headers. Use the existing live-provider launcher mode only after preflight:

```powershell
python dev.py up --demo --providers live
python dev.py status
python dev.py knowledge-preflight
```

Verify valid programme/composition/personalization bindings, unexpired restore and
source authority, sufficient per-run and shared reservation headroom, no unresolved
charges and the approved aggregate ceiling across installations. The shared ledger
includes privacy and model calls; the Research ledger overlaps it. Do not sum them
as independent spend. Admin's displayed provider budget alone is not the spending
authority. Stage A's initial USD12 uses the existing first-setup option; do not
change retained budgets or extend expiry. Stage B/C require separately allocated
fresh-install budgets within their new approval, never automatic replenishment.

At inspected main, Research bounds are 40 steps/30 model calls/six tools/2M tokens/
USD4 per run, one technical attempt, 180-second operation timeout; tools have four
initial plus two recovery slots. Role output/context bounds also apply. Composer
can make two bounded composition/Fidelity attempts. ON-arm privacy adds provider
calls and may block recovery. Shared demo max_calls is 1,000, not a study target.
Before another run, reconcile actual plus unresolved exposure and reserve enough
for the full pending run; stop if the remaining approved ceiling is insufficient.

## 5 Execute exactly the selected stage

1. Verify DEV execution-original capture is enabled in Administration → execution
   traces. If missing/disabled, HOLD before paid work. Sign in as the first scenario
   owner; use localhost throwaway identities only. No copied sessions or keys.
2. Copy **only** the exact selected manifest intent string into the ordinary request
   box. Complete genuine clarification, preserving every question/reply, then save
   through normal canonical admission. Never submit cohort/rubric labels or dictate
   a canonical payload. Do not opt into learning or monitoring.
3. Form and save both arms' intents before launching either Research run, then
   compare accepted need, time/scope/source requirements and original dialogue
   across the matched pair. Material mismatch means invalid
   matching and HOLD, not manual canonical repair. Clarification cost remains spent.
4. Choose Snapshot Library in Research and launch once. Verify the resulting
   `source_binding.mode=SNAPSHOT` and `release_sha256=R`. Observe actual queries,
   candidates and inspected sources. Search candidates are not evidence. All
   observations must carry R and the pinned asset/version provenance; no live fallback.
5. Allow normal independent Research review, eligible composition and independent
   Fidelity. Read the final brief from its ordinary list/detail view after terminal
   completion. Verify durable brief identity/content/sources; an internal Composer
   `PUBLISHED` or research eligibility flag is not final-readback success.
6. Capture receipts before moving to the second arm, which still has no prior task.
   Stage A contains only A-01/A-02. A B entry decision later creates new history
   groups; execute B-01/B-02 in reversed order, then B-03..05. C is independently
   frozen Validation and can be capped below eleven cases only by a recorded,
   pre-result scope decision; report omitted cases as NOT_RUN.

## 6 Capture and assess

Use the private inventory in the report template. In Workbench retain actual
intent, research, evidence, events and evaluations, including failures. Through
Administration's execution explorer select the exact owner/need/journey and save
request/response originals with the existing Download controls, byte counts and
SHA256. Do not call a clipped preview a complete original or export a browser HAR
containing bearer headers. Trace capture adds no model calls.

Supported read surfaces are implemented in
[product_api.py](../../../../src/pib/api/product_api.py):
`GET /api/v1/admin/llm-traces/settings`, trace index/artifact reads,
`GET /api/v1/tracking/<id>/workbench?run_id=<run>` (current quoted If-Match token),
and `GET /api/v1/tracking/<id>/briefs/<brief>` plus `/sources`. Use the existing UI's
authenticated reads; there is no new export CLI here. Save only authorized response
bodies through these views/browser response inspection, not request headers.
Do not guess unsupported query filters or extract private tables with SQL.

Confirm memory is absent from **all** OFF-arm provider requests and only permitted
ON-owner task context is supplied. Inspection of the authentic request is stronger
than a seed receipt. Retain authorized context references/generation/fingerprints
privately; keep prose out of the public report. Private research checkpoint/access
fences and source-dependent revocation remain active.

Apply the rubric independently. Reuse research export/source audit contracts when
their required fields are actually available; the existing historical live-study
runner is not this study's launcher. Missing exports/trace originals are gaps, not
permission to fabricate or replay. No automatic paid assessor is part of the plan.

For an independently completed Research pair, the existing offline measurement
function can validate separately prepared contract records (replace the three
explicit arguments with actual private files and the real review reference):

```powershell
@'
import json, sys
from pathlib import Path
from pib.evaluation.personalization_benefit import BenefitPair, BenefitJudgment, measure
pair = BenefitPair.model_validate_json(Path(sys.argv[1]).read_text(encoding='utf-8'))
judgment = BenefitJudgment.model_validate_json(Path(sys.argv[2]).read_text(encoding='utf-8'))
print(json.dumps(measure(pair, judgment, sys.argv[3]).model_dump(mode='json'), indent=2))
'@ | python - <private-pair.json> <private-judgment.json> <actual-review-reference>
```

This makes no model call. It checks attribution and trusted matching/calibration
attestations, not their semantic truth. Preserve both raw comparative outcome and
measurement/benefit dispositions; an uncalibrated record cannot establish PASS.

## 7 Failure, retention and stage handoff

Preserve failures by scenario/run/operation and financial status. Stop on unknown
charge, privacy/authority/source denial, corrupted release, material intent mismatch
or exhausted allowance; never redispatch with a new identity to evade the failure.
Polling/readback may continue within normal authorization. An ordinary documented
resume may reuse the same durable operation only after confirming authorization
and charge state; do not use Research again as a clean repetition.

Qualified, withheld, failed and unassessable outputs all belong in the stage report.
Keep internal Research and Fidelity objections independent. Compare actual costs
and latency including unsuccessful paths. Do not claim a prompt failure when the
cause is retrieval opportunity, limits, privacy/recovery admission or display.

Trace lifetime is at most 30 days and may be shorter under source rights, deletion,
consent or restore fences. Record each artifact's actual retention deadline and
purge downloaded copies under the same obligations; do not revoke consent just to
test it in the retained paid study. Reuse existing isolated lifecycle tests for
those control paths, separately labeled deterministic evidence. Missing expired
originals stay missing. No protected narratives belong in committed reports.

Stop only this study installation with `python dev.py down`; it preserves stores.
Keep metadata, locks, matching volumes, witness, credentials and ledgers together.
No volume deletion or physical erasure claim is part of cleanup. Publish only the
sanitized report after review. A records the B decision; B records any improvement
proposal and the separate C decision. No stage transition, merge or deployment is
automatic.

## Offline package verification

From a Python 3.11 developer environment at the package revision:

```powershell
python -m pytest tests/unit/test_capstone_personalization_package.py -q -p no:cacheprovider
python -m ruff check tests/unit/test_capstone_personalization_package.py
python -m ruff format --check tests/unit/test_capstone_personalization_package.py
git diff --check
```

These checks never launch Docker, create an installation, call a provider or inspect
Holdout. Do not run historical paid study scripts as validation.
