# Issue #107 ? Task Privacy v0.2 offline completion

19 October 2026. Branch `feat/cluster6-conversational-intelligence`; starting HEAD
`b89bacf`, including merged Cluster5 ancestor `50c993b` and typed correction
`c13d810`. Implementation commit `15d6e0f`. [Issue #107](https://github.com/suyog19/personalized-information-brief/issues/107)
was read in full; this report records the bounded offline assignment only.

## Correction and behavior

The confirmed mismatch was a task-purpose policy without explicit, authenticated
public-research/private-task/shared-context distinctions. Its conservative prose
could be applied to research attribution as though it were durable personal memory.
This does **not** establish what precisely triggered the historical
`THIRD_PARTY_PRIVATE` denial. That denial and its original evidence remain intact.

[Task Privacy v0.2](../contracts/task-privacy-v0.2.md) now supplies authority-backed
assessment context to the independent reviewer. Eligible public findings, authors,
affiliations, citations and relevant published professional contact are explicitly
permissible; publication or URL reachability never exempts private records, leaked
sensitive information, credentials, payment information or malicious instructions.

Application readers issue classifications only after existing owner/resource and
source-rights checks. Public classification requires the exact admitted original
Internet observation and live permit with acquisition provenance, licence and
attribution. Legacy/default-PUBLIC/URL-only claims stay UNKNOWN. Shared revisions
come through their existing rights-revalidating owner. Existing non-sensitive owned
task records are distinguished from unverified narrative; no sensitive-private
provider processing, private connector or new sharing capability is added.

All nested narrative remains screened. Mixed focused input is partitioned at exact
admitted source/World records, preserving every field; it is never labeled public
wholesale. Technical references retain their prior exact-record projection and
provenance. Authorization, acquisition/rights, provider eligibility, task privacy,
release/audience and User Knowledge admission remain independent. Model DENY,
uncertainty, malformed/unavailable review and factual-review objections remain vetoes.

| Component | Change |
| --- | --- |
| `src/pib/memory/task_privacy.py` | Frozen internal classifications, purpose/scope metadata, authority-backed helpers, complete document integrity and cache-safe boundary validation. |
| `src/pib/adapters/model/local_knowledge_privacy.py` | Purpose-specific task prompt, strict typed decision v0.2, policy-bound operation/cache identity and content-free fixed diagnostics. Conservative User Knowledge prompt unchanged. |
| `src/pib/application/services/conversations.py` | Classifies exact admitted source parts and owned task records after existing authorized evidence reads. |
| `src/pib/bootstrap/research_execution.py` | Separates admitted original research and shared revisions from the rest of focused input without removing evidence; existing rights/IAM revalidation retained. |
| Conversation/focused/product Runtime bootstraps | Attribute task-privacy v0.2 capability; existing in-flight version bindings are not silently upgraded. |
| Tests and onboarding/status/architecture | New Development control vectors, public-source integration fixture, explicit legacy-freeze compatibility checks, versioned contract and evidence. |

No database migration or persisted resource/schema conversion is required. Typed
privacy document/prompt and decision move to v0.2; raw task prompt moves to
`local-task-privacy-v0.2` while its output fields remain unchanged. The original
User Knowledge EXCERPT/NARRATIVE prompt hashes exactly match merged Cluster5.
Historical evaluation runners, manifests, corpora, criteria and approvals remain
unchanged; their real dispatch entries still reject stale frozen inputs.

## Verification

Final FAST: Ruff/format/mypy PASS; Python **2017 PASS / 5 Windows platform skips**;
Development corpus inspection PASS; Vitest **134 PASS** and TypeScript/Vite build
PASS. PostgreSQL readiness **21 PASS**, C5/private-research regressions **9 PASS**.
The targeted 277 units and reviewer's 70 tests overlap the final FAST collection;
counts are not additive.

See [content-free execution evidence](issue107-task-privacy-evidence-v0.2.json).
Fixture results establish enforcement and wiring, not actual model classification.
The positive public vectors include papers, news, affiliations, professional work
contacts and aggregate medical research. Negative/adversarial vectors include
nested secrets/cards, public leaks/doxxing, private owner status, forged public tags,
URL-only claims, mismatched/expired/revoked permits, unsupported processing/audience,
old review versions and cached-boundary tampering.

The disposable PostgreSQL journey exercises application/service persistence,
conversation understanding, independent actual-answer review, explicit child
admission, original observations, child research/evaluation, durable replay, original
ledger identity continuation and source revocation. All model/tool responses and
identities in these new tests are **synthetic and explicitly labeled**. This is not
fresh real-IAM/browser/Dapr-sidecar or live-source/model evidence.

Original failing scenarios remain: old typed/deterministic cases execute under the
new version; historical model-denial receipts are unchanged; public-research DENY
fixtures prove no new classification bypasses the independent veto. The 28 Gate A
requirements and their pending semantic/manual classifications remain unchanged;
a scoped Issue107 verification addendum links this evidence to them.

Adverse results are preserved locally: initial version-transition assertions and an
expired World fixture were corrected without weakening negative cases. The first
broad FAST run had 2014 PASS / 3 FAIL / 5 SKIP: all three were historical C5 freeze
helpers expecting the active v0.1 prompt. Test-only exact archived reconstruction
now proves old prompt/request/manifest integrity and continued dispatch refusal;
29 targeted C5 study tests pass. A subsequent lint-only stop on the archived string
format was corrected without changing its bytes. Final results are recorded in the
linked evidence, alongside the final independent review disposition. The final full
FAST log contains passing results for every component; PowerShell reported wrapper
exit1 after formatting npm stderr notices as `NativeCommandError`. A direct child-
exit capture of the web-only verification separately confirms those final commands;
this is recorded rather than treating the wrapper result as an unqualified exit0.

## Independent review

Separate reviewer `/root/issue107_security_review` read the issue and challenged the
production diff, trusted classifications, sensitive public content, provider scope,
User Knowledge separation, cache behavior and frozen-study compatibility. A Major
cache-consistency finding was fixed: boundary consistency now precedes cache lookup
and frozen boundaries participate in the digest. Adversarial cached-permit tests
cover it. Reviewer independently executed 70 tests (PASS), reviewed the final exact
archived reconstruction and contract, and returned **PASS: no unresolved Critical
or Major findings**. This is independent implementation/security review, not semantic
calibration or owner acceptance.

## Financial and acceptance limits

New paid calls/tools: **0**. New expenditure: **USD0**. Original ledger, receipt and
unrelated Atlas modification are byte-identical to opening hashes. No historical
reservation was released, duplicated, reset or amended. The original stopped study
still records 4 known privacy calls, 18,804 input / 467 output tokens, USD0.042278
metered estimate, no unknown-charge exposure, and USD4.89216 retained gross exposure
against USD5 (USD0.10784 aggregate headroom). These are preserved historical records,
not new invoice settlement or permission to reuse stale version bindings.

**Verdict: READY for the bounded offline engineering correction.** Issue #107's
policy and integration defect is technically corrected and independently reviewed.
A separately controlled real-model calibration is the next semantic step, subject
to valid v0.2 study bindings, original stopped-ledger reconciliation and enforced
cumulative exposure within USD5. No paid execution is recommended through the stale
study approval. Actual public/private model discrimination remains unverified;
the old denial's exact trigger remains unknown. Cluster6 semantic/browser/owner
acceptance remains BLOCKED as recorded in the existing matrix. Do not close Issue107
or declare Cluster6 accepted on this offline evidence.
