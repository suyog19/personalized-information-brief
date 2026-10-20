# Optional platform specialization consumption v0.3

Owner-approved development architecture, reconciled with [v0.3 architecture](../architecture/specialization-v0.3.md)
and the unchanged Runtime/CanonicalIntent/publication contracts. These instructions
supplement semantic judgment; they never become evidence or execution authority.

1. The application declares exact responsibility/task and actor/evaluator purpose.
   `SpecializationPolicy` supplies trusted catalog and explicit instruction grants,
   an approval reference and a policy-bound Runtime deployment identity. Source text,
   user content, memories and model output cannot register or activate definitions.
2. `SpecializationSession` obtains a bounded eligible catalog. Empty/uncovered scopes
   execute the existing generic ModelPort request without a selector call. There is
   no per-topic negative cache and no implied downstream specialization requirement.
3. A nonempty scope uses `SkillSelection` to choose up to two compatible exact offered
   references, or none. This is a separately reserved durable operation, followed by
   loading selected full instructions before substantive interpretation/action choice.
   It cannot finalize the answer, grant permissions or amend accepted user meaning.
4. `ConsumerBinding` retains context/revision, responsibility/task/purpose, admitted
   catalog and exact ID/version/content digest. Original Runtime request fingerprints,
   successful selector receipts and application attribution survive restart. Composed
   scoped instructions retain every contribution and share one material model call.
5. Revocation, integrity failures, unauthorized references and unresolved selections
   fail at their affected trust boundary. A revoked selected skill is never silently
   replaced by generic behavior. New active versions affect new admissions, retaining
   approved old run pins unless revoked/deprecated. Explicit context revision permits
   controlled reselection without modifying historical results or receipts.
6. Selectors run through the same current authorization, privacy, cost reservation,
   capacity and replay boundaries as their consumer. Exact offered technical references
   may be projected for Task Privacy; selection rationale remains screened narrative.
   Disabling/changing admitted policy requires version reconciliation, not fallback.
7. Independent evaluators use their own scoped versioned criteria. Actor applicability
   and attribution are context only; actor instructions are excluded from evaluator
   instructions and cross-role task projections. The material critic receives exact
   selected actor metadata in actor_specialization_context, including when its own
   specialized criteria are absent. Runtime retains that opaque metadata separately
   from applied guidance. Existing objections and publication vetoes remain binding.
8. The authoritative catalog/lifecycle is `pib.specialization.catalog`. No arbitrary
   executable loading, agent activation, second registry or new IAM/tool rights exist.
   Default composition remains generic and does not depend on either shipped domain.

Implementation: `src/pib/specialization/consumption.py`, `catalog.py`, `domains.py`,
`src/pib/bootstrap/specialization.py`, `src/pib/runtime/model.py`. Consumer coverage,
actual evidence and limitations are in the [engineering report](../implementation/cluster7-specialization-v0.3-report.md).
