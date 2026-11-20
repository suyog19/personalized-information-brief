# PIB 189 independent engineering and security review

16 November 2026. **Engineering: PASS for the bounded demo implementation. PR/CI: blocked pending current-main integration and one missing privileged-test invocation. First R0 baseline: ready for separately authorized execution after the ordinary preflight below. Complexity: acceptable.** No critical or major product/security defect was demonstrated. This accepts engineering controls, not model quality or final #189 longitudinal acceptance.

## Revisions and scope

| Item | Exact identity |
| --- | --- |
| Reviewed implementation | `4068f1887873d1c3ab3d871ac6191c7e94d64fcc`, `feat/issue-189-dual-release-demo` |
| Original base | `d57b8c2dd4b374de358e4658c133b856638b4d37` |
| Merged Fidelity target | `2d76a9610e941b6b0821b3e0f48cb8b48b2000b8`, PR #207 |
| Preparation package | `0903461e63ccf719875fa8cf520bb95a7bdf68b5` |
| Disposable integration worktree | `C:\Users\ADMIN\repositories\pib-189-independent-review-20261116` |
| Combined tracked tree | `3974eeee3e2c44be5da905f858687b09d5f4a5b9`; clean automatic merge, deliberately uncommitted |

The original-base diff contains 40 files, 6,009 insertions and 44 deletions, largely retained source material. Review covered production/test changes, source bytes and generated membership, the engineering receipt, preparation/source-admission design, source-policy/witness, Snapshot, demo, Runtime, World and publication contracts. The original implementation worktree remains clean at its pinned commit. No historical application/evaluation identity was relabeled.

## Required correction before CI readiness

**P2: the new privileged integration test will be skipped by ordinary CI and is absent from the privileged command.** `tests/integration/test_dual_snapshot_initialization.py:21` imports the root-only `pytestmark` from `test_academic_demo_initialization.py:27`. The ordinary PostgreSQL shards run as the Ubuntu runner user. The separate `sudo env ... pytest` command in `.github/workflows/checks.yml:147` includes the old initializer and source-policy tests, but omits the new dual initializer test.

Reproduce by inspecting that predicate and command: a non-root process skips this module; the root invocation never selects it. The independent root/Python 3.11/PostgreSQL run passed it locally. **Required:** integrate current main into the implementation branch, add this existing module to the existing privileged command and require the latest combined-head Foundation gate. The current-main integration was tested only in the disposable worktree. No new test framework or CI service is needed. Hosted CI was not invoked. No production correction is otherwise required by this review.

## Source and security isolation

| Object | Independently reproduced SHA-256 |
| --- | --- |
| R0 logical release, 18 members | `f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9` |
| RΔ logical release, 19 members | `fa50e6a72d901d99397f8685c08dc6ee15b030b05891d6f60494e39ae9976e38` |
| Original R0 manifest bytes | `11d54dfb52d2b5ba78aa3a9d4dffbea0ef20229ef45f7106b7a7c28d0a80efe1` |
| RΔ proposal bytes | `135f854cb567f2b110a1a8f2ca2481f99960b9f8a39349d6de433b53a4196ace` |
| C3 extract, 30,823 bytes | `1194a49414199411d74b66bf7f08cfd11e335fa429e602f4776ba80c24dc9034` |
| Retained author HTML, 93,510 bytes | `e9d28499c1256b1ed9e5f5a175c599dc35849037f4eed1e105fef79309b75bef` |
| Retained licence, 18,657 bytes | `9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411` |

Fresh reads matched recorded hashes and pinned Git bytes; all 18 original asset hashes/lengths and metadata remain unchanged in RΔ. Offline extraction checks reproduced seven tables/48 rows. The installed task demo had exactly two manifests, 19 unique assets and 37 exact grant versions. Retired draft assets and coordinator judgments are excluded from the application image allowlist.

The [exact arXiv version](https://arxiv.org/abs/2602.23866v2) independently confirms the authors, 1 June 2026 v2 chronology and linked CC BY 4.0 licence. The retained extract carries attribution, licence, extraction/omission and no-endorsement notices consistent with the [licence conditions](https://creativecommons.org/licenses/by/4.0/legalcode.en). Covered author prose/tables are distinct from linked code/datasets and other third-party material. The original full HTTP body is not retained and its recorded acquisition hash cannot be locally reproduced; the retained component and derived extract can. This limitation does not block the approved R0 opportunity.

Actual guards support the claimed boundaries:

- Setup validates both complete libraries before authority, requires genuinely empty state, enrolls the unchanged baseline and activates the 37-rule policy through `SourcePolicyService` and its independent witness. Deadlines remain bounded by programme and document expiry. Existing installations cannot adopt the bundle or receive new funding/defaults on restart.
- `SnapshotInspector.document/access_for` resolves only within the pinned manifest, rechecks rights/expiry and requires controlled-fixture permission. Snapshot `_get/_robots` deny network. The composition disables public-source permission fallback and scopes metadata to the selected release. All grants being present does not expose C3 or RΔ aliases to R0.
- The launcher holds its installation lock, checks owned resources, stops its serving services and verifies idle/settled state. The operator additionally refuses unresolved Runtime/conversation work, wrong owner/pair, changed/revoked authority and pending selectors. CAS uses the shared curator lock, durable writes and readback; failed selection leaves serving stopped.
- Interrupted-selection, corruption, expired/revoked rights and authority negatives passed. No serving witness-write capability, HTTP activation endpoint, changed IAM/privacy/consent rule, Runtime semantic stage or publication veto was introduced.

One actual guarded R0 → RΔ switch changed only `/demo/snapshots/active.json`. All other retained file hashes, including witness and accounting, stayed identical. A full task-stack stop/recreation against the same volumes preserved every post-switch retained hash. Historical R0 binding, observations and publication readback remained identical while active RΔ persisted. All 12 task Runtime runs were terminal; Research accounting had zero unsettled operations. This was an idle restart, not an in-flight recovery or restore certification.

## Live Internet and Fidelity compatibility

**Live Internet remains the default; Snapshot remains opt-in.** The original three bundle choices and fresh `t0-v2` default are unchanged. The dual bundle requires an explicit fresh-install choice. Research source selection remains per run. The API journey completed Snapshot → Live → Snapshot for two isolated owners without restart, reinstall or Admin changes; each earlier run retained its binding and observations. Live used the existing source/provider path through deterministic transports. No real Internet research/provider call was made. New grants match only exact `pib-snapshot.invalid` locators and do not broaden ordinary source rights.

PR #207 merges without conflicts. Actual Dapr composition events used Reader v0.2, `brief-composition-v0.14` and `brief-fidelity-v0.16`. Both reader pins passed focused unit and PostgreSQL publication tests; legacy v0.1 serialized request/composition hash tests passed. Historic Runtime/programme identities remain intact. Future genuine execution must identify this combined revision explicitly, rather than call it the old baseline.

The World-enabled ordinary parent request completed and published with Attention, personalization consumption, feedback and recurrence OFF; learning/personalization consent remained OFF. It invoked World synthesis and independent World review without requiring Attention. The scripted result did not establish reusable World state; no-update is a legitimate outcome, not evidence of semantic continuity.

[#206](https://github.com/suyog19/personalized-information-brief/issues/206) concerns replaying an immutable allowance event with changed usage on worker recovery. Source inspection confirms the optional retained-event branch and the remaining legacy exposure. Normal fresh R0 requests completed without that conflict. It therefore does **not** establish a hard blocker to one uninterrupted initial baseline. In-flight recovery remains a disclosed risk: stop and preserve any conflict/uncertain charge; do not reset or automatically retry it. No #206 fix was attempted.

## Independent verification

All commands ran in the disposable worktree. Python execution used the cached Python 3.11 Linux test image with current combined source mounted; cached application, web, Dapr 1.18.4 and PostgreSQL 17.6 images avoided rebuilds. Existing fixture transports replaced model/source calls. These results establish controls and wiring, not genuine semantic change detection.

| Check | Result |
| --- | --- |
| Focused Snapshot/source-policy/demo/launcher and reader unit set | 227 passed |
| Existing exact raw-capture and execution-trace unit tests | 31 passed |
| Demo initialization, dual initialization, Snapshot storage, reader composition and World PostgreSQL set | 45 passed; 14 source-policy cases initially skipped for their separate DSN |
| Source-policy PostgreSQL rerun with explicit operator DSN | All 14 passed; three restore cases intentionally deselected |
| Existing two-user Snapshot/Live/Snapshot API journey over real Dapr/PostgreSQL | 1 passed; six Research executions and historical/owner checks |
| Fresh World ON / Attention OFF R0 request | Completed, independently reviewed and published through scripted transports |
| Existing Chrome Snapshot smoke | Failed its 90-second publication wait; its R0 run subsequently completed/published |
| Follow-up real Chrome readback using the completed World fixture | Passed login, published brief, replay attribution, no replay URL links and Snapshot/Live/Snapshot selector changes; screenshot visually inspected |
| Controlled selector and complete retained-stack restart | Passed; retained hashes and historical R0 readback unchanged |
| Snapshot Vitest / TypeScript | 6 passed / `tsc -b` passed |
| Changed Python files | Ruff check and format passed; combined Git whitespace check passed |
| Bytes/extraction/membership | Independent hash/Git comparison and existing offline verifier passed |

Primary reproduction entry points: `tests/unit/test_dual_snapshot_bundle.py`, `test_snapshot_admission.py`, `test_reader_qualification_policy.py`; `tests/integration/test_dual_snapshot_initialization.py`, `test_reader_composition.py`, `test_source_policy_postgres.py`; `tests/integration/test_snapshot_demo_journey.py`; `web/browser-tests-demo/snapshot-demo.spec.ts`. Exact commands, XML and review-only runners are retained in `local-dev-private/independent-review/` in this worktree.

Initial harness failures were environmental: unsupported/incomplete host Python environment; the cached test image lacked `jsonschema`; an internal-host login correctly failed the loopback guard; and two test runners initially reused one container name. Supported container execution, local test dependencies, loopback network access and unique runner names resolved those failures without product changes. Docker address-pool exhaustion left the first setup attempt preserved; a fresh task installation used the launcher's existing explicit-subnet option. The original browser timeout remains a failed timing check, not a passing full browser spec.

Unrun: full repository FAST/integration, independent mypy, fresh-clone/build acceptance, in-flight Dapr recovery, restore/backup, native macOS/Apple Silicon, hosted CI and all real-provider/model checks. Windows host launcher and Chrome evidence is distinct from Linux container evidence. At completion no task containers were running; named volumes, financial records, locks, failed setup state and diagnostic logs were retained. Existing campaigns and `pib-dev` were not operated.

## First genuine R0 acceptance checklist

There is no demonstrated technical or source-rights blocker to the approved 18-source R0 opportunity. C3 final source/materiality acceptance, RΔ experiment freeze, unchanged replay and full #189 longitudinal acceptance are conditions for their later claims, not prerequisites for observing an initial R0 result. The CI routing correction is required for CI readiness, not a new semantic gate on that initial observation.

- [ ] Separately authorize exactly one initial journey, its actual provider/model/tariff and inclusive dollar/attempt ceiling, including Formation and privacy work. The internal demo allowance is not spending approval or external credit.
- [ ] Pin the combined code/tree, role prompts/schemas/skills and Development assessment criteria before outputs; retain independent assessor/exposure attribution. Freeze the ordinary expression/scope, then preserve Agent #1's actual acceptance before Research dispatch.
- [ ] Use a fresh authorized localhost installation with approved R0 active; verify exact asset hashes, owner/programme, witnessed grants, deadlines, credentials and settled accounting. Accept C3 separately before operational use of RΔ; ordinary `t0-v2` can supply R0 alone if necessary.
- [ ] Verify admitted World ON and all-findings composition, Reader v0.2 / Composer v0.14 / Fidelity v0.16; keep Attention, personalization consumption, feedback, learning and recurrence OFF. No historical pin rewriting.
- [ ] Enable the existing governed original request/response capture before any paid role and confirm owner/capture retention readiness. Offline exact-byte capture checks passed; this task's scripted transport does not certify actual provider capture completeness. The #205 waiver does not transfer.
- [ ] Admit normal Snapshot Research Now against R0 using current capacity/reservation checks. Preserve all attempts, usage, errors and unresolved exposure. Stop for missing originals, rights/version mismatch, recovery conflict or uncertain charge; no ledger reset or forced acceptance.
- [ ] Record the actual Research/review/World outcome and final publication/readback, if any. A withheld result is a valid baseline observation and blocks dependent communication comparison. A legitimate absent World update may support the predeclared history-only case; a denied/conflicted prerequisite may not.

## Required and optional next work

**Required before CI readiness:** integrate the tested current-main changes, include the new dual initializer module in the existing privileged CI command and test the latest combined head through normal Foundation. Promote/review the exact combined revision through the ordinary PR process when separately authorized.

**Required before real dispatch:** the concrete one-run authorization and preflight checklist above. No new feature, evaluation framework, release or prompt is required to start R0.

**Optional:** remove duplicated release-digest literals later if it simplifies the stdlib launcher without weakening its fixed-pair boundary; investigate browser timing separately if it repeats without concurrent checks; complete #206 before relying on recovery. The current packaging/initializer/CAS extension is proportionate. There is no reason to impose permanent new product workflow or require Attention for this demo.

**Next recommended action:** make the small CI invocation correction in the implementation branch under a separately authorized task. This review made no implementation changes, paid calls, real Research Now execution, push, PR, hosted CI, deployment or merge.
