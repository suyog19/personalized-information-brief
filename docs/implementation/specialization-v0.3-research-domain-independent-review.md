# Specialization v0.3 Research and domain review

Date: 2026-10-20. Internal review reference:
`specialization-v0.3-research-domain-independent-review`.

Reviewer: the separate RES-07/semantic-consumer implementation worker, inspecting
the domain catalog worker's content and coordinator's shared-consumption/Research
integration. This is an internal engineering architecture/security review, not an
external human review, independent real-model evaluation, owner functional closure
or production security sign-off. The reviewer authored the optional consumer and
bootstrap wiring, and later implemented the PostgreSQL receipt hardening; those
changes require the other worker's independent review and are **not** independently
approved by this record. Earlier v0.1/v0.2 source-identity records remain historical.

## Domain content inspected

The shared module contains 34 v0.3 definitions: two domains over 17 task scopes.
Every definition is bounded, versioned, provenance attributed, scoped to its
responsibility/task and classified as actor or evaluator. AI/ML guidance covers
the user's requested model/paper/dataset/metric meaning, comparable methods and
populations, scientific corrections, replication origin and scope limitations.
Cricket guidance preserves fixture, format, tournament/season, innings, as-of
state and corrections. Neither catalog provides static results or executable code.

The formation/conversation instructions preserve original user expression and
clarify material ambiguity without manufacturing constraints or inferred expertise/
fandom. Planning preserves the accepted need and actual operating capabilities;
it cannot reserve money or replace accepted recurrence semantics. World/change
instructions compare exact prior/current propositions and retain historical
identity, uncertainty and provenance. Attention and composition instructions use
admitted findings and policy rather than invented preferences or factual upgrades.
Feedback/learning instructions distinguish presentation preference, factual
correction and durable knowledge, preserve consent/category/retention boundaries,
and forbid inferring employment, ability or stable allegiance from one request.

Seven independently scoped evaluator tasks have distinct criteria: intent,
research, attention, brief, conversation, feedback and learning evaluation.
Their instructions compare proposals to original authorized expression/evidence
and existing criteria; they are not copies of actor instructions and cannot amend
the governing rubric, sufficiency rules or publication authority. AI/ML and Cricket
review instructions explicitly retain scope/corrections/uncertainty and reject
unsupported certainty without demanding invented requirements. Real-model skill
applicability or domain judgment quality was not observed.

The neutral catalog discovers current registered scope metadata dynamically;
domain names do not route application calls. Factory code defines the initial two
domains, while future approved definitions can register through the same contracts.
The bounded model catalog remains at eight entries even though the trusted
registration portfolio supports 64 skill identities. Legacy exact definitions,
approvals and reference-only lifecycle controls remain retained. This review is
linked as separate evidence rather than silently rewriting same-version approvals.

## First substantive action and authority

The actual Research Agent now loads selected investigation expertise before a
substantive provider/query/inspection decision. A model's new same-action skill
recommendation cannot authorize that action: returned references must already be
admitted, and application attribution comes from the retained binding. Generic
research remains valid with no applicable skill. World interpretation is scoped
separately; change interpretation joins synthesis only in its admitted role.
These instructions do not force retrieval, fan-out, six agents or a fixed sequence.

The selector is a separate ordinary model operation over the caller's authorized
durable gateway, never hidden inside a raw provider. Both selection and material
operations retain existing reservations, operation identities, capacity limits,
source-rights checks and pre/post-call authorization. Source/candidate text remains
untrusted data and cannot register or activate a definition. The independent
Research Reviewer selects its own `research-evaluation` criteria. Actor instruction
content is excluded from its prompt and projected context; only attribution and
applicability metadata remain visible. The exact original catalog still participates
in the investigation digest and durable receipt.

Selection replay loads the owner/run-scoped immutable model operation and verifies
kind, status, scope, context revision, catalog, grants and role. An unresolved
selection does not retry or fall back. Registry disable/deprecate checks remain
live; approved version rollout does not replace an old selection. An empty scope
does not issue a selector call or create a permanent negative cache. A deliberate
no-skill choice from a nonempty scope is legitimate and attributed. Explicit
re-admission/revision preserves old bindings rather than mutating them.

## Findings and reconciliation

| Finding | Resolution / inspected evidence |
|---|---|
| Actor instruction content could flow through a full Research catalog into the independent reviewer or planning context. | Reviewer projection now contains metadata only, while the digest retains exact original content. Planning uses the same bounded metadata projection. Independent evaluator guidance is separately selected. |
| An explicit platform session could adopt a newer active investigation catalog despite the Research run's original admission pin. | ResearchExecution admits the original snapshot into the session before selection. Registry identity, current grants and unchanged original scope are checked. Restored selections must be exact immutable subsets of the admission, retaining definitions and approvals. |
| Repeated admission/replay after an unrelated unselected revocation could reject a still-valid selected pin. | Shared `_within_admission` checks exact scoped subsets instead of requiring current-eligibility equality. Original pins and historical results are not rewritten. |
| Locally chosen exhausted-action finish could reach its first substantive synthesis before loading investigation guidance. | Shared explicit `admit` loads the bounded investigation binding before first synthesis; no search/tool authority is added. Financial/action limits still enforce actual dispatch. |

No unresolved high or medium defect was found in this reviewed scope after those
changes. PostgreSQL/explicit-policy publication and bootstrap fixes identified
during integration were implemented by this reviewer and reviewed separately by
the other worker; they are not self-certified here.

An activation appearing only between an already generic finish decision and
synthesis can require controlled re-admission rather than silently changing that
outcome's selected attribution. An originally admitted empty legacy catalog also
remains its exact admission until controlled revision. This is a bounded lifecycle
limit, not permission to edit immutable decision events or historical results.

## Verification and limits

Reviewer-run command:

`.venv-ci/Scripts/python.exe -m pytest tests/unit/test_specialization_domains.py
tests/unit/test_specialization_consumption.py tests/unit/test_specialization_research_scopes.py
tests/unit/test_research_skill_integration.py -q`

Result: **48 passed in 2.08s**, covering actual Research provider decisions and
World/change synthesis with selected full guidance, independently scoped content,
generic fallback, exact replay/pinning, revocation, subset admission, rights/history
fences and representative corruption. Scripted model judgments prove control paths,
not real-model reasoning reliability. No paid/provider/model calls or Holdout work
occurred. Integrated PostgreSQL/Dapr and consolidated verification belong to the
coordinator's final report.

Disposition: **acceptable for the bounded development increment, conditional on
final integrated verification and separate review of this worker's own changes**.
No capability workbook promotion, RES-05 evidence change, browser-deferral removal,
IAM relaxation or production activation is authorized by this record.

## Exact reviewed source identities

Initial source inspection used branch HEAD `6a233d3ec5e0270182afa06cf8032ccd8da4ce68`.
The final source-identity refresh at `571006ef8c809ab978a2ed2c110952e3e1721943`
also inspected the coordinator's additional empty-eligibility event metadata: it
contains an empty scoped snapshot, no instruction content or new authority, and
allows truthful generic continuation without a selector call. The SHA256 values identify actual
reviewed bytes; this document and the reviewer's own implementation files are
excluded. Later changed production content requires affected-scope review.

| File | SHA256 |
|---|---|
| `src/pib/specialization/catalog.py` | `171b0cc6ecb1cecdd28fae4a6d0b74a1fdcb08dd6483b3f490d2d96bb83c8e8e` |
| `src/pib/specialization/consumption.py` | `06091550066ec883769baf698fd75b1593771fc6971bd55fc6926d896a90f5fa` |
| `src/pib/specialization/domains.py` | `ffefb4837f8d8726a0185f4c3b92520d2bdb399ac7995666bfc1f4b5186205f9` |
| `src/pib/agents/research/agent.py` | `76c775554c19c17f81231797428ccea538698bf3041fde73152f4c43d5a3ec96` |
| `src/pib/bootstrap/research_execution.py` | `e9f1c800e44085a107002c4a526f1fa2566e5d623807cef43471f1ef2b9df3ee` |
| `src/pib/model/models.py` | `eed84145f7ce08beed4a747a2947bb70925609ac8f66e1e5c18cfecfce30da7f` |
| `src/pib/runtime/model.py` | `d6f6d366cff6d103132c3873c13898762bfaf9983dbd4598c9625123431e7293` |
