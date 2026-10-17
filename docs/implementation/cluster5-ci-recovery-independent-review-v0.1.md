# Cluster 5 PR90 unpaid CI recovery independent review v0.1

17 October 2026. Separate reviewer `/root/independent_reviewer`. Reviewed original
hosted head `2f731f39ad0aeee6307855752d9abc7e1d0e006e` and local corrections through
`2174aa39cd1190916928f4467704c31e351cd8f8`, including role-only commit
`e8dcf7865023b070f9b75023291560225c308905`. This reviewer made no provider call,
financial mutation, source correction, service mutation or test rerun during this
recovery review. Read-only examination includes owned Docker evidence.

**APPROVE the restricted-role harness correction and test-only exception observer.
Do not approve all three original failures as resolved, another hosted cycle, or
merge.** The original partial-launch 503 remains unresolved. A separate exact-hosted
ordered-run A6 readiness failure is an additional verification blocker. Passing
other checks does not erase either failure.

## Confirmed role failure and bounded correction

Original Foundation run 39037532798 reported 461 PASS/3 FAIL. Original hosted errors
masked the underlying psycopg exception. Fresh isolated reproductions preserved
exception context and independently inspected logs establish `UndefinedObject`,
SQLSTATE `42704`, at:

- `test_feedback_learning.py:271`: fixture `GRANT USAGE ON SCHEMA pii TO pii_app`,
  before the application feedback call.
- `test_lifecycle_acl_upgrade.py:63`: post-migration
  `has_function_privilege('pii_app',...)` inspection.

The disposable vanilla PostgreSQL cluster lacks `pii_app`; DEV initialization creates
it, while C5 migrations condition their grants on its existence. This establishes a
missing harness precondition in reproduction. It does not recover the original
hosted SQLSTATE or show that migration 0035 widened privileges or failed to execute.
Original failures and local negative controls remain preserved.

The five-line `start_runtime_tests.sh` correction creates that role after owned
database creation and before migrations, with `NOLOGIN NOSUPERUSER NOCREATEDB
NOCREATEROLE NOREPLICATION NOBYPASSRLS`, and `ON_ERROR_STOP=1`. It adds no credential,
membership, blanket grant, production IAM change or migration. Unexpected existing
role/setup errors fail rather than being accepted or promoted. Specific grants
remain the responsibility of existing migrations and the test's pre-C5 fixture.
Reported catalog witness has all six role flags false and lifecycle membership false.
Both original role-dependent tests pass after this precondition is supplied.

## Original partial 503 and diagnostic preparation

The original partial case failed its initial research launch 202 assertion with 503,
before final composition/fidelity assertions. Its uploaded worker log is empty and
the hosted disposable database was removed. The exact failing await and exception
are unrecovered. Admission, durable Runtime creation, outbox delivery and the
post-start read are distinct possible boundaries. Expected dispatch PortError is
already caught after durable acceptance, and SDK worker startup already waits for
stream readiness. Neither an SDK defect nor a read race has been established.

Historical timing near A13-owned sidecar replacement and an actor-rebalance warning
is a lead only; approximate cumulative JUnit timing is not causal proof. Isolated
partial/module passes and twelve concurrent 202 launch responses do not establish
resolution, completed-outcome correctness or general reliability. No sleep, retry,
broader production exception suppression or weaker 202 assertion is justified.

The committed observer monkeypatches only the affected test module's
`ResearchApplicationService.start`. It preserves arguments, return value and original
exception identity, including when diagnostic printing fails. It logs bounded class
names, validated five-character SQLSTATE and source-relative `src/pib` frames through
at most six cause/context exceptions, without messages, arguments, locals, request
payloads or credentials. Three deterministic tests cover success, masked context
privacy and observer-output failure. The inner diagnostic guard suppresses only
observer failure; the original launch exception is bare-raised. No production/API
behavior or expected result changes. This is preparation for a potentially separately
authorized diagnostic continuation, not a behavioral repair or spending approval.

## Distinct A6 failure in exact-hosted ordered verification

Read-only inspection of owned exact stack evidence shows
`test_A6_simultaneous_resumes_one_transition` failed its fixture's 30-second readiness
assertion before the test body. Its worker log is empty. Exact file timestamps:

| Evidence | UTC timestamp |
| --- | --- |
| Worker log creation | 14:40:11.642041567 |
| Eventual ready marker creation | 14:40:43.079597301 |
| Sidecar work-item stream established | 14:40:43.081838920 |

The marker appeared about 31.438 seconds after log creation, consistent with late
readiness relative to the fixture deadline. This does not establish why readiness
was delayed or demonstrate a simultaneous-resume semantic failure. It also does not
explain the original partial 503. Preserve this as a distinct failed check; no blind
timeout adjustment, rerun or broader correction is approved by this review.

Read-only inspection of the exact installed SDK confirms its readiness wait returns
false on timeout and `WorkflowRuntime.start()` then raises; it does not silently
return on timeout. The eventual marker follows successful startup. The fixture's
outer 30-second deadline includes interpreter/import/composition time as well as an
SDK readiness wait that itself permits 30 seconds. That envelope cannot accommodate
the full SDK interval plus startup overhead. This establishes a harness budget
inconsistency, but not the reason this run needed 31.438 seconds. No correction has
been made or verified; the failed result and blocker remain.

## Verification and attribution checkpoint

| Check | Recorded result and limit |
| --- | --- |
| Ordered baseline PostgreSQL/Dapr | 464 PASS / 1665.90s; actual A12 database-stop and A13 owned-sidecar tests enabled |
| Exact-hosted ordered PostgreSQL/Dapr | 463 PASS / 1 FAIL / 1717.03s; only A6 readiness assertion failed; zero skips |
| Python FAST at local correction | 1643 PASS / 50.20s; Ruff/format 1101 / mypy 210 PASS; Development inspection 34 |
| Frontend FAST/build | 131 PASS; build PASS |
| Default browser suite | 22 PASS / 3 SKIP / 47.3s; skips are not execution credit |
| Observer-enabled final-brief module at 2174aa39 | 11 PASS / 361.61s |
| Actual PostgreSQL/Dapr browser | 1 PASS / 45.2s (test 38.7s); real HTTP, synthetic IAM/model/source |
| Base-to-head whitespace check | PASS, reported after observer commit |
| Onboarding links | 4355 tracked paths / 1185 links PASS; five reviewed patterns / 31 copied links |

Baseline dependencies (Pydantic 2.13.5 / core 2.46.5, pytest 9.0.2) differ from the hosted
receipt (Pydantic 2.14.1 / core 2.50.1, pytest 9.1.1). Exact-hosted reproduction uses all 57
recorded packages in a separate environment. This distinction is attribution, not
proof of a dependency defect. No dependency or lockfile change is made.

Final exact-hosted JUnit evidence records all three original failed cases passing
locally. That is regression/non-reproduction evidence, not causal resolution of the
original partial 503. **Overall local verification is NOT PASS**, because the
ordered exact-hosted run has an actual failed check. Both owned stacks are stopped;
databases, logs and browser screenshots are retained. No further fixes or reruns are
included in this closing checkpoint.

## Architecture, review lanes and preserved boundaries

Grounding remains AGENTS.md, CONTRIBUTING.md, current working architecture, core
invariants, CanonicalIntent semantics, accepted Cluster 1–4 contracts and Cluster 5
acceptance scenarios v0.2, alongside the prior independent system/integration/ACL
reviews. Actual revision diff contains only the role setup script and three test
observer files. Production source, prompts, schemas, policies and publication logic
are unchanged.

All five CONTRIBUTING review lanes were considered in this separate context:

- Research Intelligence: no researcher/skill/Agent 1 interpretation change.
- Evidence & Independent Evaluation: no critic, rubric, frozen expectation or veto
  change; the observer exposes safe diagnostic metadata only.
- Ongoing Fulfilment & Meaningful Change: no lifecycle/scheduling/execution change;
  A6 failed before the transition assertions, not a demonstrated transition defect.
- Relevance & Personalization: no knowledge commitment, consent, privacy or retention
  change; original Cluster 5 semantic blockers remain.
- Product & Platform: least-privilege disposable-role initialization and test-only
  observability reviewed directly; public error sanitization remains unchanged.

This covers five lanes, not five distinct reviewers. No new Critical/Major code or
authority defect is identified in the two narrow corrections. That conclusion does
not approve the unresolved operational failures. CanonicalIntent authority, World
evidence/commit boundaries, independent publication authority, Cluster 1 briefing,
Cluster 2 lifecycle and Cluster 4 quarantine/communication obligations are not changed.
Existing unresolved semantic acceptance limits are not converted into engineering
or functional passes.

Frozen feedback evaluations and migrations remain byte-identical to original PR
head according to the preserved author comparison; no correction diff touches them.
The independently hashed unchanged financial ledger is
`a9a8c911218f71409c09a488a155ec501573e7e48259eaa2735fd8161dfbfb96`:
27 completed operations, USD 0.144314 settled, zero unresolved/reserved and
USD 9.855686 remaining. Model funds do not authorize hosted CI. The previous hosted
cycle is historical; no new paid execution is approved here. Unrelated dirty atlas
evidence remains untouched.

## Disposition

The two bounded engineering corrections are reviewable and approved. Closing
verification records an actual new failed check and the original partial 503
unresolved. **Engineering merge BLOCKED; Cluster 5
functional acceptance NOT READY.** Gate C is not passed; Gate D/longitudinal studies
remain blocked/unrun, integrated C5-BM is not established and C5-BE is not demonstrated.
No new source fix, hosted cycle, merge or semantic-policy amendment is authorized by
this review. Historical failures remain unchanged.
