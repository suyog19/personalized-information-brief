# Campaign reproduction and private evidence

**Campaign status: PARTIAL; all fourteen journeys terminal and paid execution ended.**
These instructions describe the frozen execution, blocked interfaces and local
evidence audit. They are not permission to repeat paid cases, replenish
allowances, release reservations or repair retained installations.

## Revision, isolation and source verification

Use Git, Python 3.11 and a running Docker Linux engine with Compose v2. Follow
[CONTRIBUTING](../../../CONTRIBUTING.md), the
[teammate setup guide](../../development/teammate-demo-setup.md) and
[Academic Demo design](../../architecture/academic-demo-mode-v0.1.md).
Keep all execution checkouts separate from the report branch and every existing
demo/DEV installation. From an existing repository, a new execution worktree can be
created at the approved commit:

```powershell
git worktree add --detach C:/path/to/new-campaign-checkout d57b8c2dd4b374de358e4658c133b856638b4d37
Set-Location C:/path/to/new-campaign-checkout
git rev-parse HEAD
git status --short
```

Select unused loopback ports and, when Docker's default pools are exhausted, a
verified unused private subnet through the supported launcher option. Never delete
another installation's network, state or volumes to free resources. Example fresh
initialization:

```powershell
py -3.11 dev.py up --demo --providers simulated --demo-snapshot-library t0-v2 --demo-budget-usd 40 --web-port 15216 --api-port 18216 --subnet 10.254.216.0/27
py -3.11 scripts/demo_users.py seed
py -3.11 scripts/demo_users.py verify
```

Ports/subnet above are examples, not permission to reuse an occupied assignment.
An interrupted protected initialization must be preserved, not reset or silently
repaired. The campaign retained its failed default-network-pool setup separately.
New installations use the existing initializer's single authoritative defaults.

With this checkout's Python 3.11 development dependencies, verify the repository
release through existing offline interfaces:

```powershell
python scripts/pib_snapshot.py --help
python scripts/pib_snapshot.py --root evals/capstone-demo/t0 validate --release f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9
python -m scripts.verify_snapshot_t0 --manifest ingestion-v2-manifest.json
```

Independently validate the actual installed `/demo/snapshots` release, exact
18-document membership and all asset hashes through `SnapshotLibrary`, and verify
the retained source policy/witness, expiry and programme authority. A release-file
byte hash is not the canonical release digest; initializer serialization can differ
while parsed release values match. Do not reacquire live sources or change the
frozen library. Setup, seeding, key storage and readiness make no provider calls.

Use the normal credential API/UI with an own authorized funded provider account;
never copy another installation's key store or session. The launcher does not
inherit arbitrary provider credentials. Confirm live selection, active model and
tariff, all financial headroom/unknown exposure, role capacities, capture, consent,
flags and exact Snapshot binding before any explicit paid dispatch:

```powershell
py -3.11 dev.py up --demo --providers live
```

Retained startup verifies authority and preserves settings. The initial internal
USD40 allowance is not externally funded credit and does not enforce the combined
USD40/450-attempt campaign ceiling across separate installations. The coordinator
must reconcile every installation and held obligation before each paid scope.

## Supported treatments and real execution

The ordinary UI/API performs Formation, canonical commitment, title-aware Research,
independent review, Composer/Fidelity, publication and owner readback. Keep authentic
clarification differences. Submit only the frozen case expression as model-visible
user input, with ordinary eligible knowledge retrieval. Do not submit the manifest,
rubric, scenario IDs, expected answers or treatment labels.

The stock Research HTTP route and launcher expose no legacy locator selector.
Generic comparisons use the existing pre-admission constructor contract:

```python
research_capability_snapshot(snapshot_locator_metadata=False)
```

The private instrument constructs `ResearchApplicationService` with that snapshot
and the unchanged normal demo dependencies before admission. Normal server/Dapr
execution then reads the new immutable pin. It does not modify stored operations,
request metadata, programme files or production defaults. It retains ordinary
authentication, source/witness, funding, privacy, capture and publication checks.

| Private instrument | SHA256 / attribution |
| --- | --- |
| Frozen campaign manifest | `b91cbca93c36b0399829c11ddbe5672cbe99ec59e9ab9d980ceeb06566fc2ea4` |
| Generic pre-admission instrument | `81c4afbb0a3ec3c3dea45aca0b0f84896e19186374adce287d4fa3a6aa2dede5` |
| Final isolated Composer harness v5 | `c0f3878cbcade5d53fbf65603d469313ff77daf0e67edd3deddbc0bfacd95118` |
| Composer harness freeze v5 | `805ccb3ecc1a38b4a4020b58220b90dec2da98983a94347f1dd53e6e2dd2a39e` |

Their private freeze/check-only records bind the source revision and installed
production-file hashes. Instrument checks are unpaid; explicit admission or
composition can invoke normal privacy/model calls and must be counted. The
superseded Composer instruments and review history are retained. No production
application or prompt was changed to obtain a treatment.

### Isolated Composer programme: blocked before dispatch

The planned actual `BriefComposer` constructor comparison was neutral v0.12 versus
neutral/guided v0.13, with fixed authorized approved Research and normal independent
Fidelity/accounting. It did not execute. The first selected case,
`K-AI-v012-neutral`, reached the existing `ResearchOperationGate` and was refused
`RESEARCH_ALREADY_PUBLISHED` before claim/provider dispatch. The inventory contains
eleven BLOCKED cases and one NOT_RUN irrelevant-reader control, zero compositions,
zero provider attempts and zero incremental provider exposure.

Read-only code/interface inspection confirmed no existing Academic Demo isolated
evaluation authority for already-published Research. The historical evaluator
requires real DEV IAM. The campaign did not remove the gate, invent new policy,
republish historical briefs, reuse another owner's guidance, or fabricate an
approved `BriefInput`. The ordinary gate remains mandatory even when model
constructors can represent the desired versions. The exact refusal and interface
evidence are indexed in `isolated-composer-inventory-v1.json` and
`isolated-composer-interface-audit-evidence-v1.json`.

The later read-only `retained-typed-v1/index-v2.json` contains seven actual derived
typed exports (A0, A1, C1, C2, P0, P2, V-PY-1), with matching approved-Research and stored composition
input fingerprints. Its explicit `recovered_original_provider_wire=false` and
`NOT_RECOVERED_BY_THIS_READER` labels matter: typed reconstruction verifies retained
input bindings, not original wire recovery or dispatch authority. No model call was
made to create these exports. Use authentic retained inputs only; null/missing
inputs stay unavailable.

## Evidence and accounting

The private handoff retains `manifest-v1.json` and its digest, an append-only
`campaign-ledger.jsonl`, installation readiness/identity receipts, case inputs and
accepted meanings, operation receipts, available original request/response bytes, inspections,
approved findings, qualification catalogs, Composer/Fidelity results, actual owner
readbacks, source/citation metadata, screenshot files and errors. Final artifact
digests and exact final references are linked in the [campaign report](README.md)
and the [Development](development-results.md)/[Validation](validation-results.md)
observations.

Use normal authorized diagnostic and readback APIs. Never persist login responses,
bearer headers or credential request bodies. Verify exported body hashes and byte
lengths, then reconcile actual operations against shared accounting. Equal request
and response counts alone do not establish that every operation was captured.
Preserve initial incomplete exports alongside any later genuine recovery. Never
reconstruct a missing original from a later summary or erase a contradictory index.

The owner's later diagnostic-only waiver permits continued testing with explicitly
limited audit evidence. It does not relax source rights, privacy, independent
publication authority, financial refusals or hard cost/request limits. A2's ordinary
retry refusal and unresolved reservation remain retained; no financial reset,
manual reserve release or replacement settlement is part of this reproduction.

Count actual attempts across every role and technical retry. Join overlapping
shared/Research charges by exact operation/fingerprint identity, without adding the
same cost twice. Carry unmatched and unresolved obligations conservatively. Report
tariff-based settlements separately from provider invoice-level billed amounts
where the latter are unavailable. Never infer a clean programme solely from an
index that inventories only existing Runtime operation rows.

### Local-only audit and report extraction

The private campaign instruments read existing files only. They do not invoke the
API, database, provider, or Holdout. Use the approved checkout's Python 3.11
environment and `PYTHONPATH=src`. Create a **new** output file/directory for each
run; the instruments refuse to overwrite an earlier audit. The final local-only
extraction used the retained instruments and all-installation snapshot as follows.
These outputs now exist; any later verification must select new version names:

```powershell
$env:PYTHONPATH = 'src'
$campaignRoot = 'C:/Users/ADMIN/pib-campaigns/integrated-20261116-d57b8c2'
.venv-ci/Scripts/python.exe "$campaignRoot/audit_archives.py" --output "$campaignRoot/archive-audit-final-v1.json"
.venv-ci/Scripts/python.exe "$campaignRoot/research_facts.py" --partition all --output-dir "$campaignRoot/research-facts-final-v1"
.venv-ci/Scripts/python.exe "$campaignRoot/export_operations.py" --snapshot "$campaignRoot/final-all-installations-v1.json" --facts "$campaignRoot/research-facts-final-v1/summary.json" --output-dir "$campaignRoot/operation-export-final-v1"
```

`final-all-installations-v1.json` is the actual retained normal read-only snapshot,
not an authored replacement ledger.
Consult the instruments' existing `--help` for exact retained inputs. These commands
must not be used to recover missing bodies by fabrication or to trigger a semantic
rerun.

The archive audit verifies SHA256 and byte length before decoding, deduplicates
events across initial/additional exports, and binds actual request operation refs
through the application fingerprint function to shared operation hashes. Global
capture-failure counters remain separate from per-case completeness. Retained
verified originals take precedence over a later index gap; current policy-withheld
flags remain explicit. All missing operation refs and body sides remain listed.

Research facts extract exact canonical semantic payloads and approved Research
only where actual retained requests support them. Original expression, saved need
projection and normal API outcome/briefing remain distinct evidence classes. An API
projection is not the full canonical payload, BriefInput, source window or original
review. Missing values are UNKNOWN/null, with no authored substitute.

The operation exporter joins exact operation hashes, treats shared accounting as
authoritative for receipted attempts, and enriches model/tariff/tokens, durations,
errors/retries and gate dispositions only where records exist. Unknown fields stay
UNKNOWN/null. Research obligations overlapping shared settlements are deduplicated;
the unmatched A2 review hold remains distinct. A possible unreceipted attempt is
reported separately from actual receipted attempts. Provider invoice-level billed
amounts remain unavailable. The final snapshot covers all four installations at
the same selected shared-call counts, with no active Runtime runs or unsettled
shared rows. It still carries the distinct USD0.208014 A2 Research hold; this is not
financial closure or zero unknown liability. Final receipted attempts are 240
(conservative possible upper bound 241) and exposure USD5.679054, leaving
USD34.320946 and at least 209 request slots under the owner's ceilings. An older
obligation snapshot cannot certify a newer execution state.

Keep all originals and protected exports outside Git under the private campaign
root, using existing retention, consent and expiry limits. Git contains sanitized
evaluation documentation, reproducibility guidance and permitted evidence metadata
only. A separate reviewer receives opaque authentic content packets; allocation,
cost and timing remain masked until content judgment is locked. No fabricated
calibration or executor-authored acceptance substitutes for independent assessment.

## UI evidence and verification limits

Separate these evidence classes in the final index:

- Existing scripted unit/browser controls: control-path evidence only.
- Identical-byte replay through actual prior/current article components: authentic
  published content, with exact input hash, but not the full live application.
- Genuine live owner navigation/readback and screenshots: normal localhost app,
  without mocked responses or additional generation calls.

Both article replay and full previous-frontend observation use prior UI revision `8b88e9f9d788c40f333d8a61fc2f61b7af9716bb`
and current execution revision `d57b8c2dd4b374de358e4658c133b856638b4d37`.
A1's actual readback hash is
`e8454c94b08ef99ee958b0eee724dbd8ce70ef6a739de3cbbcb338ee164e5c34`.
Preserve the first anomalous mobile screenshot and its separately labeled unchanged
technical recapture. The genuine previous full frontend was extracted unchanged
from Git, served temporarily through its unchanged supported proxy configuration
against the existing current backend, then stopped. It is a current-backend
presentation comparison, not a historical run. Current and previous full-App live
capture receipts verify the exact same publication-response bytes. Browser guards
allowed local GET/HEAD and normal login/logout only, without response mocks or
copied sessions. Initial current-App timing failures and the later unchanged
technical retry are both retained. Neither browser assertions nor screenshots alone prove semantic
comprehension. Windows host, Docker Linux, CSS viewport, real mobile hardware and
macOS evidence must be reported separately.

The campaign does not claim a fresh remote clone, full integration/FULL sweep,
real mobile hardware, macOS acceptance, screen-reader audit or independent human
semantic acceptance from these focused checks. Existing unpaid controls and UI
receipts are indexed in the campaign report. All six Validation results and final
accounting are retained; independent content judgments remain pending. Final packet
and derived typed-export indexes accompany the private handoff separately from the
original-wire audit. Recommendations in the report are future work, not application changes
made during this campaign.

## Serial continuation attribution

The remaining three Validation cases used the existing normal runner in declared
order after V-PY-1 settled. `finish_validation.py`, SHA256
`d0d066ee38926119f2d91c7c9e621f6575d193b8c5568148f04691c53d737457`,
automated stage transitions, retained saved meanings, refused submitted-case
reruns and delegated all financial/source/consent gates to the existing runner.
No application, prompt, ranking, source or Composer behavior changed.

The frozen tariff can be checked against the
[provider model documentation](https://developers.openai.com/api/docs/models/gpt-6-sol);
provider invoices remain unavailable, so the report distinguishes tariff-accounted
usage and held exposure from externally billed settlement.
