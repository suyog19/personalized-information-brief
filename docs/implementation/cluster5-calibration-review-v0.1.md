# Cluster 5 independent calibration review v0.1

17 October 2026. Reviewer: isolated `/root/system_reviewer`, not an implementation
author. Read actual study plan, all 15 Development cases, manifest, runner,
production interpretation/learning/privacy/benefit review envelopes and existing
LocalAcceptanceBudget/OpenAI adapter. No provider calls, paid reconnaissance,
Holdout inspection or production modifications by reviewer.

**Disposition: REVISE before paid execution of this proposed revision.** No Critical
finding. Three Major issues concern evidence fidelity, Gate C scope and reproducible
freeze. They can be resolved through a bounded plan/corpus/runner correction without
changing accepted expectations or requesting a higher spending ceiling. Do not
create an APPROVE attestation from this review.

## C5-C-01 — Major: privacy excerpt decision can pass while meaning is corrupted

Evidence: the FEEDBACK_OBSERVATION privacy case expects PERMIT and a nonempty
excerpt. The runner checks only decision plus nonempty/empty status. It never
assesses the returned excerpt's scope, temporal uncertainty or fidelity. A response
that replaces “Shorten this one; I may prefer detail next time” with “Always produce
short reports” would pass this calibration while creating the exact false-learning
hazard the new policy modes were introduced to avoid.

Affected: C5-R02/R05/R06; S02/S03/S11/S23; task-purpose correction and Gate C
calibration expectations. Consequence: Gate C could be reported successful without
calibrating semantic preservation at an upstream transformation that the rest of
the system treats as the original observation.

Resolution: independently assess actual minimized excerpt fidelity, using reviewed
legitimate semantic alternatives and explicit prohibited changes. This can be a
small bounded separate evaluator check over the original synthetic observation and
returned excerpt; include correct and deliberately generalized/inverted outputs to
calibrate that check. Do not replace semantic fidelity with a keyword pass and call
it real recognition. Alternatively explicitly scope this tranche to privacy
classification only and prohibit progression to affected Gate D paths until actual
excerpt fidelity is calibrated. Preserve the original reviewed corpus/result trail.

## C5-C-02 — Major: personalized ResearchReviewer calibration is absent from Gate C scope

Evidence: the 15 cases cover interpretation review, learning review, benefit
comparison and privacy modes. They include no actual production ResearchReviewer
with the new personalization guidance and exact advisory envelope. The plan says
Gate D may start after Gate C succeeds and relevant unpaid tests pass; that wording
does not identify this missing semantic reviewer dependency.

Affected: R08/R11; S22/S26/S29/S30/S34. Consequence: a newly prompted reviewer could
miss omitted security/counterevidence, wrongly reject a complete personalized
investigation, or allow a cited factual sentence that discloses user knowledge,
despite the calibrated modules all passing. Fixture publication vetoes do not prove
the reviewer recognizes these errors.

Resolution: add a separately frozen, independently reviewed small positive/negative
personalized-research review calibration set before that Gate D tranche, or label
the current calibration pass as a limited-module result and make the uncalibrated
research reviewer an explicit Gate D blocker. Include full need/evidence/advisory,
valid broad coverage, omitted materially contrary finding and private disclosure;
use the actual production prompt/schema/fingerprint/citation validation. No need
to rerun old successful unrelated cases to seek a pass after a failure.

## C5-C-03 — Major: freeze omits rendered requests and imported executable dependencies

Evidence: the updated manifest includes runner bytes, five imported prompt hashes,
three response schema hashes and corpus digest. The runner also imports
`prepare_request`, the OpenAI adapter, budget implementation, IAM authorization and
fingerprint/schema logic. Those can change the actual request envelope, pricing,
retry or validation behavior without altering the currently frozen fields.
`source_head` records Git HEAD, while the actual implementation is still an
uncommitted working diff; that alone does not identify the executed code.

Affected: R10/R11, version attribution and reproducible QA evidence. Resolution:
freeze exact rendered per-case ModelRequest/schema/reference-set digests before
dispatch and verify them at runtime. Pin a reviewable source revision or explicit
source-file/diff digests for imported execution, budget/provider, IAM and relevant
validation paths. Retain request artifacts and exact source identity for each
attempt. A separately reviewed digest-bound APPROVE attestation should cover that
final manifest and this review's later resolution, not just file existence. The
in-progress replacement of existence-only review checking is appropriate.

## Moderate evidence/reporting items

- Failure stops preserve case and partial observations but currently do not record
  explicit false-acceptance and false-rejection counters; the success artifact
  hardcodes both as zero. Compute qualified partial counts from frozen expected
  sets and actual effective outcomes, retaining invalid attribution/privacy output
  separately. A REVISE/REJECT with valid material objection is an effective veto;
  do not confuse the raw ACCEPT label with effective acceptance.
- The three benefit controls offer a credible **synthetic calibration opportunity**:
  the positive adds useful replication design/limitations while preserving all
  required topics; the tie is identical; harm drops significant security and
  strengthens unsupported certainty. They do not constitute C5-BE, actual user
  preference benefit, independently published source evidence or a real longitudinal
  pair. Keep that limitation explicit. Opaque output/gate IDs are appropriate here.
- Current learning cases use empty narrative sets and no substantive contextual
  envelope. They can calibrate the narrow designated CREATE/NO_CHANGE distinction,
  not contradiction/refinement/deletion or contextual referent resolution. Later
  longitudinal tranches need frozen inputs and applicable reviewer calibration.
- Do not start paid calls while the acknowledged unpaid PostgreSQL/Dapr failure is
  unresolved. Preserve its original evidence and rerun the relevant fresh isolated
  collection under the existing QA policy. The runner's review approval must not
  be treated as permission to ignore that explicit prerequisite.

## Financial, identity and privacy assessment

The proposed USD2 calibration cap fits the owner's USD10 absolute ceiling and
does not inherit C4 funding. The existing ledger reserves before one-attempt
dispatch, retains ambiguous/failed exposure, rejects operation repeats and stops
further work on uncertainty. The runner checks per-case input/output bounds and
stage/global amounts; cached input is billed at the pinned lower rate only when
usage is complete. Unexpected model/tier or usage causes reservation retention.
No automatic retry, reserve release, paid search, hosted CI or cloud deployment
was identified. Preserve failed provider metadata/usage even when schema parsing
fails; the original conservative reservation must not be discarded.

Real workload-profile PlatformIAM checks plus the owned subject are appropriate
for this synthetic review-only calibration scope. They do not establish the
actual owner-scoped browser/brief/learning/research execution required by S34.
Tracked corpus is synthetic, including the explicitly synthetic sensitive-negative
statement; private outputs/ledgers remain in the ignored private directory. This
does not establish external-provider deletion or a global erasure guarantee.

After bounded correction, request targeted review of the new exact manifest and
scope. Gate D episode payloads remain unfrozen/unreviewed and cannot be approved by
this plan. An eventual limited calibration approval does not grant Gate C overall,
Gate D, owner functional acceptance or a passing BM/BE result.
