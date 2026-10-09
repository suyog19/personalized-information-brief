# First briefing — research contracts review checklist

**Status:** Proposed contract review, no implementation or provider schemas frozen  
**Date:** 2026-10-09

## Required bounded contracts

| Type | Semantic authority | Constraints and validation |
| --- | --- | --- |
| ResearchStart | Application | Authenticated owner, saved tracking ID, exact canonical ref/version, immutable run identity, bounded limits and idempotency |
| ResearchRun | Application / Runtime reference | Separate product lifecycle versus Runtime status, exact source version, timestamps, terminal outcome ref; no raw secrets |
| SourceObservation | Research evidence capability | Safe public locator, acquisition time, fingerprint, bounded extract, operation ref, access boundary and retrieval status |
| EvidenceAssessment | Research intelligence with independent checks | Claim/excerpt linkage, support/contradiction, uncertainty, provenance, source independence caveat |
| ResearchOutcome | Research intelligence | Explicit assessed coverage, findings, unmet hard constraints and insufficiency; not equal to successful technical run |
| Briefing | Presentation service | Ordered claims tied to admissible evidence refs, readable summary, citations, limitations, observed-through time; never strengthen source evidence |

## Review checklist before writing model-bound schemas

- CanonicalIntent is loaded by exact owner/version through an authorized repository and never rewritten.
- Explicit current hard source, geography, time and recurrence requirements are not silently downgraded.
- Claims reference real, persisted observations; mere textual URLs never constitute validated citations.
- Contradictions and uncertain evidence can produce partial/inconclusive output rather than invented conclusions.
- Evidence and briefing identities, versions and revisions are bounded and stable.
- Model-bound structured output satisfies **both** local schema validation and actual provider acceptance before being treated as proven; provider acceptance requires an approved paid call.
- Public source content is untrusted; defend against prompt injection, malicious URLs/redirects, oversized payloads and private-address access.
- Exact owner and tracking-version linkage persists across start, recovery, edit, delete and read.
- Browser DTO exposes only user concepts; it does not expose RunSnapshot internals, raw prompts or framework errors.
- Tool result, evidence and briefing retention are integrated into privileged purge/revocation policy, not only hidden from the UI.
- Negative tests cover fabricated citations, conflicting source claims, unsupported certainty, missing required coverage, stale evidence, and cross-owner references.

## Gate classification

- **Ready to draft typed Python contracts and deterministic validation tests:** yes, after design review.
- **Ready to enable a live web research run:** no; external IAM policy, tool-operation cost/replay and retention implementation proof remain.
- **Ready to declare user-facing milestone complete:** no; user manual browser acceptance is mandatory.
