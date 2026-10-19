# Cluster 6 engineering checkpoint — incomplete

> Historical checkpoint, superseded by [the integrated continuation report](cluster6-engineering-report-v0.2.md). Original evidence and limitations below are preserved.


19 October 2026. **This revision does not deliver the full authorized Cluster 6
assignment. Do not merge or present it as demonstration/acceptance ready.** Routine
implementation remains authorized. Financial approval is a separate prerequisite
for future paid execution, not an explanation for unfinished application code.

Baseline `sj-integrated`: `50c993b770118c5124ed220497e159438381cc56`.
Feature branch: `feat/cluster6-conversational-intelligence`.
Design preservation: `3af5ac787a91a8f4ebe23c11f132b8e769e2d236`.
Source/test checkpoint: `db5d3490128eb83c48ecb07d4f03e22de5e41672`.
Subsequent evidence-only commit contains this report and index/matrix updates.
No push, PR, merge, integration/main change, deployment or hosted CI.
Pre-existing Atlas modification remains unstaged and untouched.

## A. What works

Dormant reusable components, exercised through direct unit/integration tests:

- Bounded versioned context/outcome/answer-review/child-scope contracts; zero/plural
  outcomes, acyclic dependencies, original-turn binding, evidence-reference
  restrictions and cumulative fingerprints including opposing evidence.
- Versioned model-port understanding and independent actual-final-text review.
  Proposals confer no dispatch/mutation authority. No keyword router, second
  Intent Formation Agent, supervisory framework or alternate workflow engine.
- Assurance candidates with material-objection veto, exact question/text/context/
  receipt binding, required qualifications, revalidation and expiry checks.
  Application-owned fixed forms avoid model review. Candidates are **not** release
  authorization; service-level serialized release remains unimplemented.
- Owner-private PostgreSQL threads, immutable original expressions and content-free
  terminal receipts; duplicate keys, payload conflicts, CAS, concurrency, close,
  bounded history, conservative edit-fence denial and controlled lifecycle purge.

**No working conversational product journey yet.** `PostgresConversations.append()`
records terminal `FAILED/UNAVAILABLE` because this foundation admits no execution
configuration. No new endpoint exposes these adapters.

| Increment | Actual state |
| --- | --- |
| 1. Foundation | Partial backend contracts/storage/lifecycle. Product service/API/UI, IAM/rights/restore, full lifecycle and execution admission missing. |
| 2. Answers | Dormant understanding/reviewer/assurance components. Context assembly, durable Runtime, persisted release and calibration missing. |
| 3. Focused research | Scope value object only. Research admission/input/evaluation/completion, historical execution and parent-path exclusions missing. |
| 4. Integration/finance | Not implemented. C5 and financial controls unchanged; no funded conversational composition. |
| 5. Product verification | No browser journey, real-model study or owner acceptance. |

## B. Architecture and compatibility

- `src/pib/core/conversation.py`: provider-neutral proposals/manifests/review binding
  and separate child evaluator target. Core depends only on Core.
- `src/pib/agents/conversation/semantic.py`: `conversation-understanding-v0.1` and
  `conversation-answer-review-v0.1`. Caller must supply durable, screened,
  aggregate-funded model composition; none is bootstrapped.
- `src/pib/application/services/conversation_assurance.py`: assurance/fixed-form
  helpers, without publication or owner mutation authority.
- `src/pib/persistence/conversations.py`, `src/pib/adapters/postgres/conversations.py`:
  internal storage, not standalone IAM/source-rights boundaries.
- Append-only `migrations/0036_conversation_foundation.sql`: threads, turns,
  expression bodies and retention audit. Extends controlled purge, transfers existing
  named EXECUTE grants and preserves PUBLIC denial. No new IAM action/role membership.

Retention maps to the existing approved pilot history policy in
[section 7](../architecture/user-understanding-phase2-review-and-phase3-handoff-v0.1.md),
capped by briefing lifetime. Future factual/private derivatives must additionally
honor every dependency deadline/generation. Generated answers/private learning
context are not persisted here. Provider/backup/restore guarantees remain unverified.

No historic SQL, frozen corpus, Agent #1, C5 semantics, parent research, C4 quarantine
or immutable briefing history changed. No dependency added. Workbook inspected
read-only: Capability Register rows 21, 23, 24, 59, 60. Unchanged SHA256
`913098ff017da6213a960b09a48535b741fbe8e419349d6c2ee681ac432292cf`.
RES-05/07/08 remain Partial; these components do not close them.

## C. Verification and adverse results

[The original 28-scenario matrix](cluster6-gate-a-scenarios-v0.1.md) preserves every
expected/prohibited outcome and maps actual component evidence for each ID.
**Every complete integrated scenario remains NOT RUN.**

Environment: Windows, Python **3.11.9** (`.venv-ci`), disposable PostgreSQL
**17.6-alpine**, 256 MB/one CPU, synthetic owners and fixed model outputs. No DEV
database/service/account/provider/ledger used. No Dapr/browser execution. The new
ephemeral database uses no persistent volume and is stopped/removed after checks.

| Command/check | Actual result |
| --- | --- |
| `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_conversation.py tests/unit/test_boundaries.py -q` | PASS: 30 (29 new component cases plus boundary regression). |
| `.venv-ci/Scripts/python.exe -m pytest tests/integration/test_conversations.py -q`, isolated `PIB_TEST_POSTGRES_DSN` | PASS: 6, 11.00 s. Includes two-connection purge/late-insert race with observed advisory-lock wait. |
| `.venv-ci/Scripts/python.exe -m pytest tests/integration/test_conversations.py tests/integration/test_final_briefs.py tests/integration/test_integrated_research_storage.py tests/integration/test_evidence_lifecycle.py -q` | PASS: 40, 70.48 s. Conversation collection then contained four tests; two additional CAS/purge-race cases subsequently passed in six-test run. |
| Fresh isolated version-35 database, named worker grant, migrate 0036, privilege checks and worker invocation | PASS: new entry executable, old entry denied. Full fresh migrations also passed in PostgreSQL tests. Not fresh-clone application readiness. |
| `.venv-ci/Scripts/python.exe scripts/verify.py fast --part python`, final rerun | PASS: Ruff lint/format, mypy 217 files, 1,867 passed/5 skipped/2 warnings; Development corpus inspection 34 scenarios. |
| `git diff --check` | PASS. |
| `.venv-ci/Scripts/python.exe scripts/check_onboarding_readiness.py` | PASS: 4,459 tracked paths, 1,357 relative links; five existing reviewed non-secret patterns and 40 copied-source links. Working-tree scope only. |

Preserved adverse result: first Python FAST run had **1 failed, 1,864 passed,
5 skipped, 2 warnings**. `test_production_dependency_boundaries` rejected the new
Core-to-Runtime fingerprint import. Changed to the existing Core function; focused
boundary and complete Python FAST rerun passed. No benchmark weakened.
Five skips concern existing POSIX/Linux ACL/descriptor tests on Windows. Two existing
warnings concern deliberately malformed final-brief serialization fixtures.
The unrelated `.venv` reports Python 3.14 and was not used for verification.

Not run: frontend checks (no frontend changes), Dapr/runtime, full INTEGRATION/FULL,
browser, real DEV IAM allow/deny, fresh-clone startup, provider schema compatibility,
semantic evaluator calibration, real-model studies or owner acceptance. No Holdout
inspected. Deterministic fixtures do not establish semantic quality.

## D. Independent review

[Implementation review](cluster6-implementation-review-v0.1.md) records three
separately executed reviewer agents across all five lanes, findings/fixes, hashes
and limits. Major component defects were corrected and rereviewed. No remaining
Critical/Major identified **within dormant scope**. Missing integration still needs
independent review; these are not human CODEOWNER/security or merge approvals.

## E. Finance

New external model/provider/tool calls: **0**. New settled spend: **$0**. New unknown
charges: **0**. No old reservation reconciled/released, ledger reset or C5/C4 balance
transferred. Hosted CI/deployment/cloud resources: none initiated. Local machine
compute/electricity not metered. Cluster 6 allowance: **none authorized**; unspent
amount not applicable.

An executable costed semantic study is **not yet prepared**. It needs the actual
Runtime/child/financial/product composition first. Later proposal must pin providers,
models, tariffs, scenario/calibration calls, privacy and terminal assurance envelopes,
one inclusive ceiling, ledger identity, uncertain-charge stop conditions and expected
evidence. Do not request or dispatch against an unspecified envelope.

## F. Demonstration and acceptance

No successful Cluster 6 demonstration is available. Browser verification **NOT RUN**;
mocked API checks were not substituted. Existing startup remains in
[developer setup](../onboarding/developer-setup.md): authorized personal DEV setup,
`.\scripts\local-dev.ps1 up`, normal sign-in. That starts existing PIB; it does not
expose the dormant conversation components.

Missing journey: Brief Inbox thread creation/reload and finite display leases;
multi-turn context/clarification; reviewed answers; exact-scope child results;
consent-aware C5 handoffs; aggregate finance; duplicate/restart/cancel/expiry paths;
integrated browser verification. Calibration, governed real-model study and owner
manual demonstration remain separate acceptance requirements.

## G. Integration recommendation

**NOT READY for full Cluster 6 PR, merge or demonstration.** Preserve this local
checkpoint and finish the already-authorized engineering, followed by independent
review and integration verification. No routine increment approval is needed.
Later owner decisions: separately costed paid-study ceiling, hosted-CI authorization
before a triggering push/PR, and formal manual demonstration/acceptance. No new
infrastructure/IAM/retention change has been shown necessary. Missing live activation
prerequisites must fail closed. No uncontrolled fallback should be introduced.
