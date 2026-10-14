# Cluster 1 historical failure disposition v0.1

14 October 2026. Local-first investigation from integrated `9d136ab`. Original
JUnit, sidecar logs, recorded evaluations and accounting remain intact. A generic
503 projection is not a diagnosis; removed CI databases cannot be reconstructed
from redacted assertion text alone. Python 3.14 retirement does not prove these
failures harmless on the supported Python 3.11 baseline.

## Failure packets and boundaries

| Packet / boundary | Evidence and disposition |
| --- | --- |
| PR #79 initial run [38558552072](https://github.com/suyog19/personalized-information-brief/actions/runs/38558552072), Python 3.11 final `partial` | Research GET reached HTTP 200 but status FAILED instead of COMPLETED; run reference retained, underlying runtime error not in the assertion. **Not reproducible, evidence insufficient.** This is not an observed HTTP 503. A local check of the known run's proposal/inspection digests did not establish a truncation collision. Do not attribute it to #81's veto fix. |
| Same PR #79 initial verification, Python 3.14 final `inconclusive` admission | `POST /api/v1/tracking/{id}/research` returned 503/UNAVAILABLE instead of 202. Work had reached saved canonical intent; no successful research admission was established by the assertion. **Not reproducible, evidence insufficient.** Readiness, programme/rights, storage, runtime admission and other translated exceptions remain possible; no exact control error or failing identity is retained. |
| PR #79 merge run [38562014806](https://github.com/suyog19/personalized-information-brief/actions/runs/38562014806), product `direct` | `GET /api/v1/tracking/{id}/workbench` returned 503/UNAVAILABLE after saved canonical completion and successful product reads. Serialized canonical evidence references can reproduce this class. Exact original references were not retained, so **historical root attribution remains evidence insufficient**. |
| Generic Workbench evidence-digest boundary, PR #80 correction | A Luhn-valid digit sequence within a long opaque canonical evidence digest reproduced `ResearchWorkbench.read -> ProductError(UNAVAILABLE)` on starting `9d136ab`. PR #80's structured guard/reference-field correction is carried locally as `8efe445`; the same regression passes and literal cards/credential assignments still reject. **Root cause confirmed and fixed locally.** Stored IDs, owner/IAM checks and Agent #1 are unchanged. PR #80 remains open; no claim it merged. |
| PR #80 [38563906035](https://github.com/suyog19/personalized-information-brief/actions/runs/38563906035), Python 3.14 durable cancellation | Earlier integration tests passed. The first failures occurred in the last two Dapr tests, followed by seven final-composition, four research and other workflow failures. The run was cancelled before a final JUnit packet; its artifact contains only original sidecar/placement/scheduler logs. Sidecar termination/aborted activities coincide with deliberate restart failure injection and cannot independently establish a defect. **Not reproducible, evidence insufficient.** This packet does not establish an HTTP 503; restart/recovery/worker registration is a hypothesis. PR #81 added bounded post-restart readiness and current Python 3.11 A1–A14 tests pass, without proving the old cause. |
| PR #81 first run [38572353952](https://github.com/suyog19/personalized-information-brief/actions/runs/38572353952), research `veto` | HTTP 200 with runtime FAILED. The recorded proposal identity's 20-character digest triggered the unchanged event privacy guard at the second proposal. Real local replay persisted RESEARCH_EVENT_PRIVACY_DENIED before the second review. Full fixture hashes fix that identity; unchanged assertions pass locally and the approved later hosted run. **Root cause confirmed and fixed.** See [preserved investigation](../development/ci-veto-failure-investigation-2026-10-14.md). |
| Remaining synthetic inspection-reference encoding | The same fixture still truncated inspected source IDs to 20 hex characters. A generic generated collision reproduced a privacy denial in its actual ToolResponse (one failed / one passed unit regression before correction). Preserve the full SHA-256 ID, matching typed opaque-ID rules; two tests pass afterward. **Root cause confirmed and fixed locally**, without attributing an unidentified old packet to it. |
| Live provider HTTP 503 / provider availability | None of these synthetic fixture jobs calls a model/search provider. Provider outage classification is **outside this deterministic packet's evidence**. Existing uncertain-charge and no-blind-retry behavior remains unchanged. |

## Verification and remaining uncertainty

The complete local Python 3.11/PostgreSQL 17/Dapr 1.18.4 integration/runtime suite
passed **319 tests in 536.96 seconds**, including restart/failure injection and
final publication/lifecycle controls. After correcting the remaining inspected
source fixture, the shared seven final-composition/four research scenarios passed
**11 tests in 136.69 seconds**. The isolated runner used the prior CI reproduction
dependency image, two CPU cores, a 6 GiB runner limit, fresh PostgreSQL database and
shared localhost network. Its Linux distribution, host contention and scheduling
are not identical to GitHub's Ubuntu environment.

No assertions, privacy rejection rules, publication authority or runtime retry
policy were weakened. No application error is suppressed or reclassified as success.
The extra fixture fix changes generated identities only for new synthetic runs;
original evidence and accounting retain their exact references.

The successful tests bound current observed behavior; they do not explain every
historical failure. Admission and downstream Workbench/final-runtime paths overlap
Cluster 1 acceptance. Their unidentified historical failures remain an acceptance
uncertainty, **not an evidence-backed harmless disposition**. No confirmed current
application defect was demonstrated beyond the local Workbench correction. Do not
approve closure solely because the old Python version was removed or a later run
passed. Populated real-IAM acceptance and an adequately observed, separately
authorized current-head verification remain gates.

Any future failure capture should retain JUnit, replacement sidecar and worker logs
plus privacy-safe stage/control error metadata and relevant versions, while keeping
raw principal/source/model data private. PR #81 already retains worker/replacement
logs. Additional diagnostic changes require evidence of a missing boundary; no
new logging of private content or automatic hosted reruns is introduced here.
