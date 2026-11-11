# Issue #168 Phase 2A implementation and evidence

11 November 2026. Base: `e4d82307df22e6b89eabfd40d644825b4649aa62` on
`feat/research-review-remedy-phase2a`, itself based on main `7926350`.
The [exact design GO](https://github.com/suyog19/personalized-information-brief/pull/171#pullrequestreview-5854773206)
authorizes classification, durable checkpoint plumbing and inert opt-in controls.
It does not authorize Phase 2B activation, paid work, configuration, deployment,
merge or issue closure. #168 remains incomplete until #169 integration and full
acquisition/independent QA acceptance. No real-model semantic benefit is claimed.

## Implementation and boundaries

The [versioned contract](../contracts/research-review-remedy-v0.1.md) describes
the actual source behavior. `core/research_remedy.py` owns pure classification
and compact checkpoint bindings; application capability validation recognizes an
explicit opt-in without changing defaults or root versions. Research execution
classifies withheld outcomes and preserves the exact original in the existing
completion slot. Evidence-sufficient PREMATURE representation defects can receive
one retained correction and fresh review. Missing-evidence candidacy closes without
acquisition, even with a permitted public URL, because #169 feasibility is absent.

The trusted Research tool wrapper exposes a read-only effective-permission query
using existing `access_for()` authority. It neither enumerates grants as an allowlist
nor dispatches network/source calls. Provider adapters, Agent #1, reviewer prompts,
wire schemas, financial ledgers, migrations, canonical/publication semantics and
the source-policy lifecycle implementation remain unchanged.

Two control-path findings were addressed during implementation:

- The existing reviewer wrapper adds an uncited MATERIAL coverage objection for
  PREMATURE stopping. Requiring direct issue citations on that generated objection
  rejected the approved representation class. The classifier instead requires
  its established structured audit bindings plus a directly cited material
  representation issue. It does not identify or discard an issue by summary text.
  This binding interpretation is explicit for cross-boundary implementation review.
- A real crash after model receipts but before a route checkpoint recomputed a
  smaller context allowance and hit IDEMPOTENCY_CONFLICT. Only the new pin now
  reconstructs model-facing allowance from the retained action event. Current
  financial/source admission remains live. The regression proves exact receipt
  reuse with no second provider dispatch. Legacy behavior was not retuned.

New failure codes are `RESEARCH_REMEDY_VERSION_MISMATCH`,
`RESEARCH_REMEDY_CHECKPOINT_MISMATCH`, `RESEARCH_REMEDY_ALLOWANCE_MISMATCH` and
`RESEARCH_REMEDY_CLOSURE_UNSAFE`; all refuse rather than reinterpret work. Inert
route closure normally consumes one Runtime step after classification, with a
same-step close at the inclusive last-step limit. No mandatory extra model/tool
call, financial reservation, table or dependency is added. The compact checkpoint
references the existing original instead of storing a second full copy. The
permission preflight is local to a bounded candidate set; it is not fetchability
or semantic relevance proof. Cached eligibility labels are not current authority:
even a historical DENIED label is rechecked through current effective permissions.
The two small fixtures measured 538 bytes (retained-only) and 620 bytes (acquisition
candidacy) of checkpoint metadata, separately from their existing 3,072/3,253-byte
original completion. These are fixture byte measurements, not provider token costs
or worst-case production sizes; these measurements preceded the call-counter
binding described below.

Post-publication author audit of `b511b0b` found that the inert-closure receipt
checks covered known current-step model identities but did not by themselves
exclude an intervening zero-cost tool attempt with no new observation. The compact
checkpoint now records the latest actual model/tool counters, using one existing
repository read after review. Inert closure refuses any counter drift as well as
the existing receipt/reservation fences. A new real PostgreSQL STARTED zero-cost
tool regression proves the original receipt is retained, no work is redispatched,
and no completion is fabricated. This is an author safety correction, not an
independent implementation QA verdict or permission for Phase 2B.

## Requirement/scenario evidence

This maps the [approved change-specific matrix](issue-168-recovery-routing-proposal.md)
to actual control-path tests. PASS means synthetic engineering behavior only.

| Matrix | Phase 2A evidence | Status / limitation |
| --- | --- | --- |
| A1/A1n | `test_research_review_remedy.py`: PREMATURE established representation, successful/failing fresh review, missing material evidence, missing/foreign citations | PASS; no topic/private identifier; zero tools for retained correction |
| A2/A7 | Missing-evidence candidate is classified; permitted URL closes FEASIBILITY_UNAVAILABLE; original WITHHELD retained exactly | PASS for inert route only; positive acquisition and fresh post-acquisition review are Phase 2B, UNRUN |
| A3a/b/c | Actual AuthorizedResearchTools and PublicSourceInspector permission logic with empty positive locator list, all public permissions, matching restriction/expiry, reviewer-only URL and unready configuration | PASS; no DNS/robots/content calls; existing dispatch guards are unchanged |
| A4/A5/A10 | Critical/unknown/minor privacy, continuity, absent audit/finding, unsupported claim/summary, lost qualification, unfaithful coverage, conflicted/unavailable statuses | PASS; conservative false refusals remain disclosed, not semantically calibrated |
| A6/A13 | No #169 implementation can yield ALLOW; actual per-run durable model reservations in PostgreSQL; unknown/reserved operations refuse closure | PASS for fail-closed behavior; no claim of correction/review pair affordability or programme-wide reservation acceptance |
| A8/A9 | JSON and actual PostgreSQL reload, crash after review before route checkpoint, exact successful receipt reuse, STARTED/SUCCEEDED closure fences, final-step closure | PASS; full Dapr workflow/failure injection UNRUN |
| A11 | Exact pin dependencies, root-injection rejection, defaults remain absent; existing legacy gap-version/checkpoint and request regression suites | PASS; fresh-clone/hosted Foundation unproven |
| A12 | Resume programme/canonical/lifecycle negatives, owner isolation in actual PostgreSQL, source restrictions/expiry before preflight | PASS for tested boundaries; real IAM/consent/retention longitudinal acceptance remains separate |
| Shared opportunity | Qualified gap pass followed by withheld review cannot chain into retained correction | PASS; original qualified and subsequent negative reviews retained |

## Verification record

Commands use Python 3.11 in `.venv-ci`. No credentials, private reports, Validation
or sealed Holdout data were inspected. Synthetic providers charge no money.

- `python -m pytest tests/unit/test_research_review_remedy.py -q --tb=short`:
  **65 passed in 3.50 seconds** after the call-counter binding audit (previous
  checkpoint: 63 passed after deduplication and cached-denial refinement).
- `python -m pytest tests/integration/test_review_remedy_checkpoint.py tests/integration/test_gap_reference_checkpoint.py tests/integration/test_gap_runtime_versions.py -q --tb=short`:
  **19 passed in 28.15 seconds** in the final combined run after checkpoint
  deduplication; **20 passed in 33.04 seconds** after the call-counter audit,
  including the new zero-cost tool case. No Dapr or full integration claim.
- `python -m ruff check .`, `python -m ruff format --check .`,
  `python -m mypy --platform linux src` and `git diff --check`: PASS at the
  implementation checkpoint (316 source files for mypy).
- `python -m pytest tests/unit tests/evaluation tests/cloud -q --tb=short`:
  initial broad run **3,961 passed, 165 skipped, 15 warnings, 27 subtests passed**.
  Repeat after replay/last-step/checkpoint changes: **3,976 passed, 165 skipped,
  15 warnings, 27 subtests passed in 187.87 seconds**. The final one-line cached
  eligibility refinement and added variant were then verified by the 63-test
  focused run above; the broad suite was not needlessly repeated for that boundary.
- `python scripts/verify.py fast --part web`: PASS, **194 web + 30 consumer tests**,
  TypeScript and public/Admin/consumer builds. No UI behavior change; browser UNRUN.
- `python scripts/verify.py fast --part python`: stopped at **43 native-Windows
  mypy POSIX-API errors in six unchanged files**. Ruff passed. Linux-target mypy
  and the separate broad Python run above were used; do not report FAST as green.
- `python -m build --wheel`: PASS in an isolated build environment using
  setuptools 84.2.1. Verified `pib/core/research_remedy.py` is included in the wheel.
  The first `--no-isolation` attempt refused the old local setuptools/missing wheel
  prerequisites; no dependency pin was changed to make it pass. Packaging is not
  full fresh-clone runtime readiness.
- Repository link/pattern checks: PASS across **5,163 tracked paths and 2,137
  relative Markdown links** at the documentation checkpoint. This is not a privacy
  or Git-history clearance.

The integration environment is a disposable PostgreSQL 16.15 process in Ubuntu
WSL on loopback port 55468, using unpacked Ubuntu PostgreSQL/libpq packages and
synthetic TEST roles/data. All existing migrations are applied through the normal
migration runner. Docker was unavailable; no Docker daemon or existing DEV
container/service was started. No Dapr, authentic application-role or hosted CI
acceptance is inferred from this environment. The programme reserve/settle port
is synthetic in the new tests; Runtime reservations/receipts are real PostgreSQL.

Initial failures are retained in this report: five unit failures exposed the
uncited coverage binding and a missing synthetic operations object; PostgreSQL
setup initially lacked the TEST role prerequisites; the first real-gateway fixture
had insufficient declared synthetic request capacity; the new crash test exposed
request idempotency drift. The fixture now declares its own 500,000-token envelope
for gateway control-path tests without changing application/programme ceilings.
No adverse live result, charge, operation ledger or frozen test corpus was removed.

## Review and remaining work

### Response to PR #172 implementation review at ccac717

The [independent implementation review](https://github.com/suyog19/personalized-information-brief/pull/172#pullrequestreview-5855051496)
records HOLD and identifies a real asymmetry: the final admitted Runtime step
could finish its inert route without the resumed branch's uncertainty checks.
The same-step branch now re-reads actual usage after context/evidence guards and
refuses nonzero token/cost reservations, counters changed since classification,
or a tool-call increase within the finishing step. It allows legitimate settled
current-step propose/review receipts. This adds one read on this uncommon closure
path, no model/tool call, and no settlement, release or history mutation.

The real-PostgreSQL last-step test now covers the happy path plus pending token
reservation, pending cost reservation, zero-cost STARTED tool after classification,
and STARTED tool before classification's counter snapshot. Negative cases fail
with RESEARCH_REMEDY_CLOSURE_UNSAFE, retain their exact STARTED receipt and unresolved
reservation, preserve the completed review receipts, and never fabricate a completed
research result. The combined PostgreSQL/checkpoint/version command passed
**24 tests in 35.83 seconds**; focused unit tests passed **65 in 4.40 seconds**.
After strengthening exact settled-receipt and retained-veto assertions, the five
last-step cases passed again in **8.26 seconds** (six other module cases deselected).
Ruff/format, Linux-target mypy and diff checks passed after the correction.

Native Windows mypy was compared directly using `--no-incremental --platform win32
src` in a clean detached worktree at `79263505f3cbb2393945bd9878d79811da41a7c0`
and in the candidate, with the same Python 3.11 interpreter/environment. Both
returned exactly the same **43 error diagnostics in the same six unchanged files**.
This is evidence of baseline parity, not a green Windows FAST run. The temporary
baseline worktree was clean and removed after comparison.

Hosted Foundation [run 858](https://github.com/suyog19/personalized-information-brief/actions/runs/42976382125)
at `ccac717` was inspected through GitHub's actual jobs API: scope succeeded; Python,
Web, PostgreSQL, Runtime/browser, recurrence and cohort were skipped; the draft
Foundation gate failed. Those suites did not run and fail. Latest-head **ready-state**
Foundation is still outstanding; no ready conversion/dispatch has been performed
without the explicit hosted cost ceiling required by repository policy.

A fresh isolated PostgreSQL database and checksum-verified official Dapr 1.18.4
placement/scheduler/sidecar were prepared in WSL. The initial Windows loopback
readiness probe timed out despite sidecar health inside WSL; an owned loopback-only
TEST forwarder then made HTTP 204 and gRPC reachable. The actual command
`python -m pytest tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[correction-last-step] -q --tb=short`
ran real Dapr but **failed** with RESEARCH_OUTPUT_INVALID (15.02 seconds).
The same unchanged test, executed from the detached `7926350` baseline with its own
source/test PYTHONPATH and the same isolated stack, reproduced that failure
(15.07 seconds). No real-Dapr acceptance is claimed, and the cause remains unresolved;
baseline reproduction does not waive it. The candidate pin was absent in this legacy
workflow control. Both adverse test runs are retained; no paid operation was involved.
The owned Dapr/forwarder/PostgreSQL processes were stopped afterward.

This addresses the targeted source defect with positive/negative Runtime evidence.
It does not turn the review HOLD into acceptance: successful Dapr/continuation,
ready-state hosted Foundation and independent cross-boundary QA remain required.
No Phase 2B activation, merge, deployment or issue closure is authorized.

The linked owner review is independent **design** challenge of proposal `e4d8230`.
Implementation testing and the failure analysis here are author self-challenge,
not an independent implementation QA verdict. Before any activation, obtain
independent Research Intelligence, Evidence & Independent Evaluation and Product &
Platform review against false acceptance/refusal, current source authorization,
replay and #169 integration. No additional agent/model stage was introduced.

Phase 2B must supply approved, attributed and current feasibility from #169,
positive authorized acquisition/new synthesis/fresh independent review fixtures,
all publication vetoes, full relevant isolated integration/continuation evidence
and the separate activation decision. A new default pin must not be emitted until
those gates pass. Paid semantic study, deployment, merge and owner acceptance stay
separately authorized. Rollback is source rollback; no schema/data rollback or
historical receipt rewriting is needed. Keep a reader for any opt-in checkpoint
that must continue; older source safely rejects the unsupported optional pin.
