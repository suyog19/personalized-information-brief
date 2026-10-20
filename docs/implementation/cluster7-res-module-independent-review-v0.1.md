# Cluster 7 independent architecture and security review v0.1

Date: 2026-10-20. Review reference: `cluster7-res-module-independent-review-v0.1`.

Reviewer: the independent implementation worker responsible for RES-07, reviewing
the other workers' specialization, shared agent and runtime integration. This is
an internal engineering review by a separate worker, not an external human review,
independent real-model semantic evaluation, owner acceptance or security-owner
sign-off. The reviewer also authored the contradiction guidance and therefore
does not claim independent review of that module's own semantic design.

Scope is the owner-approved RES Architecture v0.1 increment on
`feat/cluster7-discovery-reuse`, based on synchronized `afea4e4`, with component
commits `da558c6`, `c11df6c`, `07e1d2b` and `c395666`. Shared integration files were inspected as working
tree content rather than inferred from a future commit. No paid calls, provider
enablement, cloud access, IAM changes or workbook promotions were performed.

## Review observations

Trusted skill registration is application configuration, not an agent tool. Exact
definition content, applicability, compatibility and provenance determine a SHA256
reference. Approval binds that reference. Registration rejects changed content
under an existing version; one approved version per skill enters each bounded run
snapshot. The registry is not an authentication service: privileged callers still
require platform admission. No model classifier, executable plugin or marketplace
was added.

The AI/ML instructions cover original papers and authoritative corrections,
preprint/publication differences, comparable dataset splits and metrics, methods,
reproducibility, limitations and conflicting conclusions. Cricket instructions
cover format/season/match identity, states, official scores, updates/corrections,
time and syndication. Both provide investigative guidance rather than factual
answers or new authority. Compatible cross-domain composition is explicit and
bounded. Generic behavior remains available without a selection.

The program grants eligible skill identifiers. The model receives bounded
applicability descriptions and selects exact references in its ordinary provider
decision. Only selected instruction content enters research instructions; selection
is checked and pinned before tool work. The same context passes to synthesis and
independent review. The researcher cannot register or activate skills. Existing
canonical commitment, evidence eligibility, sufficiency and publication vetoes
remain application/deterministic authorities.

Snapshots preserve exact selected versions through active-version rollout and
rollback. Disabled/deprecated selected versions fail revalidation; unselected
revoked catalog entries are filtered without replacing pinned versions. Unknown,
unauthorized, incompatible and wrong-digest choices fail closed. Durable operation
fingerprints, timeline events and persisted working snapshots retain attribution;
old results are not rewritten. New fields default to absent serialization to
preserve old program/resource fingerprints.

The authorized model wrapper checks IAM, context and current source rights before
and after model calls. Research tools preserve existing source policy, financial
reservation, ambiguous dispatch and replay behavior. Context checks surround tool
work and final publication. Typed privacy screening remains in the focused path;
new free text and identifiers do not receive a blanket privacy exemption.
Historical context remains separate from fresh inspected observations and does
not gain supporting authority by reuse.

## Findings and reconciliation

| ID | Severity | Finding | Required disposition |
|---|---|---|---|
| R1 | Medium, resolved | The initial `context_check` compared skill grants against the captured launch program but did not recheck current program readiness. Program revocation during an in-flight operation was invisible to that post-call check, although step admission and reservations checked readiness. | Coordinator added `sessions.program_ready(launch.program)` inside context checks. Reviewer inspected the fix and ran the mid-model revocation regression successfully; no decision or publication survives revocation. |
| R2 | Medium hardening, resolved | Independent review digest contained exact skill snapshot/selection, but the publication validator's optional expected investigation fingerprint was not supplied by the shared publication path. Self-consistency alone did not independently compare it to current selected attribution. | Coordinator extracted a shared exact-context digest, checked the returned review against it, and added an immutable per-review application receipt. PostgreSQL publication checks that receipt against the original run catalog and latest decision, validates exact selected refs/program grants, and supplies the expected digest to publication validation. Reviewer inspected those checks and ran changed-selection review-reuse rejection successfully. |
| R3 | Evidence provenance, resolved | Initial built-in approvals referenced component tests and behavior documentation, without this actual integrated independent review. Nonempty references prove representation, not evaluation quality. | Built-in approval metadata now references this actual review after inspection and reconciliation. The review remains internal engineering evidence rather than real-model semantic evaluation. |
| L1 | Development limitation, narrowed | Initial catalog mutations were process-local. Optional operator-owned single-writer control files now atomically persist exact active/disabled/deprecated references and reload on snapshot/revalidation, including across readers and restart. Custom retained definitions still require trusted loading on each process. | Reviewer inspected the instruction-free control schema, exact registry validation, atomic replacement/fsync and missing/corrupt-state failure path. Default in-memory configuration remains appropriate only when persistence is unnecessary; no distributed multiwriter administrative interface is delivered. |

No critical/high issue was found in the reviewed increment. R1, R2 and R3 are
resolved. Engineering review disposition: **acceptable for the bounded development
increment, conditional on the coordinator's consolidated integrated verification**.
PostgreSQL receipt enforcement was inspected but its new real-database execution
is delegated to that consolidated verification; this record is not a substitute
for it. This record never claims a semantic pass for skill applicability,
domain investigation, evidence preference or general contradiction reasoning.

## Evidence and limits

The reviewer ran the focused contradiction/sufficiency/history/World regression
set: **82 passed in 2.05s**. A later independent-review command,
`.venv-ci/Scripts/python.exe -m pytest tests/unit/test_research_specializations.py
tests/unit/test_research_skill_integration.py tests/unit/test_research_contradictions.py -q`,
reported **37 passed in 3.84s**, including persisted lifecycle and mid-model
program revocation controls. After R2 changes, the reviewer ran
`.venv-ci/Scripts/python.exe -m pytest tests/unit/test_research_skill_integration.py
tests/unit/test_research_sufficiency.py -q`: **47 passed in 2.10s**, including
changed-selected-context rejection with an otherwise identical proposal.
Component specialization tests and the consolidated
Python/frontend/PostgreSQL/Dapr outcomes are recorded in the final coordinator
report; inspecting their implementation is not the same as independently running
every suite here. Scripted model/provider responses establish control paths, not
real-model reliability. No Holdout was inspected or tuned.

## Reviewed source identities

At final source inspection, branch HEAD was
`c3956667097db6a8bdb4d5997c3f8ab38ae6e02a`. The following SHA256 digests identify
the actual reviewed working-tree bytes, including uncommitted shared integration.
Paths are relative to the repository root. The review document's own bytes are
excluded to avoid a self-referential digest.

| File | SHA256 |
|---|---|
| `src/pib/agents/research/agent.py` | `ea78692d33d21c900f60362decd585079066006e4f590e84f5579f8a06bb75d6` |
| `src/pib/agents/research/models.py` | `0eb3e216270072b16f94fc2da615e0bf8c7f7140267ffe0de27f96f6fea1aceb` |
| `src/pib/agents/research/skills.py` | `852e04a35a7cab04bc6692bc6462b9708dec2b249189cd34e676995c1e250b10` |
| `src/pib/agents/research/specializations.py` | `cca8271298786204c4efe38ec89dcbdf6d1d100bb98b5982dc5716a67a91cc32` |
| `src/pib/agents/research/contradictions.py` | `ca796892a00dadb4844d04c55a9726f7cbfdfd680230975aaa761ab37477a85a` |
| `src/pib/bootstrap/research_execution.py` | `494e6f146f93e472d30ad18a6fb5454904cbb1dee8e56e8c1ad5e89f38becd9b` |
| `src/pib/persistence/research_execution.py` | `274d5fe211d5fc66c1f1026eb752ee4c9cb9d14ac0265142e960e51d86f7e05e` |
| `src/pib/adapters/postgres/research_execution.py` | `22853bba9b7b2a00cbd0f3a6778a4b68244c2c4b50b6e1da0e0d29564d486145` |

Later source changes require review of affected scope; this file is evidence of
inspected bytes, not approval for arbitrary future content. The final coordinator
record must link these bytes to the committed increment and integrated outcomes.
