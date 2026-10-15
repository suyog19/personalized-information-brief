# Cluster 3 security and cross-boundary review preparation

Prepared for review, 15 October 2026. **Independent human review has not occurred.**
Cluster 1/2 exceptions do not apply. This checklist is an implementation review aid,
not security certification or permission to merge, deploy, change IAM or spend.

| Boundary | Implemented control | Evidence / remaining review |
| --- | --- | --- |
| Trusted identity | Existing authenticated Principal and platform-derived owner/tenant scope; no model/browser owner field | Existing negative suites and new world owner/tenant tests; real DEV IAM preflight passed for the bounded study; owner browser UAT remains separate |
| Knowledge admission | Application-allocated opaque identities; exact expected revision; current inspected evidence; reviewed envelope and source attribution | `WorldUpdate`, `ResearchAgent.propose`, `commit_world`, SQL guard; inspect canonical authority across Research/Evidence lanes |
| Sharing | Initial owner-bounded reuse only, with `pii.context.read` for every source tracking resource | No public/global promotion or inferred organization membership; broader WLD-09 review deferred |
| Source rights | Existing permit, current policy and lineage revalidation before release/replay/model/commit/product reads | Local fixtures cover denial/expiry/withdrawal; automatic delivery of outside rights revocations is not established |
| Retention | Earliest contributing deadline; flattened dependencies; source withdrawal invalidates consumers and final copies; existing privileged purge removes narratives and Runtime copies | Migration 0022 plus source-copy regressions; backup/replica erasure remains unverified |
| Retained controls | Version/replay/dependency identities contain opaque refs, counters, times and digests, without source narrative | Model cannot allocate semantic names into permanent identity fields; review lawful control-record retention separately from source content |
| Mutation | Independent v0.3 review, atomic application transaction, scoped lock, immutable versions/replay barrier | Exact-version conflict preserves research and commits no subset; semantic identity precision still requires model evaluation |
| Publication | Existing research veto and immutable final history; world-aware composition v0.2/fidelity v0.4 additionally retain change qualifiers | No automatic history rewrite; four production output schemas accepted by the provider; semantic/fidelity evidence and limitations are in the delivery report |
| External execution | Existing durable budget reservations/unknown-charge barriers; knowledge retrieval is free local work | Bounded owner-authorized model testing and hosted CI are recorded in the delivery report; original failed operations and reservations retained; no reserve release or DEV deployment |
| User Knowledge | Separate store/capability; no learning, consent or personalization changes | Review lane 4 must verify the boundary; no user-specific conclusion may become shared world truth |
| Untrusted text | Existing technical privacy scanner; observations and prior narratives are data; React escapes text and restricts links to safe source URLs | Scripted instruction/HTML cases and browser regression; no claim of complete prompt-injection resistance |

Migration 0022 adds data-table grants to existing database roles for this artifact
family, and permits the existing lifecycle role to insert final-source revocations
when removing dependent content. It creates no principal, membership, platform IAM
action, source license or new cleanup authority. Review these grants and trigger
locking under Product & Platform and Evidence & Independent Evaluation.

Expected reviews before merge: Research Intelligence; Evidence & Independent
Evaluation; Ongoing Fulfilment & Meaningful Change; Relevance & Personalization;
Product & Platform. Record actual reviewers and exact reviewed commit later.
The author has performed local control-path inspection; that is not independent review.
