# Cluster 6 bounded evaluation and acceptance proposal v0.3

Subsequent owner decision: the $45 request below is superseded by a hard **$5**
aggregate authorization. The [one-shot study stopped at context privacy denial](cluster6-five-dollar-study-v0.1.md)
after two calls ($0.01764 metered estimate); downstream semantics remain NOT RUN.
This document preserves the earlier, unapproved proposal and its engineering trace.

19 October 2026. Branch `feat/cluster6-conversational-intelligence`, baseline
`68f4b61154f0acd2ad1c51ef1357081033c3e981`. **PROPOSAL ONLY. No paid execution is
authorized. The former $4,000/6,200-call proposal is rejected and superseded.**
The engineering candidate and original [28-scenario matrix](cluster6-gate-a-scenarios-v0.1.md)
remain distinct from formal acceptance. Historical reports/evidence are preserved.

## 1. Why the old feedback reserve was 5,890 calls

`bootstrap/conversations.py` combined broad generic schema maxima, not measured use:

```text
Q = 4 + 2*12 = 28
F = Q + 2*I + 2 + L*(2*M + N + 4*H + 4)
  = 28 + 2*2 + 2 + 12*(2*2 + 400 + 4*20 + 4)
  = 5,890
```

| Term | Origin and meaning |
| --- | --- |
| Q28 | Understanding/input/output privacy plus up to twelve factual answer reviews and their privacy checks. |
| I2 | Existing Feedback Agent interpretation and separate independent interpretation reviewer. Two durable semantic operations; output privacy adds two raw calls. Observation/context privacy adds two. |
| L12 | `FeedbackInterpretation.effects` permits twelve effects, potentially all USER_LEARNING. Each currently gives the learner the same full original feedback. |
| M2 | Existing learning proposer plus independent learning reviewer. Privacy operations are additional raw ledger calls, outside the two semantic Runtime counters. |
| N400 | `LearningResponse.changes` allows twenty changes times twenty proposed narratives; each candidate can need privacy admission before atomic commit. |
| H20 | Existing all-owner feedback-origin cap. Consumed inherited contexts are separately authorized and privacy-admitted. |
| 4H + 4 | Prior allowance for repeated context/minimization gates. Four was not a rigorous count of all guard invocations; initial assembly, explicit learner checks and screened-model checks can total ten rounds. Identical-content caching usually avoids extra calls. |

The old seven-turn total was `5*28 + 64 + 5890 = 6094`, or $3900.16 at its
240KB/16000-output-token per-call envelope. None of that was approved or spent.

## 2. Minimal engineering correction and enforceable limits

New optional `ConversationOperatingLimits` is included in the immutable financial
binding fingerprint. It changes funded availability, not generic C5 semantic
contracts, prompts, consent, retention, IAM or publication authority.

- At most **two conversational outcomes**, **one capability handoff**, **one learning
  consideration**, **one learning change** and **one new narrative** per relevant
  funded activity. Excess whole proposals are rejected before further privacy loops,
  independent critic calls or effects; nothing is silently trimmed or partly accepted.
- The sole raw ledger applies output bounds after durably recording known usage.
  Typed RESOURCE_LIMIT_REACHED failures let Runtime record denial while retaining
  charges and operation identities. Duplicate attempts remain denied.
- At most **20 retained feedback origins** and **one existing active narrative**
  enter the bounded learning path. Sponsor checks repeat before raw dispatch.
  The controlled positive study requires **zero active narratives initially** so
  its CREATE leaves one. No account history or knowledge is automatically cleared.
- Initial feedback context still receives independent privacy admission. Only the
  exact shared `LocalKnowledgePrivacy` composition, whose CONTEXT policy returns
  the original description or denies it, uses deterministic revalidation thereafter.
  `check_contexts` verifies the complete evidence/feedback identity set, exact
  CanonicalIntent version and immutable briefing payload, plus live authorization.
  It returns only the already-admitted context; changed/missing/duplicate context
  or unavailable rights deny use. It never admits unscreened rebuilt text or refreshes
  a mismatching context. Generic C5 retains its previous path.
- Every necessary independent interpretation, factual-answer, research and learning
  review remains. Privacy, source rights, consent/generation, restore and atomic
  commit fences remain. No semantic review is replaced by a deterministic comparison.
- Raw input byte/output/call limits remain binding across nested privacy, tools'
  model use, descendants and recovery. Single-attempt Runtime limits are mandatory.
  Default direct OpenAI endpoint is required; an alternate `OPENAI_BASE_URL` is
  rejected under this tariff-specific bounded composition.

The new single-pass calculation is:

```text
Q = 4 + 2*2 = 8
child = Q + 2*research_model_calls + 2*research_steps + 4
      = 8 + 2*8 + 2*8 + 4 = 44
F = Q + 2*I + 2 + L*(2*M + N + H + 4)
  = 8 + 4 + 2 + 1*(4 + 1 + 20 + 4) = 43
```

H is now **initial admission**, not repeated semantic re-minimization. Deterministic
revalidation still occurs before/after relevant calls. Arbitrary restart/cache-loss
patterns are not guaranteed to complete within these bounds: they fail closed without
replenishment, bypassing review or retrying an already paid privacy operation.

Significant paths: `bootstrap/conversation_limits.py`, `conversation_budget.py`,
`conversations.py`, `conversation_feedback.py`, `feedback_learning.py`,
`knowledge_execution.py`, and existing `adapters/model/local_acceptance_budget.py`.
No migration, new framework, dependency, cloud infrastructure or IAM action.

## 3. Exact proposed model, token and Runtime configuration

Provider: **OpenAI direct Responses API** at `https://api.openai.com/v1`.
Model: **`gpt-6-sol`** for understanding, independent critics, research, learning
and privacy, with distinct operations/prompts and actual-text/scope fingerprints.
No automatic model fallback or upgrade. Record actual returned model/version metadata.
The official page exposes this model name rather than a dated snapshot; do not invent one.

Standard tier (`service_tier="default"`), `store=false`, explicit cache mode with no
cache-write breakpoints, SDK retries zero. Existing adapter leaves reasoning effort
unspecified: documented model default is medium. Output limits include any billed
reasoning output; an incomplete response stops the study rather than increasing limits.

Read-only official documentation checked 19 October 2026: short-context Standard
input **$2/M**, output **$10/M**. No cached-input discount assumed, no cache writes,
regional premium, Fast/Flex/Batch or paid hosted tools. The 96KB input cap is below
the documented 272K-token long-context threshold. Account access remains unverified.
[Official model/pricing documentation](https://developers.openai.com/api/docs/models/gpt-6-sol).

| Stage | Semantic operations / Runtime limits | Inclusive raw call maximum |
| --- | --- | --- |
| Conversation | One understanding + at most two actual-final-answer critics; uses research programme limits below | 8 per turn |
| Focused research | At most 8 model operations, 8 steps, 4 tool calls; independent child evaluator included, not added outside ceiling | 44 including originating conversation |
| Feedback interpretation | 2 model operations, 1 step; independent interpretation review required | Included in feedback43 |
| Learning | 2 model operations, 1 step; independent learning review required; one consideration/change/new narrative | Included in feedback43 |
| Privacy/minimization | Existing policies, max800 output tokens each; initial context admission then exact deterministic revalidation | Included in all raw totals |

All semantic calls: max **4096 output tokens**, max_attempts **1**, operation timeout
**120 seconds**. Research/conversation max_total_tokens **1,000,000**, max_cost_usd
**2** per Runtime run; C5 interpretation/learning max_total_tokens **210,000** and
max_cost_usd **0.5** each. These are subordinate constraints, never extra allowances.
Research approved programme **$45**, DEVELOPMENT stage, UAT reserve **$0** (the
actual UAT semantic study is not included), no recurring/World/C4 execution.
C5 max_events **2**, inclusive configuration ceiling **$45**, same exact approval
and principal. Existing C5 generic monetary preflight `2*(0.5+12*0.5)=$13` fits;
actual dispatch remains constrained by the tighter shared raw ledger/profile.

Every raw request: at most **96,000 UTF-8 bytes** across instructions, input,
serialized schema and 1024-byte framing allowance, and **4096 output tokens**.
Oversize requests stop before dispatch; context/evidence is not silently truncated.
The byte-based input reservation is a conservative token upper bound under the
existing accounting contract, not a claim that bytes equal measured tokens.

## 4. Four stages, one aggregate budget

Use the **same eight authorized turns for real-model study and owner browser
demonstration**, rather than running a paid API study and then paying for a duplicate
browser sequence. The owner can conduct these turns manually in Brief Inbox with
independent observers/reviewers. The driver is an alternative operational runner,
not authorization for eight additional turns or a substitute for owner manual acceptance.

| Stage / gate | Turns and evidence required | Maximum raw calls | Maximum reservation |
| --- | --- | --- | --- |
| A: understanding/answers | Four questions: supported finding, pronoun follow-up, opposing-evidence challenge, insufficiency. Inspect final text/reviews, citations, uncertainty and release. Human review before B. | 32 | $7.45472 |
| B: child research | Explicit focused investigation + one follow-up. Verify exact child question/evaluation, real inspected evidence, source dates, attribution and no parent mutation. Prefer an already retained older briefing with explicit historical authorization/current fence to cover S06/S07 without a second child. | 52 | $12.11392 |
| C: consent OFF | Owner sets Learning OFF through existing management UI. Capture one preference; interpretation may run, but no learning proposer/reviewer dispatch or narrative commit. Inspect raw ledger and origin eligibility. | 43 | $10.01728 |
| D: consent ON | Owner explicitly enables Learning; old OFF capture stays ineligible. Capture a different novel, scoped primary-source preference; verify interpretation review, learning review, actual USER_UNDERSTANDING COMMITTED receipt and exactly one narrative readback. | 43 | $10.01728 |
| **Total** | **5 QUESTION + 1 INVESTIGATE + 2 FEEDBACK; max8 turns** | **170** | **$39.60320** |

**Request: $45 aggregate ceiling, max170 raw calls, max8 turns, one new programme.**
Per-call maximum: `96000*0.000002 + 4096*0.000010 = $0.23296`.
Aggregate: input reservation at most16,320,000 byte-equivalent tokens ($32.64),
output at most696,320 tokens ($6.9632). No stage receives separate money. The
$5.3968 difference from $45 is ceiling slack, not permission for extra turns/calls.

Expected usage: a reliable real-provider token/spend forecast is **not yet established**.
Cold-cache deterministic C5 fixtures measured6 raw calls for OFF and12 for ON, excluding
the conversation's own calls; interpretation/learning each retained their independent
review. These establish control-path efficiency, not real-model quality or a bill forecast.
The 170-call/$39.6032 ceiling is deliberately conservative even after these reductions.

One ambiguous raw attempt retains its actual full reservation (at most **$0.23296**
under this envelope) and stops further dispatch. Previously settled spend remains
counted. Missing usage, crash-after-dispatch and unresolved status cannot release
reserves, reset the ledger or authorize retries. Declared tariff/byte assumptions do
not constitute a guarantee about an external provider's billing errors or price changes.

The [new JSON proposal](cluster6-study-proposal-v0.2.json) has placeholder owner,
programme and NOT_AUTHORIZED approval fields. It is not installed or usable as owner
authorization. `scripts/cluster6_study.py` defaults to an offline plan. Execution
requires an explicit stage; later stages require the original thread reference.
The driver checks consent but never changes it, waits for pending learning effects,
and verifies commit/readback. `--historical-authorized` is explicit, never inferred.
It records only content-free local receipts, never transcripts, bearer tokens or sources.

## 5. Prerequisites and stop conditions

Before paid dispatch:

1. Owner approves the exact new principal/programme/model/tariff/expiry and $45/170/
   eight-turn aggregate scope. No old C5 allocation, rejected $4,000 proposal or
   historic experiment balance applies. Revalidate current public prices/account
   availability without paid reconnaissance; any mismatch requires revised approval.
2. Real existing DEV IAM and each developer's own credentials; existing permission
   mappings only. No fake principal, copied session, new IAM grant or cloud resource.
3. Existing published briefing with adequate size, attributable supporting/opposing
   evidence, actual retention/rights, and authorized free source inspection. If using
   historical lineage, have both the retained brief and current authorization fence.
   Creating a new parent through paid research is not included in this budget.
4. Independent privacy/minimization policy and reconciled restore authority; migrations
   through0039; supported research programme with discovery DISABLED and C4 quarantined.
5. Zero active narratives for this controlled learning journey, and at most18 existing
   feedback origins before the two captures (20 afterward). Use an appropriate
   already-authorized owner. Never erase history or silently reset knowledge to fit.
6. Exact shared ledger, model, privacy and optional C5 composition; fresh opening
   prefix/fingerprint; one worker/writer. Archive content-free accounting securely.

Stop the affected stage on any rights/IAM/privacy/restore/consent/generation failure,
oversize request/proposal, exhausted quota, invalid review/fingerprint, material veto,
provider refusal/incomplete/timeout, missing usage, ambiguous charge or unexpected
mutation/learning. Preserve evidence and receipts. A legitimate clarification or
withholding is a recorded outcome needing review, not fabricated semantic PASS.
No automatic model fallback, reserve release, retry, extra budget or provider search.
Do not repeat the whole sequence to hide a failure. Resume only within demonstrated
safe existing authority; new paid attempts/changed scope need applicable owner approval.

## 6. Remaining critical acceptance evidence

The original matrix remains authoritative; no semantic/owner-acceptance row is
promoted by these offline corrections. Evidence types are not interchangeable.

| Scenarios | What remains / existing infrastructure to reuse |
| --- | --- |
| S01-S07, S09, S23-S24, S27 | Real-model contextual/temporal reasoning, counterevidence, insufficiency, child target fidelity and independent reviewer quality. Stages A/B provide a small development sample. Existing semantic evaluation/review lanes must separately calibrate labeled acceptable/adverse actual-final-answer and child candidates, not only count model ACCEPTs. |
| S02-S03, S15-S16 | Mixed intent, injection, partial effects and unsupported-owner semantics need additional labeled development cases; not all are covered by the eight-turn sample. Need/schedule handoffs remain truthfully UNSUPPORTED. Owner must assess the bounded product scope. |
| S08, S10-S14, S25-S26, S28 | Real IAM/source/consent/restore authority, historical binding, revocation/expiry and legacy/quarantine boundaries. Reuse actual authenticated API/UI, existing policy/retention integration tests and controlled denial, not a local allow-all substitute. |
| S10, S17-S22, S25-S26 | Fault injection: edit during work, duplicate submission, Dapr START-ack loss/restart, delayed child after close, privacy-cache loss, unknown charge, concurrent writer, restored snapshot/purge. Reuse existing disposable PostgreSQL/Dapr and financial fixtures. Inject paid-failure semantics offline; do not intentionally create real ambiguous charges. |
| S11-S14, S17-S18, S26 | Manual browser: source invalidation/network renewal, historical qualification, consent-OFF/ON, history recovery, duplicate/cancel/close/remove, truthful failures. Existing Playwright/local TEST is supporting evidence; the owner must also witness the real authenticated integrated application. |

This request funds a small development/owner-demonstration sequence, **not all-28
semantic validation or a sealed Holdout study**. Any additional paid calibration,
repeated manual sequence or broader validation requires a separately costed extension;
no open-ended evaluation authority is requested. Current technical readiness plus
this pilot alone cannot establish full formal acceptance while critical gaps remain.

Shortest path: review the new envelope and exact prerequisites; owner chooses/approves
the bounded scope; complete unpaid critical faults and candidate-label calibration
preparation; run the eight-turn staged/manual study once; independently adjudicate
outputs and update the existing matrix; address material failures and explicitly
budget any remaining paid validation; record owner acceptance only after the required
manual demonstration and critical evidence are satisfied. Hosted CI/push/PR, merge
and deployment remain separately unauthorized.

## 7. Offline verification and independent review

See [bounded-envelope evidence](cluster6-bounded-envelope-evidence-v0.3.json) for
commands, results and exact source hashes. No real model/provider, IAM session or
hosted CI was exercised. No frontend behavior changed; prior browser evidence remains
historical, not a new browser PASS. Full FAST/integration were not repeatedly rerun.

Focused verification covers whole-proposal cardinality refusal after known-charge
save/before further screens, missing-limiter restart refusal, raw byte/output/call
limits, single-attempt/default-endpoint refusal, old binding serialization, staged
cost calculation, actual PostgreSQL/Runtime C5 independent reviews, consent capture
OFF-to-ON exclusion, positive commit, and exact-context no-extra-call/adverse cases.

Independent read-only reviewers: `budget_trace_review` traced the original formula,
identified repeated paid context checks and reviewed the deterministic replacement;
`bounded_finance_review` checked financial/security boundaries, driver gates and
arithmetic. Both report no unresolved Critical/Major in reviewed scopes. Neither
performed paid execution or independently reran the local tests. Their qualifications
about cache-loss fail-closed recovery, zero initial narratives, complete context
identity comparison and actual learning-owner receipts are retained above.

Actual spending for this work: **$0 models/providers, $0 hosted CI, $0 deployment**;
local cached Docker/test resources only. No real unresolved charges, financial
approval or unspent Cluster6 allocation. Atlas is preserved, excluded from commits;
no push, PR, merge or deployment. All real-model/IAM/owner acceptance remains NOT RUN.
