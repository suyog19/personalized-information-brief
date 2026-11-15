# Epic #187: minimal local snapshot pilot candidate

**Pre-merge follow-up:** [PR #192 engineering review](epic-187-premerge-engineering-review-v0.1.md)
records the reproduced HTTP 503 race, its repair, additional integrity/recovery
tests, the complete skip audit and the current release recommendation. The results
below describe the original `09590f2` review baseline and are retained as history.

15 November 2026. Owner accepted [G0](../development/epic-187-g0-design-v0.1.md) in
principle and directed automatic preparation through existing Academic Demo startup.
Branch `feat/epic-187-snapshot-pilot`, based on documentation revision `34ba8fe`
over main `b9f584aea5aa5c21a1a30d6c772ffc5308e59dec`.
Reviewable implementation revisions: `9d70527` (contract/search/inspection proof)
and `8dfd981` (automatic setup, bound execution, UI, tooling and integration tests).

**Implementation candidate; owner acceptance and genuine-model assessment remain
pending. No semantic effectiveness is established.** No paid calls,
external source acquisition, running pib-dev changes, hosted CI or deployment.

## Implemented scope and operational simplification

One content-addressed filesystem library, ordinary-query lexical search through
`DiscoveryAdapter`, and local `research.inspect` materialization through existing
observation/permission/permit contracts. The authored synthetic Cedar runtime pilot
contains three sources in Programming Languages & Runtime Evolution. Other topics
remain curator scope, not routing categories. No new package dependency, service,
agent, policy store, source HTTP server, embedding or vector system.

The existing empty-demo initializer copies the pinned bundled library into retained
operator-owned storage. It enrolls the unchanged empty source-policy baseline, then
stages and activates narrowly scoped synthetic replay grants using the existing
SourcePolicyService and independent witness. Enrollment itself cannot import new
rights; that existing contract is preserved. There are no user policy/grant/config
steps. Retained startup verifies the library without regranting, repairing stores,
resetting budgets or silently upgrading earlier installations.

Academic Research offers one selector: Live Internet (default) / Snapshot Library.
No topic, release, profile or round control. A source choice takes effect on a new
run without restart. Ordinary Research again sends an internal predecessor-bound
command, with no visible identity/recovery ceremony. No UUID/browser persistence is
needed: owner/item/canonical/edit token/mode/predecessor derive a stable command ID.
Demo admission and immutable launch commit in one existing DB transaction, under
the item lock. A stale predecessor, active run or unresolved exposure remains a
refusal. Retries recover the existing launch before reading today's active release.

Per-step execution receives a separate bound tools facade; no global provider
mutation. Snapshot Mode admits only the local provider and the pinned release.
Original aliases must match exactly; unknown/future-release/manual URLs fail.
Source-network DNS/HTTP/robots paths are unreachable, including replay validation.
Genuine configured ModelPort calls remain independent, separately funded network
operations; source replay does not pretend the whole model application is offline.

Replay uses concrete `.invalid` HTTPS-shaped identities, not public hosting or a
claim of fresh original acquisition. Current source-policy permissions remain
SOURCE_RIGHTS with CONTROLLED_FIXTURE attribution. Optional typed provenance binds
release/document/version/full-asset hash to observation, permit, independent review
input and final-source projection. The existing observation hash remains the excerpt
hash. Replay time is actual local inspection time; synthetic capture dates are absent.
Snapshot permits are bounded by the existing run expiry. Legacy fields are omitted
when absent to preserve historic records. No migration or generic Runtime policy
change was required. Public/persona/cloud source commands remain rejected.

Task Privacy treats controlled narrative as UNKNOWN and still screens it; there is
no public-source exemption or fabricated independent-origin label. Research review,
Fidelity, publication, owner/tenant, consent, retention and financial vetoes remain.
Replay citations disclose fixture status and do not navigate to `.invalid` URLs.

Integration exposed three existing-contract details that the adapter now respects:
the caller attaches PDF capability pins even to text inspections; final briefs omit
full acquired excerpts under their existing minimum-retention contract; and the
ordinary final-brief API has its own source projection. Replay supports these
without changing format selection, restoring discarded excerpts or weakening
publication authority. Complete computed replay hashes are treated as structural
digests by the existing technical privacy screen; malformed hashes, literal payment
data and source narratives remain screened. No model privacy exemption was added.

## Curator tooling and limits

`scripts/pib_snapshot.py` supplies offline create/read/update/retire/list/validate/
freeze and developer-only compare-and-set release selection. It reuses the existing
cross-platform retained file lock. Frozen versions cannot be edited; retirement
affects future membership and does not erase Git history or revoke prior rights.
The repository-owned snapshot-manager skill operates this CLI, without acquiring
sources, approving rights or changing a running installation.

The initial format is bounded UTF-8 text (at most ten visible documents), including
explicit authorized extracts. HTML/PDF replay and third-party capture/rights
curation are deferred. Lexical retrieval can miss semantic-only synonyms; it does
not pad unrelated results or introduce corpus-specific routing. The committed
synthetic pilot does not establish real-source suitability or Internet recall.

New releases are developer/test operations, never a step between ordinary user
runs. Release selection grants no additional source authority. The automatic
initializer admits only the exact bundled, preapproved synthetic pilot.

## Verification and blockers

Actual verification results are recorded before the implementation commits. Source
contract tests deny socket resolution and HTTP send, then exercise search, actual
local inspection, successful receipt replay, rights withdrawal and URL escape.
Additional tests cover asset/manifest tampering, zero hits, query variants/ties,
controlled-provider admission, source-policy enrollment/stage/activation/witness,
CLI immutability, mode identity/recovery and financial refusals. UI tests cover the
single selector, ordinary Research again, default Live, server/composition gating
and non-navigating replay attribution.

Docker was initially unavailable; the owner started its Linux engine. All subsequent
real-store witnesses use UUID-isolated TEST projects and volumes, never running
`pib-dev`. The explicit clean-install acceptance test is
`tests/integration/test_snapshot_demo_journey.py`; it exercises two users and
Snapshot -> Live -> Snapshot, duplicate delivery, Research/Review/Brief and unchanged
live-source request counts during snapshot runs. Cross-user reads are denied;
historical replay provenance survives mode changes and runtime restart. It contains
no policy/grant/config requests. The labelled `tests.academic_demo_fixture` replaces
provider transports only; application authorization, PostgreSQL evidence, Dapr
execution, accounting, independent-review path and publication guards remain real.
Its independent semantic judgments are scripted, not acceptance evidence.

Concrete unpaid witness command (requires an available Docker Linux engine):

```powershell
.venv-ci/Scripts/python.exe -m tests.snapshot_demo_runner --api-port 18174 --web-port 15174
```

The runner delegates to the existing `dev.py` startup with a fresh UUID-owned
installation/project and mounts only TEST provider fixtures. No policy/funding
seed or manual table creation is required. It stops only its own services and
preserves its installation and receipts; `--keep-serving` permits the separate
Chrome witness. Normal provider credential setup remains necessary, using a
fictitious TEST key here. There is no source-permission ceremony.

Failed attempts are retained, not erased to obtain a pass. Packaging initially
excluded the approved assets and resolved the library relative to the installed
Python package; both were corrected with an exact Docker allowlist and existing
application working-directory convention, plus preflight validation. Other attempts
caught a TEST fixture's wrong canonical-goal shape, the PDF-pin mistake, technical
privacy handling of hashes, the minimum-excerpt retention mismatch and missing
final-source projection. A fixture exception left an unknown synthetic model
reservation and a separate inspection failure left a zero-cost operation uncertain.
Their original ledgers remain preserved and no reservation was released. All
external provider spend was zero. One earlier polling read returned HTTP 503;
the complete repeated journey subsequently passed, but its exact cause is not
established. TEST-only diagnostics now retain exception classes and stack locations
without bodies/credentials. Treat recurrence as an open diagnostic risk, not a
proved repair. A first browser assertion also selected a hidden research-detail
source instead of the visible brief; its corrected scope then exposed the actual
projection defect.

An initial test invocation used an existing unsupported Python 3.14 venv; its result
is not Python 3.11 evidence. Subsequent tests use `.venv-ci` Python 3.11.9, with fresh
workspace-local temporary directories because the host's default pytest temp/cache
paths are permission-restricted. Vite initially needed ordinary subprocess permission;
local approved reruns succeeded. An editing-induced UI encoding regression was
corrected and its affected tests rerun; expectations were not weakened.

Recorded checks on Windows / Python 3.11.9:

| Command / scope | Observed result |
| --- | --- |
| `pytest tests/unit -q --tb=short -p no:cacheprovider --basetemp <fresh workspace path>` with normal local subprocess permissions | 3,989 passed, 146 explicit platform/environment skips, 15 warnings. The earlier sandbox sweep's 14 pipe/local-Git permission failures also passed under normal permissions. |
| Focused snapshot tools/admission/curation/fixture/runner, product tracking and Research privacy suite | 109 passed; no external source/model network. |
| Final brief projection and TEST fixture checks after the last projection change | 13 passed. |
| `mypy src/pib scripts/pib_snapshot.py --platform linux` | Passed, 325 modules. Static Linux typing on Windows is not Linux execution evidence. |
| Ruff lint + format checks on source and new/modified Python test/CLI files | Passed. |
| `npm test` in `web` | 200 passed across 17 files, including 5 new source-selector/provenance cases. |
| `npm run build` in `web` | TypeScript/Vite build passed. |
| Snapshot CLI `validate` on committed library | Passed, release `2adde6d08ad2a539b0d56570e4c60ac8a127e5fc740c19b692ac141a56b6bb88`. |
| Skill creator `quick_validate.py .agents/skills/pib-snapshot-manager` | Passed. |
| `scripts/check_onboarding_readiness.py` | Passed after report staging: 5,230 tracked paths and 2,241 relative Markdown links. Pattern scan is not privacy/Git-history clearance. |
| Real-store repeated two-user API/Dapr journey in `pib-snapshot-test-ff277bd2372e` | Passed in 229.76s: six new research publications, both source modes, duplicate delivery, isolation, retained history and runtime restart. PostgreSQL aggregate: 9 final briefs including its earlier three runs; zero unsettled research reservations. This preceded the final brief-projection correction. |
| Fresh `pib-snapshot-test-7d942a72be05` installation | Passed on its first complete startup/journey in 335.43s, with automatic replay authority and no manual source operations. This image preceded the final brief-projection correction. |
| Final clean `pib-snapshot-test-f4ec8649a260` installation, runtime implementation `8dfd981` | Passed on its first startup/journey in 276.76s, including the final provenance projection, six research publications, two users, mode switching, duplicate recovery, ownership isolation and restart/readback. No manual policy/authorization/configuration operations in the journey. |
| Chrome source-switching journey on the same final installation | Passed in 45.9s: ordinary intent, default Live selector, snapshot publication with visible replay provenance, no replay links or source-network requests, and ordinary Research again in Live mode without restart. Screenshots were visually inspected; original scripted-provider limitation remains visible. |

The full unit sweep preceded the final brief-projection test and the TEST fixture's
nested summary/diagnostic restoration fixes; affected tests were rerun separately.
Windows-skipped POSIX witness ownership and Linux PDF unit checks remain unrun,
not passes. The real-store demo executes in Linux containers on this Windows host;
it does not establish macOS hardware acceptance.

The final clean-install command used
`python -m tests.snapshot_demo_runner --api-port 18176 --web-port 15176 --keep-serving`.
The browser command is `npx playwright test --config playwright.demo.config.ts snapshot-demo.spec.ts`
from `web`, with `PIB_TEST_ACADEMIC_DEMO_URL=http://127.0.0.1:18176` and
`PIB_TEST_DEMO_BROWSER_URL=http://127.0.0.1:15176`. There are no route interceptions
or response mocks in that browser test. Both model and Live-mode source transports
remain explicitly TEST-scripted; this is not live-provider or live-Internet acceptance.

After the final browser run, the final TEST database held 11 completed application
runs (three intent journeys and eight research journeys), eight final briefs and
zero unsettled research reservations. Five replay permits retained
`CONTROLLED_FIXTURE`; three permits belonged to the explicitly mocked Live-mode
source path. Only TEST services were stopped afterward; their volumes, source
witness, credentials, receipts and ledgers remain together. Earlier failed TEST
installations also remain retained. Running `pib-dev` was neither stopped nor changed.

## Remaining acceptance work

1. Complete any remaining real-store negative coverage for source withdrawal/expiry,
   concurrent predecessor admission and restore/tamper failure, and investigate any
   recurrence of the earlier 503. The pilot is not final Epic acceptance. Existing
   unit refusals and positive Linux startup are not a complete destructive-failure
   matrix against retained stores.
2. Review source-admission and provenance changes across Product/Platform and
   Evidence/Evaluation lanes. Author checks are not independent review.
3. With a separately approved scope/cost ceiling, run genuine-model Development
   decisions and independent/human source/summary audits. Preserve all failures,
   prices, versions, unknown reservations and limits. Scripted tests cannot replace it.
4. Freeze matched personalization/feedback/change/composition packets before those
   later experiments, record exact eligible opportunity, and expand to the other
   agreed topics only after the small pilot boundary is accepted.

No Epic closure, semantic acceptance, Mac hardware acceptance or successful real
model witness is claimed by this implementation candidate.
