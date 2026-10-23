# Cluster 5 checkpoint 2 targeted resolution review

17 October 2026. Independent reviewer `/root/system_reviewer`; no production code
modified. Original increment and follow-up findings remain preserved. This review
targets B2-07/B2-08 and the executable tests added since the prior review, not the
still-pending final engineering/semantic completion claim.

**Disposition: B2-07 and B2-08 resolved in source; no remaining Critical/Major code
boundary finding identified in the reviewed increment.** Continue integration and
verification. This is not a blanket Gate B completion claim: final effect recovery,
whole Runtime positive on/off journey, complete checks, live calibration and
longitudinal benefit evidence remain to be assessed at checkpoint 3.

| Finding | Resolution and evidence assessed |
| --- | --- |
| B2-07 — scoped interpreter incorrectly requires learning consent | Migration 0033 records `learning_required=false` for interpreter and true for learner. Generation/context invalidation remains shared, while only learner private liveness requires `feedback_origin_live`. Thus original/current learning OFF no longer forbids authorized scoped interpretation, and does not permit durable learning. Source resolution accepted; retain the required OFF-origin/current combinations in integration coverage. |
| B2-08 — private research reads lack current origin authorization | `PostgresPersonalResearch.authorized_check` retrieves/revalidates authorized task-scoped context and checks its exact stored binding. Production research composition injects this into sessions. `runtime_record`, `completion`, and `events` call private access before and after read; private restore also brackets access and checkpoint admission checks it. Missing callback fails closed for personal bindings. Source resolution accepted. |

The new personalized-research integration tests inspect exact review-binding
mismatch, consent races, private checkpoint separation, privileged purge replay,
retained inspected factual sources, factual final history and current access denial
with unchanged generation. The current external-authorization test patches the
PersonalizationPort revalidation result; it proves that the authorization callback
is enforced, not that a real source provider or IAM service correctly reports
revocation. Keep that distinction in the acceptance matrix. The implementing
agent reports five PostgreSQL cases passing and six feedback PostgreSQL cases,
including restricted `pii_app` execution. Reviewer inspected those tests but did
not rerun shared disposable integration concurrently with the implementation.

Independent reviewer command:

` .venv-ci/Scripts/python.exe -m pytest tests/unit/test_personalization_benefit.py tests/unit/test_feedback_adaptation.py -q `

Result: **31 passed**. The measurement tests now explicitly distinguish ties/harm,
matching/calibration failures, hard safety/counterevidence vetoes, attribution,
treatment-label exclusion, false acceptance and false rejection. They are fixture
enforcement evidence, not proof a semantic assessor detects these errors.

Retained Moderate obligations B2-09/B2-10 are evidence obligations rather than
unresolved authority representation blockers: freeze actual calibration/matching
and opaque blinded-study inputs, and test that canonical/brief context resolves
referents without becoming new user self-disclosure. Do not mark BM or BE passed
from caller-provided attestation flags or the fixture suite.

No C1 immutable factual-history rewrite, C2 schedule/occurrence authority change,
C3 factual promotion shortcut, C4 quarantine bypass, new autonomous learner or
new generic Runtime business authority was identified. Existing source-grounded
publication/fidelity gates remain essential semantic and deterministic vetoes.
Checkpoint 3 must challenge the actual final tests, scenario matrix, paid evidence,
unresolved exposure and completion recommendation rather than inherit this scoped
source disposition as acceptance.
