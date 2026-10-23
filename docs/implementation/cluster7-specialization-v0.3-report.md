# Cluster 7 - platform specialization v0.3 engineering increment

Development branch: `feat/cluster7-discovery-reuse`. Reviewed starting checkpoint:
`3ade8878ef89d6f38c7ff305a01ec58dd9f4d083`. Integration ancestor:
`b6da4dd7cc49680a8b02c192d76d120f49d8cab9`. This continues the existing consolidated
RES module; earlier reports and failed semantic experiments remain historical.
Final local delivery HEAD is reported in the owner handoff; no push, PR, merge,
hosted CI, cloud change, paid model/provider call or capability promotion occurred.

## Implemented behavior and architecture

[Architecture v0.3](../architecture/specialization-v0.3.md) amends v0.2 and RES
Architecture v0.1. [Consumption contract](../contracts/specialization-consumption-v0.3.md).
The [complete consumer matrix](specialization-v0.3-semantic-consumer-matrix.md) gives
responsibility, task, direct/indirect/generic/invalid behavior, rationale and exact
code references for all twelve requested inventory activities.

| Capability | Current engineering coverage |
| --- | --- |
| RES-02 | Existing six-provider offline portfolio preserved; Research chooses complementary permitted providers after scoped full guidance is loaded. No compulsory fan-out, provider enablement or live credit use. |
| RES-07 | Existing original-source investigation, scope/definition/date distinctions, common-origin grouping, qualified disagreement and independent veto retained. Domain-specific investigation, World/change interpretation and separate evaluator criteria apply to the same existing reasoning/actions. |
| RES-08 | Existing dated historical leads, fresh inspection, World retrieval and evidence provenance preserved; old observations/interpretations do not become fresh support through reuse or specialization. |
| RES-10 | 34 independently versioned AI/ML and Cricket definitions over ten actor and seven evaluator tasks, with practical task-appropriate guidance instead of static results or copied Research instructions. |
| RES-11 | Shared trusted catalog/lifecycle retained; scoped eligibility, optional selection, compatible composition, exact admission/version/digest attribution, live revocation, durable restart, controlled revision and rollback are consumed by actual application flows. |

No new agent, canonical-intent field, provider transport, executable plugin,
contradiction database, marketplace or universal supervisor was introduced. The
shared `pib.specialization` catalog remains authoritative. Generic operation does
not depend on AI/ML, Cricket, or any registered specialization. Scope absence and
partial domain coverage are ordinary operation; invalid/revoked selections and
corrupted configured state remain failures at the affected trust boundary.

The application explicitly supplies `SpecializationPolicy` with trusted catalog,
instruction grants and configuration approval. Policy identity/grants are bound
to Runtime versions, so configuration removal cannot silently downgrade a retained
specialized execution. Existing owner/run authorization, IAM, privacy, source-rights,
financial reservations, ambiguous dispatch, durable replay and publication checks
remain authoritative. No configuration opt-in grants permission to spend or research.

## First action, selection and independent evaluation

A nonempty eligible scope uses a bounded selection-only decision before substantive
work. The authorized durable ModelPort accounts for both operations; full selected
instructions are present before the first interpretation/provider/query/action is
chosen. Exhausted Research allowance may locally choose finish, but expertise is
admitted before its substantive synthesis. Empty eligible scopes add no selector
call and preserve the original generic request and capabilities.

Each scope retains exact skill ID/version/content digest and selection operation,
context revision and catalog. Application attribution preserves composed scopes.
Successful selection receipts restore the original pin across restart; incomplete
or ambiguous selectors cannot silently retry. Current revocation remains live;
unselected revocation does not unnecessarily invalidate a still-valid selected pin.
New approved/granted skills and new scopes need no consumer-specific domain router.
A new operation/admission discovers current eligibility; historical results and
explicit in-flight admissions retain their versions. No per-topic absence cache exists.

The evaluator receives applicability/attribution metadata and its own independently
scoped versioned criteria. A final stateless-call correction ensures material reviewers also receive
exact actor references/domain/applicability/revision/selection-receipt metadata, even
with generic reviewer criteria, and Runtime retains that context separately from
applied instructions. Research actor instruction bodies are excluded from both
reviewer instructions and reviewer/Planning task projections. Intent Fidelity,
Research sufficiency, Attention, Brief Fidelity, conversation, feedback and existing
feedback-derived learning critics retain their objections and vetoes. Ordinary
learning retains its existing combined interpretation/self-review; no independent
critic is claimed there. Opaque injected legacy SemanticLearningPort adapters stay
generic because they do not expose the ModelPort instruction interface.

Publication additionally binds exact trusted selector and material model receipts,
review context and latest decision, including shared-policy runs with no legacy
Research skill grants. Absent/empty eligibility has deterministic empty-snapshot
receipts without a model call; phantom catalogs, unauthorized references and lost
prior selections are rejected. This reuses existing Runtime/research persistence.

## Functional evidence

Verification is split between deterministic invariants and scripted semantic choices.
Neither scripted model decisions nor successful fixture outcomes establish real-model
applicability, domain understanding or improved semantic quality.

- Actual Intent, Planning, Attention and Brief callers exercise separate actor/critic
  scopes, generic empty/Research-only catalogs, no-skill choices, and guide-before-action.
- Actual Research world/query and change/synthesis scenarios preserve prior context,
  contrary candidates and both original observations, and reject historical-source
  references substituted as fresh observations despite selected domain guidance.
- A supplemental AI/ML World case joins actual scoped ResearchAgent query/synthesis,
  authorized WorldKnowledge retrieval, independent review and atomic PostgreSQL
  reconciliation. It preserves the exact old revision, previous account, both source
  runs and current counterevidence, and checks replay. Its authored ModelPort and
  fixture Runtime completion checkpoint make it a service/storage integration witness,
  rather than a full Dapr/DurableModelGateway World journey.
- Real PostgreSQL conversation, feedback, learning and revocation scenarios exercise
  the owning application boundaries, exact durable attribution, replay, privacy
  projection, independent veto and actual model-call ceilings.
- Real Dapr/PostgreSQL scenarios exercise AI/ML scope differences, Cricket corrected
  results and unsupported certainty under the shared platform policy, separately from
  legacy Research programme grants. Opposing original evidence remains attributable.
- Two same-application AI/ML/Cricket journeys pass actual Intent/canonical admission,
  monitoring-derived Fulfilment Planning, Research, Attention decisions with published
  exposure, and final Brief composition/Fidelity/publication. Cricket actually enters
  REQUEST_USER_INPUT for match date/cutoff, accepts the explicit HTTP response, then
  investigates the preliminary/corrected official result through the same flow. These
  tests establish functioning orchestration, not whether a real model would choose
  that clarification or correctly interpret the evidence.
- Existing RES provider failure, ambiguity, financial reservation, rights revocation,
  historical reuse and independent sufficiency safeguards remain regression evidence.

Final exact results, commands and synthetic scenario receipts are recorded in
[local verification](../quality/reports/specialization-v0.3-local-verification.json)
and the integration report linked there. The current quality registry only refreshes
four changed current test-module digests; it does not relabel accepted historical
executions or create owner acceptance. The capability workbook is unchanged.

## Optionality and future-evolution coverage

These are deterministic and scripted control-path checks, not a semantic benchmark.
The original generic operation remains available independently in every scope.

| Required behavior | Existing executable evidence |
| --- | --- |
| Generic end-to-end with no specialization | `test_platform_disabled_legacy_grants_use_generic_without_selector_or_publication_bypass` in `tests/runtime/test_res_module_workflow.py`; existing generic integrated Research/Brief flows |
| Research-only domain; other stages generic | `test_actual_empty_scope_session_preserves_generic_calls_and_material_input` in `tests/unit/test_semantic_consumer_specialization.py`, parametrized against absent-session baselines; PostgreSQL scoped consumers |
| Same domain, independent responsibility coverage | `test_partial_scopes_stay_generic_while_evaluator_receives_only_its_criteria` in `tests/unit/test_specialization_consumption.py`; full AI/ML/Cricket application journeys |
| Initially absent, later activated | `test_empty_coverage_adds_no_selection_operation_and_no_negative_cache` in that shared consumption test module |
| New version preserves in-flight/history | `test_rollout_pins_history_and_explicit_revision_can_select_current_version`, admission-pin and durable-restore cases in that module; PostgreSQL upgrade/rollback attribution |
| Empty eligible catalog proceeds normally | Actual empty-scope consumer equivalence cases and the Dapr disabled-grants generic case |
| Invalid/unauthorized reference rejected | `test_invalid_or_revoked_selection_never_falls_back_to_generic`, grant/admission validation and database receipt cases |
| Revoked/changed selected content cannot silently downgrade | `test_previously_selected_revocation_and_changed_admission_block_future_task`, bad-receipt and PostgreSQL live-revocation cases |
| Specialization disabled preserves generic behavior | Same generic equivalence cases, original no-policy regression suites and Dapr disabled case |

These controls preserve exact historical admission rather than applying new guidance
retroactively. The 33 traceability warnings remain known pre-existing unmapped
semantic/NFR verification gaps; the structural validator returns valid with zero
errors and does not reinterpret those gaps as accepted evidence.

## Review and recorded failures

[Independent domain/Research review](specialization-v0.3-research-domain-independent-review.md)
inspected the 34 definitions and coordinator Research/consumption changes. Its author
explicitly excludes their own bootstrap/database work. The complementary cross-boundary
review independently inspects that work and the Conversation/Feedback/Learning changes;
its exact source hashes and limitations are in the
[cross-boundary review](cluster7-specialization-v0.3-cross-boundary-review.md).
The earlier [consumption review](cluster7-specialization-v0.3-consumption-review.md)
retains its original scope, hashes and findings rather than becoming current evidence.
The final [material-critic context review](specialization-v0.3-critic-context-independent-review.md)
and [privacy projection review](cluster7-specialization-v0.3-privacy-delta-review.md)
independently inspect the late corrections and retain their original failures/source
hashes. The supplemental [World witness review](specialization-v0.3-world-witness-independent-review.md)
independently checks the added agent/service/PostgreSQL case and its limits.
These are internal engineering reviews, not external human acceptance.

Review corrected cross-role full-instruction leakage, admission pin/version drift,
missing shared-policy database receipt checks, missing/phantom empty-catalog claims,
selected-reference disappearance, and valid unselected-revocation subset handling.
A late review reproduced four missing material-critic-context failures (with four
existing controls passing); the shared metadata-only correction passed nine focused
cases without added model calls or actor-instruction inheritance.
Selected-skill revocation still fails closed; absence cannot hide a previous selection.

The first broad Python run returned 40 failed / 2341 passed / 5 skipped / 2 warnings.
Failures were stale current registry mappings and active-source drift assertions in
archived-study controls after approved code changes. Current hashes/expected drift
were updated; frozen corpora/manifests, accepted RES-05 evidence and financial records
were not. Focused rerun of those areas passed 144 tests. Another successful broad
run returned 2404 passed / 5 skipped / 2 warnings before final receipt-edge additions;
a pre-delta consolidated Python result was 2416 passed / 5 skipped / 2 warnings in
126.97 seconds. After the material-critic and typed-privacy corrections, final Python
FAST passed **2434 tests / 5 skipped / 2 warnings in 103.14 seconds**, with Ruff,
formatting, mypy (248 source files) and Development corpus inspection passing.
Frontend verification passed 134 tests and the TypeScript/Vite build. One final
new-test-only specialized World PostgreSQL case passed **1 test / 0 failed / 0 skipped /
0 warnings in 6.42 seconds**. It was added after the Python FAST witness; production
source and all 319 previously witnessed files remained unchanged. Final integration
counts are recorded in the linked receipts. The first broad PostgreSQL/Dapr run
returned 172 passed / 1 failed / 0 skipped / 0 warnings in 1046.29 seconds. Its only
failure was technical privacy classification of a generated checkpoint action_ref;
the failed run and old source hashes remain retained. A narrow typed-reference fix
and final affected-path rerun are recorded independently: **21 passed / 0 failed /
0 skipped / 0 warnings in 255.89 seconds** (15 PostgreSQL, six Dapr). This includes
the previously failing generic case, both full application journeys and material
critic attribution, rather than relabeling the original result as a pass. The supplemental World fixture initially failed the existing stale-review fingerprint
fence (one failure, seven typed-URL warnings, 9.01 seconds): its local observation
order differed from SQL canonical order. The corrected fixture reloads actual stored
observations, maps evidence by identity and validates typed URLs; no production
checks changed. Its initial and successful rerun receipts are retained separately.
Original failure transcripts
remain in owned local temporary evidence, not private exports committed to Git.

Docker TEST startup initially exhausted predefined address pools; original failed
manifests and actual stderr were retained. A fresh owned TEST project used two verified
unused explicit RFC1918 /24 networks, with compose hash/IPAM evidence and no pruning
of DEV or historical TEST resources. The isolated image needed an existing dev
dependency provisioned in a separate TEST dependency volume. An initial frontend
command used the repository root and failed for absent package.json; the correct
web-directory test/build succeeded. None of these are represented as semantic passes.

## Costs, limitations and owner acceptance scope

Estimated and actual external model/provider expenditure: **USD 0**. Provider/model
network operations and live semantic studies were not authorized or executed.

The first applicability choice necessarily sees bounded descriptions and authorized
context before full guidance. Each nonempty distinct task scope adds a separately
reserved selection operation per admitted revision, including a legitimate none choice;
empty scopes add none. Durable reuse avoids reselection within a retained scope.
Compatible scopes share a material call. Typed privacy screening may have its own
existing accounted operations. Existing budgets/call ceilings are not enlarged for
real programmes; a tight envelope may stop earlier because selectors consume it.
Synthetic TEST envelopes explicitly account for the added calls.

Domain metadata supplies continuity within the admitted session. Cross-run handoffs
retain accepted meaning/evidence rather than automatically reusing instruction grants;
different tasks still need their own applicability judgment. A newly activated skill
between an already generic finish decision and synthesis can require controlled
re-admission to preserve the earlier immutable decision. Explicit legacy empty-run
admissions remain pinned until a new investigation/context revision; ordinary absence
is not a permanent topic decision.

Real-model selection accuracy, bootstrapping ambiguity, domain reasoning, latency,
semantic robustness and cost benefits remain unmeasured. The added domain-specific
World witness covers the actual agent/service/PostgreSQL boundary with fixture
Runtime completion; a single specialized World path through the complete Dapr/
DurableModelGateway stack is not claimed. No live-provider reliability,
production IAM/operational rollout or distributed multiwriter catalog administration
is claimed. Registry/snapshot/composition bounds remain explicit. No UI behavior was
changed; browser verification was not needed for this increment and the owner's
RES-05 browser deferral remains intact, never PASS.

Owner review should accept or reject the development functional increment using the
consumer matrix, exact scripted cross-component witnesses, lifecycle/receipt controls
and independent reviews. Any real-model/provider acceptance needs a separate bounded
version-pinned Development/Validation plan, rights/prices/budget and stop conditions;
sealed Holdout remains unopened. Workbook promotion, hosted CI, push/PR or merge is a
separate owner decision. This delivery does not infer it.

## Local revisions and reproducible verification

The reviewed `3ade8878` baseline and `sj-integrated@b6da4dd7` remain ancestors of
this development branch. Implementation was committed incrementally without
rewriting history. Important reviewable revisions include:

| Revision | Change |
| --- | --- |
| `f508e47` | Shared responsibility-scoped domain definitions/catalog |
| `fa743d3` | Shared optional consumption, selection and attribution |
| `3c8c1c2` | Intent, Planning, Attention and Brief actual consumers |
| `745158e` | Research first-action and scoped World/change integration |
| `1b37243`, `6a233d3`, `341750c` | Trusted bootstrap, admission and publication receipt boundaries |
| `1817e62` | Conversation, Feedback and Knowledge Learning consumers |
| `770ec12` | Actual PostgreSQL/Dapr and same-application journeys |
| `7b87fb2`, `dff0f25`, `d7c7758` | Material critic context and retained Runtime attribution |
| `857cf12` | Narrow generated-reference privacy correction |
| `87d08c9`, `182a342` | Independent late-delta review and gateway/privacy regressions |
| `4a6c90f` | Retained initial failure, final integration results and stop receipts |
| `4b69d43` | Supplemental scoped AI/ML World agent/service/PostgreSQL integration |
| `bdff80c` | Independent supplemental World witness review |
| `12ca84b` | Separate World results, preserved failed attempt and final owned-container stop |

The final report commit's complete SHA is in the owner handoff; the report cannot
contain its own Git object hash. Exact implementation history is available with
`git log 3ade8878..HEAD`.

From the repository root using Python 3.11:

```powershell
.venv-ci/Scripts/python.exe scripts/verify.py fast --part python
.venv-ci/Scripts/python.exe scripts/quality/traceability.py --format json
```

From `web`:

```powershell
npm.cmd test
npm.cmd run build
```

For isolated PostgreSQL/Dapr, the [integration witness](../quality/reports/specialization-local-integration-v0.3.md)
records the exact Linux Python 3.11 runner command, synthetic TEST environment,
owned mounts and pytest node selections. Its [sanitized receipt](../quality/reports/specialization-v0.3-integration-receipt.json)
records source hashes, synthetic identities and results. Recreate an owned TEST
stack using the existing lifecycle tooling; never substitute DEV data or live
model/provider credentials. Evidence remains locally retained after scoped stops.

Final resource disposition: all six exact-project TEST containers are stopped, no
task helper remains running, and owned volumes, networks, failed manifests, original
logs and synthetic financial records remain retained. The Atlas file and owner
review ZIP remain untouched and uncommitted.
