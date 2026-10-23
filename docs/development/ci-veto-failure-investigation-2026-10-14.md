# PR #81 research veto failure investigation

## Finding

The failed hosted veto scenario has a deterministic synthetic-fixture identity
collision with the existing research privacy admission guard. It is not a
harmless failure: the guard rejects an event, Runtime enters FAILED, and the
expected completed-with-publication-withheld result is never reached.

The smallest fix changes the fixture's reference generator from a truncated
20-character SHA-256 digest to the full digest. Application code, privacy rules,
independent publication authority, evaluator outputs and assertions are unchanged.
This is a fixture encoding defect whose occurrence depended on freshly generated
run identities, rather than an environment failure or a semantic evaluator error.

## Hosted evidence and actual boundary

- PR [#81](https://github.com/suyog19/personalized-information-brief/pull/81),
  hosted HEAD `79db535df693f3ceb75ddb0a6544579770b0aaeb`.
- [Foundation run 38572353952](https://github.com/suyog19/personalized-information-brief/actions/runs/38572353952),
  job `115881163737`: 318 tests passed; veto failed in 7.801 seconds.
- The HTTP polling request succeeded with 200; its persisted research status was
  FAILED. The timeout did not expire. Browser preparation/execution had not started.
- A12, A13, A14 and all seven preceding final-composition tests passed. Sidecar
  logs contain aborted-work warnings around worker changes. These warnings alone
  neither establish nor rule out a transport defect. The public research run
  reference differs from its full Runtime identity, so the original projection
  does not provide a reliable per-workflow mapping for every sidecar log line.
- The artifact retained JUnit and worker/sidecar logs, but the failing worker log
  was empty. The ordinary product projection intentionally hides the underlying
  Runtime control error, so the original CI artifact alone cannot show that code.

The recorded research run reference was
`res_0c0f95e37e3ee1391a8fb65d5164d6e6`. The unchanged fixture and execution code
deterministically reconstruct this trace:

1. Iteration 2 emits a proposal, and the independent evaluator raises its material
   veto. One bounded semantic follow-up is allowed by the existing execution policy.
2. Iteration 3 uses operation reference
   `res_0c0f95e37e3ee1391a8fb65d5164d6e6:research-action:3:propose`.
3. The old fixture's truncated digest is `483cb151162156885480`. The
   `evaluation.started` event carries this digest under `data.proposal_ref`.
4. Research privacy recognizes 32–64-character hexadecimal segments in known
   identity fields. This 20-character segment is scanned as ordinary content;
   its consecutive digits satisfy the conservative card candidate/Luhn test.
5. `PostgresResearchSessions.event()` raises INVALID_OPERATION /
   `RESEARCH_EVENT_PRIVACY_DENIED` before entering the event SQL transaction.
   Runtime correctly persists FAILED. The second evaluation and final withheld
   completion do not occur.

Thus the failure boundary is **research event privacy admission**, before event
persistence and second evaluation, not PostgreSQL readiness, Dapr recovery or
publication acceptance. Runtime's failure transition is correct for the rejected
event. The fixture's identifier encoding caused an inappropriate apparent-card
payload at that boundary.

## Local reproduction and comparison

The earlier four local passes used fresh identities. Even matching all 57 package
versions resolved by CI did not reproduce the failure with different identities.

Local investigations used Python 3.11.17, PostgreSQL 17, Dapr 1.18.4 / Python SDK
1.18.3 and the exact 57-package CI set. PostgreSQL and the runner shared a private
network namespace and localhost port 55432, replacing the slower host bridge used
in the earlier local run. Runtime and database processes were constrained to CPU
cores 0 and 1; runner memory was capped at 6 GiB. Pytest ran serially, with the same
asynchronous worker/SDK execution as CI. The Linux distribution remains Debian
Bookworm rather than the hosted Ubuntu image; other local services still exist.

- Pre-fix sequence: all 25 Dapr tests (including actual database stop and sidecar
  restart), seven final-composition cases and four research cases passed:
  **36 passed in 262.34 seconds**. This sequence was retained as comparison evidence.
- Pre-fix identity replay: injected the recorded research run-reference prefix
  into local-only admission diagnostics while retaining fresh synthetic owners
  and tracking identities. The unchanged veto assertion failed. The persisted
  Runtime record showed iteration 3, `RESEARCH_EVENT_PRIVACY_DENIED`, four steps,
  seven model operations, two tools, zero retries and no outstanding reservation.
  These are synthetic accounting values, not paid provider operations.
- One additional diagnostic SQL query used a nonexistent column and failed during
  teardown after the Runtime record had already been captured. The diagnostic was
  corrected; it did not cause the original assertion or Runtime failure.
- Post-fix replay of the same recorded research identity: **1 passed in 16.06
  seconds**. Existing assertions require COMPLETED, publication WITHHELD, no
  published outcome/brief, a MATERIAL objection and two completed evaluations.
- A generic seed sweep found six apparent-card collisions in 10,000 truncated
  digests. This is a demonstration over generated operations, not a production
  incidence estimate or evaluation-quality study.

The identity-injection and diagnostic probes live only under ignored
`.git/ci-analysis/`; they are not shipped or used as exceptions in application code.
The committed regression finds a collision from generic generated operation
references, not a hosted run/scenario identifier. It demonstrably fails against
the old generator and passes with full digests. It also verifies that actual
card-shaped narrative content is still rejected by the unchanged guard.

## Fix and verification

`tests/runtime/integrated_research_support.py`: retain the full SHA-256 digest
for all synthetic proposal/outcome/assessment/finding/briefing references. Their
relationships and idempotency remain deterministic; no particular veto mode,
identifier, evaluator answer or provider error is exempted.

`tests/unit/test_integrated_research_fixture.py`: regression exercises the real
fixture proposal builder and publication schema against the existing privacy
guard, with a generated old-encoding collision and an explicit content rejection.

- Focused regression and existing research privacy tests: **22 passed**.
- Ruff lint/format passed; mypy passed for all 179 production source files.
- Post-fix shared composer/research fixture regression: **11 passed in 130.99
  seconds**, including the unchanged material-veto/publication assertions.

Representative local commands:

```text
python -m pytest tests/unit/test_integrated_research_fixture.py tests/unit/test_research_privacy.py -q
python -m pytest tests/runtime/test_dapr_runtime.py tests/runtime/test_final_brief_workflow.py tests/runtime/test_integrated_research_workflow.py -vv
python -m pytest tests/runtime/test_integrated_research_workflow.py::test_api_research_qualified_and_material_review_veto[veto] -vv -s -p ci_failure_probe
python -m pytest tests/runtime/test_final_brief_workflow.py tests/runtime/test_integrated_research_workflow.py -vv -p ci_failure_probe
python -m ruff check .
python -m ruff format --check .
python -m mypy
```

Real-boundary commands ran in independently named disposable Linux containers,
without provider credentials or live model/source calls. Read-only source mounts
produce an expected pytest-cache warning. Original hosted artifacts, failed replay
records and passing comparison logs remain under `.git/ci-analysis/`.

## Remaining limits and stop state

The original hosted database was disposed by CI; its control error cannot be
retrieved retrospectively. The reconstruction, actual identical-identity failure
and post-fix identical-identity pass support the stated cause strongly, but do not
assert that every future research/HTTP failure shares it. Other historical 503 or
composition failures were outside this investigation.

No production privacy boundary or semantics were changed. No migrations, existing
financial ledgers, frozen evaluation data or historical evidence were edited.
The unrelated Microsoft atlas working-tree modification is preserved and excluded.

No additional hosted run, push, PR merge or main modification occurred. Published
PR #81 remains at its original hosted HEAD with failing checks; this fix is local
and requires review before any separately authorized push/hosted verification.
