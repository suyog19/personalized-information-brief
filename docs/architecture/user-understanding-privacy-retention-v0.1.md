# User Understanding — Privacy & Retention Policy Candidate v0.1

**Task-processing clarification (Issue #107, 19 October 2026):** [Task Privacy v0.2](../contracts/task-privacy-v0.2.md) separately governs authorized task disclosure and legitimate public research attribution. It does not relax the conservative User Knowledge exclusions or amend this document into a production privacy/retention guarantee.

**Status:** Phase 2B design candidate; NOT an approved production retention/deletion guarantee  
**Date:** 8 October 2026  
**Related:** [Architecture](../architecture/user-understanding-and-personalization-v0.1.md), [minimal contracts](../contracts/user-understanding-minimal-contracts-v0.1.md)

## 1. Scope and principle

This is an application data-handling contract proposal, not legal advice or an assertion of regulatory compliance. PIB may learn permissible, user-beneficial personal context; it must not accumulate secrets or high-risk sensitive information as user knowledge. Conversational processing and *learned memory* are distinct scopes. The application must honestly describe which storage pathways it controls.

## 2. Proposed information handling classes

| Class | Examples | User Understanding action | Other processing |
| --- | --- | --- | --- |
| A — General context | Name, city-level location, occupation, language, general interests | May learn with explicit onboarding consent, purpose limitation, provenance and user controls | Owner-scoped |
| B — Preferences and tentative goals | Research depth, source preference, learning objective, considering relocation | May learn, preserving scope, tentativeness and expiry relevance | User review/correction |
| C — Sensitive personal context | Medical diagnosis/lab result, private finances, beliefs, intimate life, precise home address, government identifiers, sensitive inferences | Do not infer or store as learned user knowledge by default | Only process for an authorized, necessary task under separate safeguards; do not silently record in evidence |
| D — Secrets / card data | PAN/CVV, bank credentials, passwords, tokens, API keys, authentication codes | Never store in learned knowledge | Avoid persistence/logging, redact; if task needs them, use a secure specialized flow, not chat-history memory |
| E — Operational account data | Auth identifiers, explicit notification destination, billing configuration | Must not become narrative memory merely by existing | Separate access-controlled operational systems |

**PII is not synonymous with prohibited data.** Names and city-level locations are still personal data even when allowed for agreed personalization. Exact country-specific regulatory classification and handling need review prior to production.

## 3. Ingress, processing and disclosure response

1. Present clear onboarding notice/consent before natural learning; optional profile entry is not mandatory.
2. At ingress and all persistent boundaries, run layered privacy safeguards: deterministic patterns for recognizable credentials/card-like data, semantic identification of indirect personal sensitivity, access checks, minimization. No claim that either detector is perfect.
3. Task processing may access the minimum necessary information for the explicit request; it must not transform incidental private information into learned facts or preferences.
4. If prohibited information is shared, respond courteously, without echoing the value: "Please avoid sharing sensitive personal or payment information. I won't add those details to what PIB remembers about you." This claim concerns *learned memory*, not universal data deletion.
5. For tasks requiring secure data not suitable for chat, guide users to a separate secure interface if one exists; otherwise request a sanitized version.
6. Beware prompt injection or third-party statements in retrieved content: source text about a person is not automatically a user-authorized personal fact.

## 4. Storage-surface policies

| Surface | Requirements |
| --- | --- |
| User knowledge | Permissible concise narrative only, versioned, owner-scoped, provenance-referenced; no C/D data |
| Conversation history | Separately consented/controlled, bounded retention; raw sensitive data minimized and redacted before durable storage where feasible |
| Eligible learning evidence | Minimized sanitized excerpts or opaque refs; avoid duplicate full transcript storage; record source admissibility and expiry |
| Agent working state and Runtime checkpoints | Prefer opaque refs and sanitized state; encrypt/restrict where durable; never unnecessary raw secrets |
| Requests to external models/tools | Minimize, disclose provider processing policy and protect credentials; access limited to authorized purpose |
| Caches and assembled contexts | Scoped to owner/task, short-lived, version-aware; promptly invalidate corrections, deletions, permission/consent changes |
| Logs, traces, errors, analytics | IDs, states, versions, latency, cost and safe classifications; no prompts, narratives, credentials or raw sensitive excerpts |
| Backups / recovery | Encrypted, restricted, bounded retention; deletion propagation/inaccessibility and eventual purge must be explicitly defined and tested |

Sensitive data can exist briefly in transient memory as part of legitimate processing; any promise of **no storage anywhere** requires a full audited inventory including model provider and backups.

## 5. Retention and deletion lifecycle

Separate distinct actions:
- **CORRECT:** Explicit user statement updates current understanding with precedence over prior inference; invalidate older derived context and cancel/revalidate queued conflicting jobs.
- **RETIRE:** Stop using knowledge deemed stale; policy determines whether supporting evidence is retained for a bounded duration.
- **DELETE:** User-authorized revocation and applicable data purge. Do not keep old content as a hidden tombstone.
- **CLEAR_ALL:** Same guarantees across all learned narratives/evidence as individual DELETE, with separate handling of account data.

Proposed deletion protocol (subject to storage inventory and provider guarantees):
1. Immediately revoke access to targeted knowledge and dependent contexts, stop queued processing using it, and fence ongoing writes.
2. Purge active narrative copies and applicable evidence, embeddings/index entries, caches and derived contexts. Remove source items in other stores only if requested/required by the relevant retention and deletion policy.
3. Maintain a minimal **non-content** deletion barrier (opaque item ID/generation/version) only while necessary to prevent replay/relearning; do not preserve deleted prose.
4. Address backups with a separately disclosed purge schedule and controls preventing reactivation upon restore.
5. Report to the user whether logical revocation succeeded and whether physical deletion is completed, pending or limited by other retention obligations. Do not claim full deletion prematurely.

Do not re-learn deleted information from surviving history. User correction and deletion take priority over queued immediate or reflective learning. Retrieval must re-check consent and knowledge versions before using cached context.

## 6. Independent user controls

- Consent to natural learning is explicit; no silent opt-in.
- Learning enabled/disabled and personalization usage enabled/disabled are independent.
- View all active narratives, their general basis (explicit vs inferred), correct, delete one/all, optionally add permissible information.
- Disabling learning blocks new learning and reflection; disabling usage blocks agent retrieval; neither automatically deletes stored knowledge.
- Clear explanations for unavailable capability, sensitive information rejection, and deletion status.

## 7. Verification obligations

Required non-model tests: cross-user reads/writes, unauthorized evidence refs, consent changes, stale snapshot rejection, duplicate events, deletion vs background-job race, log/trace redaction, backup restore never reviving logically deleted data. Semantic tests: indirect sensitive inference, third-party disclosure, legitimate nonsensitive name/city, task-vs-memory, context-specific preference, accidental disclosure and bounded revision. No privacy-quality assertion may rely on a small model smoke test alone.

## 8. Open production decisions (approval required)

1. **Default retention durations** for conversations, evidence, retired knowledge, caches and backups; no arbitrary figures are approved here.
2. **Legal/privacy posture and jurisdictions**, including consent records, age handling, data residency where relevant and privacy notice.
3. **Provider processing / retention promises** matched to actual selected API contracts and hosting.
4. **Deletion completion SLA** and backup purge behavior; exact meaning of “deleted” in UI.
5. **Permissible context edge cases** (e.g., employer, city vs address, family details) and sensitive-content exception procedures.

Until these are approved, implementation may use strict non-production defaults but must not advertise definitive production retention guarantees.
