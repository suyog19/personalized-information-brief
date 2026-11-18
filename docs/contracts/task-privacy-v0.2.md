# Task Privacy v0.2

Owner-approved correction: [Issue #107](https://github.com/suyog19/personalized-information-brief/issues/107).
19 October 2026. Scope: existing authorized task processing; no private connector,
Google Drive support, new sharing channel or durable-memory permission.

## Separate decisions

Acquisition/licensing, user/resource IAM, provider processing eligibility,
independent content privacy, release/audience rights and durable User Knowledge
admission are separate decisions. A PERMIT in one grants none of the others.
Source owners continue checking exact observations, permits, expiry/revocation,
provenance and authorization before use and release. Privacy does not replace them.

The existing task ModelPort is the sole processing route covered here.
`EXISTING_NON_SENSITIVE_TASK` asserts that bounded processing scope, not a new
provider-specific agreement or authorization to process private datasets. Existing
model configuration/admission guards still apply. Unsupported processing or another
release audience is denied before model dispatch. No new sensitive-private task
processing facility is implemented; use an existing secure facility if supported,
otherwise it remains unavailable.

## Authority-backed assessment context

`TaskPrivacyBoundary` is an internal frozen application value, not an ingress JSON
schema or a capability grant. Owning readers issue it only after resolving exact
records through their existing authority interfaces. Typed references keep their
existing exact-record verification; classification does not exempt narrative.

| Class | Authority and permissible interpretation |
| --- | --- |
| PUBLIC_RESEARCH | Existing anonymous Internet acquisition, exact admitted observation and live display/retention permit, original-source provenance, licence and attribution; not URL reachability or the observation schema's PUBLIC default alone. |
| OWNER_PRIVATE_TASK | Authenticated current owner's existing non-sensitive task records. No private connector/dataset or sensitive private provider processing is added. |
| SHARED_WORLD | Exact source-admitted shared revisions returned and revalidated by the existing World owner. Not private User Knowledge, model assertions or established truth merely by classification. |
| OTHER_OWNER_PRIVATE / UNAUTHORIZED | Deny; no ownership, sharing or access inference. |
| UNKNOWN | Unverified narrative. Ordinary non-sensitive task text may be reviewed, but source/user/model public tags, URLs or citation shapes confer no public/private authority. |

Direct per-part boundary metadata is application-issued. Every value nested inside
`content`, including forged boundary objects, remains untrusted. Mixed focused input
is partitioned at admitted observations and shared revisions, leaving other fields
unverified; the entire mixed request is never labeled public. No fields are omitted
or redacted by this partitioning. Model-generated outputs remain UNKNOWN and retain
full review; citations do not manufacture public status. Whole-document integrity
includes the immutable boundaries; consistency is checked before cache reuse.

## Content decisions

Eligible public papers/news/research may contain findings, necessary counterevidence,
quotations, publication authors, professional affiliations, source citations and
relevant published professional contacts, including work email/institutional address.
These are not prohibited solely because they identify a third party.

Publication, rights or public reachability never waive sensitive-content screening.
Leaked records, genuinely private health/financial/intimate/belief data, sensitive
inferences, private residential/contact information, doxxing, government identifiers,
credentials, authentication secrets and payment credentials remain prohibited.
General public scientific/medical/economic findings are distinct from a person's
private status. Preserve necessary attribution, uncertainty and counterevidence;
minimize unnecessary contact/account material at purpose-specific context selection.
Never indiscriminately remove evidence, infer consent or adopt a public-source exemption.

Technical checks scan all nested narrative, URLs and model text. Independent semantic
review remains mandatory for the whole task payload. DENY, uncertainty, malformed
decisions, unavailability and material objections remain vetoes. No second opinion,
automatic rewrite, blanket PERMIT or retry overrides a veto. Feedback task excerpts
do not become learning eligible; existing Cluster5 consent/origin/independent review
and conservative User Knowledge privacy remain unchanged.

Research's ordinary local output technical scan may reuse the owning service's
exact-record projection for admitted run/canonical/source/checkpoint references.
The original semantic request, policy and operation identity stay unchanged; the
internal document binds the complete original JSON and its owner-scoped cache.
All generated IDs and other unbound values remain narrative. Raw text/JSON never
creates metadata authority. [Implementation and regressions](../implementation/pr230-privacy-ci-blocker.md).

## Versions, diagnostics and compatibility

- Raw task prompt: `local-task-privacy-v0.2`; raw decision shape remains
  `local-knowledge-privacy-decision-v0.1` (unchanged fields).
- Typed document/prompt: `typed-task-privacy-v0.2`; typed decision schema:
  `typed-task-privacy-decision-v0.2`.
- Conversation, focused/research and feedback Runtime capability attribution:
  `task-privacy: v0.2`. Prior in-flight version bindings are not silently upgraded.
- User Knowledge EXCERPT/NARRATIVE prompt remains `local-knowledge-privacy-v0.2`;
  its prompt bytes match merged Cluster5 baseline `50c993b`.
- Task cache/operation keys include policy version and context/boundary fingerprints.
  Old typed decisions cannot authorize v0.2. Reassembly requires fresh source/IAM
  checks; a deserialized context cannot recreate its private attestation.
- Fixed content-free categories include existing privacy reasons plus
  `UNAUTHORIZED_CONTEXT`, `PROVIDER_PROCESSING_UNSUPPORTED` and
  `DISCLOSURE_NOT_PERMITTED`. Bounded application-issued part ordinals, versions and
  restricted package-level fingerprints remain available; no rejected payload,
  arbitrary locator or free-text rationale is logged or archived by diagnostics.

No migration, source grant, IAM permission, retention/consent policy, C4 quarantine,
financial ledger or historical receipt is changed. The recorded THIRD_PARTY_PRIVATE
denial remains an observed result with an unconfirmed exact trigger. New policy and
offline fixtures do not retrospectively explain it or establish model reliability.
Real-model calibration and Cluster6 owner/browser acceptance remain separate.
