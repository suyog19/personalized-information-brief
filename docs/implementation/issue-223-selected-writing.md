# #223: reader writing for qualified Attention-selected briefs

New admissions carry the optional immutable `brief-selected-writing:v0.1` pin.
It extends writing quality on the active qualified selected-only rendering path;
it does not extend the all-findings reader contract to selected evidence.

| Route | Effective writing profile | Composer / Fidelity | Output |
| --- | --- | --- | --- |
| Attention OFF, reader v0.3 | `brief-reader-composition:v0.3` (unchanged) | v0.15 / v0.16 | `final-brief-content-v0.2` |
| Qualified Attention ON, new selected-writing pin | `brief-selected-writing:v0.1` | v0.16 / v0.13 | `brief-rendering-response-v0.1` (unchanged) |
| Qualified Attention, no selected-writing pin | `legacy` (unchanged) | v0.11 / v0.13 | `brief-rendering-response-v0.1` |
| Older rendering packages v0.1 / v0.2 | `legacy` (unchanged) | v0.8 / v0.10 or v0.9 / v0.11 | existing rendering response |
| Separate semantic selection v0.4 | `legacy` (unchanged) | v0.10 / v0.12 | existing semantic rendering response |

The extension covers selection v0.2 and v0.3 with rendering package v0.4.
The experimental semantic selection v0.4 remains quarantined and requires a
separate contract review before a writing extension. Legacy selection v0.1 and
non-rendering paths retain existing instructions.

The new instructions adapt #212: lead with the supported answer and its limits,
explain terms and practical meaning only when authorized evidence supports them,
and avoid repetition and internal bookkeeping. Required arrays remain exact;
essential qualifications also belong alongside prose when necessary to avoid
misleading certainty. No new background knowledge, unsupported advice or deferred
facts may be added, including in titles, explanations or meta-commentary.

Composer receives the identical selected-only `authorized_rendering_context`.
Independent Fidelity receives identical full evidence and the same v0.13
instructions. Schemas, fingerprints, token bounds, exact SEND checks, source rights,
consent and publication authority stay intact. Semantic Fidelity rejection ends
selected composition without a private-feedback retry. The existing separately
bounded source-rights correction still requires a fresh independent review.
No stage, provider call or funding change is introduced.

The capability is enabled only when both composition and Attention were admitted.
Absent pins retain history; unsupported pins or incompatible package pins fail
closed. Publication checks the immutable launch against the effective selected
prompt, schema and Fidelity tuple, including withheld retained compositions.
`brief.composition.started` and `.completed` record `writing_profile` and actual
prompt/Fidelity versions. The retained composition and model request record the
actual prompt version; the immutable admission records the capability pin.
Historical admissions retain the original event payload shape for replay, including
absence of the new fields; their existing prompt/Fidelity versions identify their
legacy writing contract. New attribution is emitted only for snapshots carrying
the selected-writing pin, including an Attention OFF route in such an admission.

## Verification and limits

Focused deterministic tests compare unchanged input, schema, Fidelity request and
call count between historical and new profiles. They cover Attention OFF reader
v0.3, Attention ON, selection v0.2/v0.3, semantic-path exclusion, preserved dates
and qualifications, exact SEND, citations, deferred-only disclosures, independent
Fidelity rejection, UNRENDERABLE, source-rights correction, strict admission and
historical behavior. Real PostgreSQL tests cover atomic publication/exposure and
both published and withheld profile mismatches; the existing Dapr journey asserts
effective routing and attribution through the full application.

Scripted models establish control paths, not improved real-model reader quality.
No paid evaluation, prompt optimization, demo deployment or historical private-case
mutation is part of this change. The separately observed verse omission has no
established causal relationship to routing and receives no special-case handling.
