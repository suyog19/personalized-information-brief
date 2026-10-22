# PR #112: targeted CI failure diagnosis

Date: 2026-10-22. Branch: `feat/admin-operator-provider-controls`.
Investigated revision: `ceb15bafdb2816757f4093a5a27a147569453444`.
Hosted failure: [Foundation 39796550818](https://github.com/suyog19/personalized-information-brief/actions/runs/39796550818).
The targeted investigation below preceded the separately approved publication
and final security verification recorded at the end of this report.

## Finding and limits

Both failure classes were deterministically reproduced at the original exact test
nodes by issuing valid opaque references containing a Luhn-valid digit run. Both
pass with the same collision probes after correction. Three fresh-state ordinary
attempts of each original node passed before correction. These are intermittent
reference-content failures, not demonstrated ordering or Dapr-readiness failures.

The original hosted completion/model payloads were not retained in the available
failure artifact. Consequently, the particular random references generated in CI
cannot be recovered or attributed with certainty. The controlled reproductions
establish the precise gates and a production failure class producing each hosted
symptom; they are not claims of recovering the hosted payloads.

## Isolated execution and commands

Actual versions: Python **3.11.17**, PostgreSQL **17.11**, Dapr **1.18.4**.
The ignored exact-node runner is `.local/pr112-targeted/harness.py`; its source,
temporary probes, manifests, source hashes, JUnit, service logs and test output
are preserved with the evidence. It does not invoke `test-local-dev.ps1`.

Each fresh attempt created an internal Docker network, PostgreSQL with tmpfs data,
separate Dapr state database, placement, scheduler, sidecar and Python runner. No
DEV volume, host database port, AWS credentials or regular DEV database was used.
The runner applied the existing migrations to `pib_runtime_tests`. As in CI, the
setup DSN uses the disposable PostgreSQL administrator; the authenticated,
restricted `pii_app` fixture and `pii_migrator NOLOGIN` negative-test role were
created with the same role attributes as `start_runtime_tests.sh`. No production
authentication, grants or privilege assertions were changed.

The original nodes were executed as:

```bash
python -m pytest 'tests/integration/test_conversation_feedback.py::test_explicit_conversation_feedback_reuses_c5_and_off_on_never_relearns[True-True]' -vv --tb=short -x --junitxml=/evidence/test.xml --basetemp=/tmp/test
python -m pytest 'tests/runtime/test_res_module_workflow.py::test_skill_and_complementary_provider_selection_survive_durable_review[unsupported-certainty]' -vv --tb=short -x --junitxml=/evidence/test.xml --basetemp=/tmp/test
```

Host entry points for fresh ordinary runs, from this feature worktree:

```powershell
.venv/Scripts/python.exe .local/pr112-targeted/harness.py A
.venv/Scripts/python.exe .local/pr112-targeted/harness.py B
```

Controlled runs use the same exact nodes and assertions. Only their source snapshot
receives `sitecustomize.py`; Docker exec sets `PIB_TARGETED_DIAGNOSTICS=1`,
`PIB_TARGETED_COLLISION=A` or `B`, and `PYTHONPATH=/workspace:/workspace/src`.
The probe substitutes a valid-format collision-bearing generated reference while
retaining a unique hash suffix. It neither changes prose nor supplies an expected
answer. The permanent tests cover the generic class rather than particular IDs.

The B fixture retains its existing synthetic model, search and inspection
transports. A uses its existing synthetic provider and `UNPAID_FIXTURE` ledger.
There were no paid model/search calls, hosted runs, pushes or merges.

## A: conversation feedback

Before correction, the first failing gate was
`KnowledgeLearningExecution._learner`'s feedback `screen`, originally
`knowledge_execution.py:409`. It scanned the raw serialized `LearningResponse`.
The content-free TEST diagnostics identified:

```text
changes[0].proposed_narratives[0].evidence_refs[0] -> LUHN_CARD_CANDIDATE
changes[0].supporting_evidence_refs[0]             -> LUHN_CARD_CANDIDATE
```

These are exact admitted `feedback-learning:<sha256>` references copied by the
synthetic learner. The technical detector's digit boundaries permit a 13-19 digit
Luhn-valid substring within a hexadecimal identifier. This is a structural-data
false positive, not private feedback or a payment value.

The output screen raises `KnowledgeDenied`. It propagates through the guarded
model and independent learner to `KnowledgeLearningExecution._step`, whose
existing catch writes the learning-evidence outcome `DENIED` and completes the
Runtime operation. Thus Runtime `COMPLETED` is consistent with a denied learning
outcome; it never establishes a committed knowledge batch.

On the final `reconcile`, `FeedbackLearning.consider/_consider` successfully loads
the source and reads that persisted outcome. Diagnostic state:

```json
{"status":"DENIED","has_operation_ref":true,"terminal_batch_status":null,"evidence_outcome":"DENIED","source_available":true,"expected_generation":1}
```

Therefore `apply_effect_plan` received an explicit terminal `DENIED` with an
operation reference. Its own `except KnowledgeDenied` branch was not responsible
for this final result. There was no committed learning batch; the evidence receipt
was terminally denied. Source authorization, captured learning eligibility,
generation checks, retained context, conversation sponsorship and financial
admission had admitted execution through the output screen. No earlier guard
produced the initial failure. The unchanged test later verifies off/on generation
fencing, no relearning, and settled-sponsor rejection; its intentional later
denials must not be confused with the failing initial learning operation.

Classification: **production structural privacy-screen defect**, intermittent
because software-generated hashes vary. It is not a broken synthetic success
expectation and is not corrected by converting legitimate denials into success.

Correction: `learning_output_privacy_text` uses the existing `TaskPrivacyBuilder`
to alias only complete recognized references resolved from the revalidated learning signal in a
privacy-only view. Affected narrative identity requires the current exact version;
draft dependencies require an admitted affected narrative. Review fingerprints
require equality to the software request's fingerprint. Unknown references,
prose, applicability and objection text remain scanned. Literal cards and
credential assignments remain forbidden even in an otherwise bound slot.

Both existing learning output gates use this helper because they shared the same
defective raw-JSON scan. Existing semantic `permit_narrative`, grounding,
independent review, financial/sponsor/consent checks and commit authority remain
in place. Original model outputs and durable receipts are unchanged by projection.

## B: research privacy

The exact source-reference collision reproduced
`RESEARCH_COMPLETION_PRIVACY_DENIED` in `PostgresResearchSessions.finish`
after inspection and independent evaluation. The content-free diagnostics located:

```text
proposal.assessments[0].competing_observation_refs[0] -> LUHN_CARD_CANDIDATE
proposal.assessments[1].competing_observation_refs[0] -> LUHN_CARD_CANDIDATE
```

`EvidenceAssessment.competing_observation_refs` is structured reference metadata.
The synthetic unsupported-certainty scenario retains the competing source for
each assessment. The research privacy guard recognized ordinary observation
references but omitted this field, so it scanned the generated `source:<sha256>`
references as prose. The independent-review structure was not the triggering
field in this reproduction. The synthetic conflicting source statements do not
contain payment or credential data.

Classification: **production structural privacy-screen defect exposed by the
synthetic scenario**, not a legitimate privacy disclosure or evidence defect.

Correction: only the `competing_observation_refs` field recognizes complete
generated `obs_<32 lowercase hex>` or `source:<64 lowercase hex>` values. No
generic detector rule changes. Malformed references, prefix/suffix prose, URLs,
literal cards and credentials remain scanned. Completion privacy validation still
executes before persistence. The original scenario still asserts `WITHHELD`,
`outcome is None`, `briefing is None`, foreign-owner denial and replay stability.
Unsupported certainty is never published as established fact.

One earlier exploratory probe targeted the HTTP adapter's observation constructor;
that run passed because this fixture uses the existing synthetic constructor. It
is retained as an ineffective probe, not evidence of successful collision handling.
The subsequent source-constructor probe produced the failure above.

## Results

Times below are pytest process wall seconds, excluding infrastructure creation.
Tracing and concurrent isolated runs add overhead. Every collected integration or
runtime case had **zero skips**. Individual testcase times are in `attempts.json`
and the original JUnit reports.

| Attempt | A | B |
| --- | --- | --- |
| Ordinary fresh state 1, before fix | PASS 23.375 s | PASS 19.500 s |
| Ordinary fresh state 2, before fix | PASS 29.657 s | PASS 22.734 s |
| Fresh state 3, diagnostics, no injected collision | PASS 39.750 s | PASS 32.516 s |
| Controlled collision, before fix | FAIL 28.469 s, exact `DENIED` assertion | FAIL 20.640 s, exact completion privacy error |
| Additional before-fix terminal-state probe | FAIL 40.250 s, evidence outcome `DENIED` | Not needed |
| Controlled collision, fresh state, after fix 1 | PASS 37.703 s | PASS 24.734 s |
| Controlled collision, fresh state, after fix 2 | PASS 48.375 s | PASS 33.407 s |
| Neighbor ordering set ending in original case | 4 PASS, 65.438 s | 5 PASS, 107.297 s |

A's neighbor order was `[False-True]`, `[True-False]`, `[False-False]`, then
`[True-True]` of the same function. The final original case took 25.289 s.
B's order was `[ai]`, `[cricket]`, `[cross-domain]`, `[unsupported-certainty]`
of the original function, then
`test_platform_domain_policy_owns_selection_review_and_publication_without_legacy_grants[unsupported-certainty]`.
The original case took 22.589 s and the platform neighbor 23.640 s. These bounded
sets share their own disposable state/process lifetime; no ordering defect was
observed. Each separate attempt started with new databases and Dapr state.

Local `sj-integrated` integration baseline
`c04a2425d6d22b975e50174a4f7ba5e396d21d3f`:

- A's unchanged exact node fails with the same collision and denial path:
  **FAIL 24.922 s**, zero skips. This defect predates the feature branch.
- B's exact test file does not exist there: pytest exit 4 in **4.953 s**, zero
  collected tests. This is **not a passing baseline result**. A separate pure-guard
  comparison of that baseline's source rejects the same structured competing
  reference; the corrected guard accepts it. The omission predates the PR, but
  the new end-to-end scenario has no baseline equivalent.

The merge base against the existing `origin/sj-integrated` ref is
`fdf8eba374a64362f0441d4db00b18c9e97a4bfb`; it was not replayed. Its implicated
`knowledge_execution.py`, `research_privacy.py` and `local_knowledge_privacy.py`
are unchanged at the investigated HEAD. The replayed local baseline above is
reported separately and must not be mistaken for that remote integration revision.

Focused final checks:

```bash
python -m pytest tests/unit/test_learning_privacy_outputs.py tests/unit/test_research_privacy.py tests/unit/test_knowledge_learning_agent.py tests/unit/test_context_feedback.py tests/unit/test_feedback_adaptation.py tests/unit/test_attention_feedback_reference_boundary.py tests/unit/test_user_knowledge_technical_privacy.py -q
python -m ruff check src/pib/application/learning_privacy_outputs.py src/pib/bootstrap/knowledge_execution.py src/pib/memory/research_privacy.py tests/unit/test_learning_privacy_outputs.py tests/unit/test_research_privacy.py
python -m ruff format --check src/pib/application/learning_privacy_outputs.py src/pib/bootstrap/knowledge_execution.py src/pib/memory/research_privacy.py tests/unit/test_learning_privacy_outputs.py tests/unit/test_research_privacy.py
python -m mypy src/pib/application/learning_privacy_outputs.py src/pib/bootstrap/knowledge_execution.py src/pib/memory/research_privacy.py
git diff --check
```

**138 unit tests passed in 1.09 s** (1.532 s command wall); Ruff PASS 0.156 s;
format PASS 0.140 s; mypy PASS for three source files, 0.329 s; diff whitespace
check PASS. Early new-test development had two fixture-construction failures
(mismatched evidence/excerpt counts), corrected before the final checks; these
were not application regressions. Read-only snapshot pytest-cache warnings are
retained and did not cause skips or failures.

## Independent review, files and evidence

Independent reviewer `/root/targeted_review` inspected both denial paths, the
before/after evidence and final code/security diff: **no blocking findings**.
The reviewer independently ran the two changed unit modules: **53 PASS in 0.68 s**.
The reviewer confirmed exact reference membership/version checks, strict prose
and credential/card handling, unchanged raw records and unchanged original
integration/runtime assertions.

Files changed:

1. `src/pib/application/learning_privacy_outputs.py` — exact-reference privacy view.
2. `src/pib/bootstrap/knowledge_execution.py` — use it at the two existing gates.
3. `src/pib/memory/research_privacy.py` — complete competing-observation references.
4. `tests/unit/test_learning_privacy_outputs.py` — collision and denial regressions.
5. `tests/unit/test_research_privacy.py` — competing-reference positive/negative cases.
6. This engineering report.

Local evidence directory: `.local/pr112-targeted/`.
Portable evidence archive: `.local/pr112-targeted-evidence.zip`.
Archive SHA-256: `4a6fb425125140ed42838b95e4166845257f4249490167fcea36325ff130a0d1`.
The archive contains 395 entries with an inventory, including original failures, diagnostic stage/path
and category records, per-attempt commands/timing/JUnit, resource ownership,
source hashes, baseline comparison and focused checks. Temporary diagnostics log
no field contents, private feedback, credentials or model payloads and are not
part of tracked application code. Original hosted failure evidence remains in
`.local/pr112-ci/latest-head-verification/`.

Only resources created by this investigation were disposed after preserving
logs, using verified immutable container IDs, run labels and network ownership.
No unrelated Docker images, containers, networks or volumes were cleaned.

## Owner-review verdict

**TARGETED CORRECTIONS VERIFIED — READY FOR OWNER REVIEW**

Full PostgreSQL/Dapr, browser and broad CI suites were deliberately not run.
Hosted final-HEAD verification remains outstanding and requires separate owner
authorization; no new cycle was started. These bounded deterministic witnesses do
not prove real-model semantic quality or exclude every possible intermittent
failure. No Provider Administration feature, financial control, authentication,
security policy, publication authority or original expected outcome was changed.

## Final owner-approved security verification and publication preparation

The owner subsequently authorized one additional normal latest-head PR CI cycle,
with a USD 0.40 ceiling, after final security review. No reruns, manual FULL,
paid provider/search calls, another PR or merge are authorized.

The stricter final review found and closed a gap in the initial local correction:
membership alone could alias an unexpected-format value in a trusted signal.
Learning aliases now require both exact admitted membership and these full formats:

- Evidence: `feedback-learning:<64 lowercase hex>` or `learning-source:<64 lowercase hex>`.
- Current narrative: `knowledge:<32 lowercase hex>`, with exact current version.
- Review fingerprint: the closed schema's complete 64-hex digest, exactly equal to
  the software-computed request digest.

The fixed `owner-correction` label and legacy/unexpected formats are not aliased.
Research competing references retain their whole `obs_<32 lowercase hex>` or
`source:<64 lowercase hex>` check; the existing persisted-observation membership
validation executes before completion privacy scanning. Reference shape alone
does not confer provenance or publication authority.

Final negative tests cover malformed, partial, uppercase, URL, unknown-prefix,
prose-suffixed and unadmitted members in evidence, affected-narrative and reviewer
slots; embedded API-key/access-token/password assignments and literal cards;
wrong narrative versions and digests; and sensitive reference-like prose.
Sensitive prose reaches the existing semantic reviewer unhidden, whose synthetic
DENY remains effective. This is control-path evidence, not real-model privacy
classification quality. No credential or sensitive-content detector is relaxed.

Final focused six-module security/learning unit command:

```bash
python -m pytest tests/unit/test_learning_privacy_outputs.py tests/unit/test_research_privacy.py tests/unit/test_knowledge_learning_agent.py tests/unit/test_local_privacy_policy.py tests/unit/test_typed_task_privacy.py tests/unit/test_task_privacy_v02.py -q
```

Result: **174 PASS in 1.33 s**, no skips. Focused Ruff, format and strict mypy
checks pass. The two original exact collision nodes pass on fresh isolated state:
**A 22.234 s**, **B 15.609 s**, no skips. B retains the original `WITHHELD`, no
published outcome/briefing, ownership and replay assertions.

Independent security reviewer `/root/targeted_review`: **no blocking findings**;
independently reran both changed unit modules, **74 PASS in 0.43 s**. The review
verified complete formats plus exact membership/version, unhidden prose and
embedded secrets, research provenance validation, unchanged original records,
completion guards, learning consent, sponsorship and financial authority.

Only the six files listed above are included in this publication correction.
Final hosted results will be retained separately under
`.local/pr112-final-verification/`, without a second push to append CI results.
The historical investigation archive/hash above remains intact; final security
logs and source hashes supplement it in that separate directory.
