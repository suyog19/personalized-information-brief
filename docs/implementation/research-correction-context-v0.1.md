# Research correction context v0.1

4 November 2026. F03/F07 Correction 6, consolidated improvement branch.

The retained `correction_original` already contains the original publication proposal
and complete independent review. Previously the correcting synthesis received the
ordinary observations/history and cited issue summaries, but not the original
claim–assessment–qualification relationships. A generated objection could refer to
sufficiency judgments that were absent. The PostgreSQL replication and composting
browser failures demonstrated loss of qualifications and incomplete attribution;
the independent reviewers correctly withheld those revisions.

## Existing boundary, compact view

The application deterministically projects that retained pair into the optional
`ResearchInput.correction_context` (`research-correction-context-v0.1`). It revalidates
the exact proposal, review fingerprint, disposition and admitted observations first.
The view contains original finding identities/claims/uncertainties, assessment links,
support classifications, limitations, competing observation references, original
summary, unmet requirements, deduplicated limitations, differing rendered finding
text, review summary/caveats and the **actual complete sufficiency audit**. Enabled
World proposed updates remain represented; already supplied consulted revisions are
not copied. All original cited objections remain unchanged
in `correction_feedback`.

Observation bodies and assessment supporting excerpts are not copied. An assessment
claim is omitted only when it is exactly recoverable from every linked finding;
otherwise it is retained. Exact-equal limitations are deduplicated, never summarized.
The view is prior work, not evidence, established truth, or authorization. Research
may preserve, qualify, correct, narrow or remove any finding responsibly. A composite
condition needs support for every material component; reference/quote membership
alone does not establish entailment. No new deterministic semantic rule is added.

The existing correcting synthesis receives the view and versioned guidance. The
investigation digest binds the whole view. The fresh independent reviewer receives
only its fingerprint, not another copy of the original proposal/audit. It judges
the complete new proposal against current evidence, intent and unchanged standards.
No model, tool, agent, pass or publication permission is added.

## Bounds and safe refusal

The complete added field is limited to **32,768 escaped JSON bytes**, using the same
serialization as the model input, including its field name. There is no truncation
or history accumulation. Overflow declines optional correction at admission, leaving
the original reviewed outcome and veto intact. Existing whole-request input/token/
financial checks remain authoritative. A configured `MODEL_INPUT_CAPACITY` refusal
can follow the existing optional-refusal route only if there is no model execution
evidence and the exact operation has **no durable receipt**. Existing/ambiguous
operations and missing receipt readers fail closed; no receipt is rewritten or
reservation released. Actual provider failures retain normal failure handling.
For new C6 admissions, retained correction after a completed gap review uses the
existing correction-specific capacity/refusal branch. A retained gap checkpoint
must not send that correction into the older gap-refusal route. Refusal preserves
the latest independently reviewed `correction_original`, not the pre-gap proposal.
Legacy routing remains unchanged. Independent review identified this interaction;
a production-step regression reproduced it before the correction.

The historical originals project to 15,624 bytes (10 findings, replication) and
13,781 bytes (8 findings, composting), each including seven requirement judgments.
These are offline projection measurements, **not captured historical requests**.
Guidance adds 950 instruction bytes (33,718 maximum added bytes in a correcting
synthesis). The small controlled fixture grows from 2,433 to 3,994 input JSON bytes.
English text commonly tokenizes to
roughly a quarter of its bytes, but no exact provider token count is claimed;
capacity/accounting uses existing conservative byte bounds. A projection is linear
in bounded retained records and uses temporary memory, with no new persistent copy.
The small traced fixture used 24,671 peak Python-allocation bytes and 3.42 ms; the
two historical projections took approximately 17–21 ms in one local measurement.
These are indicative measurements, not process RSS bounds or latency guarantees.

## Admission, compatibility and security

Only new optional Research snapshots pin `research-correction-context:v0.1`.
The root Runtime envelope is unchanged. Missing pins preserve legacy model inputs,
prompt versions, fingerprints, checkpoints and recovery behavior. No historical
record is relabelled. The original proposal/review remains the single retained pair;
the view is rebuilt, not another authoritative outcome or evidence inventory.

Existing owner, capability, source permission/retention and model-release fences
still run. Unknown/stale prior review or source references are rejected. The view
does not grant rights, relax privacy wrappers, or enable focused/personalized
correction routes previously refused by admission. No financial migration,
ambiguous-operation replay or new storage system is involved.

Rollback must respect optional admission pins: an older reader does not support
newly pinned unfinished executions. Drain/preserve those executions with a compatible
reader before rollback; never edit a snapshot to make an older binary accept it.

## Verification interpretation

Unit fixtures check delivered relationships/audits, qualification-loss and composite
attribution shapes, justified claim removal, bounds, stale/unauthorized references,
legacy request identity and unchanged independent veto. PostgreSQL tests cross actual
Runtime advancement and checkpoint reconstruction using real durable model receipts;
their aggregate programme port and semantic models are fixtures. Dapr product tests
cover real aggregate accounting, composition, Fidelity and saved readback with
controlled providers. Linux FAST includes Corrections 1–5 regressions.

These checks prove construction and control paths. Scripted semantic outputs do not
prove that a live model will preserve qualifications or choose correct citations more
reliably. Separately authorized browser-first acceptance remains required. HTML/PDF
limits, title contamination and prompt tracking are outside this correction.
