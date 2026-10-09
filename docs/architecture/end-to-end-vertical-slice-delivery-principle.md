# End-to-end vertical slice delivery principle

**Status:** Agreed engineering principle; implementation roadmap remains illustrative  
**Recorded:** 2026-10-08  
**Applies to:** PII development in `personalized-information-brief`

## Principle

> Build PII through small, complete, measurable vertical slices. Each iteration must deliver additional end-to-end user value while preserving existing capabilities. Start with a simple but real implementation of the entire user journey, then incrementally deepen its intelligence. Architectural complexity must be justified by demonstrated requirements or measurable improvements—not implemented merely because it appears in the long-term vision.

This is **vertical slice development with evolutionary architecture**, in an LLM-first system. It is not a mandate to implement every downstream capability before shipping the first slice, nor a commitment to any particular agent topology.

## Why this matters

The previous PII effort implemented substantial responsibility-specific components before the user could experience the complete information journey. The newer repository already has Intent Formation, a shared Agent Runtime, persistence, services, a demo UI and user knowledge learning. The next increment should leverage those foundations to produce a useful information outcome, rather than first completing another isolated architectural subsystem.

### First target experience

1. A user expresses an information need and saves the accepted CanonicalIntent.
2. PII investigates the need with real, bounded research operations and adaptive reasoning.
3. PII evaluates and preserves enough evidence and provenance to support its conclusions.
4. PII presents a genuinely useful, evidence-backed briefing to the user.
5. PII persists findings and sufficient research continuity so a later investigation can build on what was learned.

The **first slice** may keep knowledge reuse minimal, with richer reuse introduced as its own subsequent end-to-end improvement; it must not claim unimplemented memory intelligence. Do not silently weaken user Intent to fit a narrow research capability. Surface material limitations clearly.

## Acceptance rule for every iteration

An iteration is a complete value-adding vertical slice only when:

- **Visible user value:** State the new capability or measurable improvement from the user's point of view.
- **Complete executable journey:** Demonstrate the capability from user entry through relevant AI/services/tools and persistence to the observable result. No mocks in the critical demonstrated path; deterministic or mocked components may still be used in tests.
- **Evidence of quality:** Define representative scenarios and acceptance criteria up front. Verify the improvement with direct observations, not just green unit tests or an agent-generated success claim.
- **Reliability preserved:** Existing supported journeys and hard constraints continue to work. Include necessary failure, ownership, budget and recovery checks proportionate to the slice.
- **Bounded investment:** Agree scope and paid-model/tool budget. Keep local-development expectations distinct from production-hardening requirements.

A cross-cutting prerequisite or internal infrastructure task is allowed when it clearly enables a named upcoming vertical slice. Such tasks do **not** by themselves count as delivering a new user-facing capability.

## Illustrative evolution (not a frozen roadmap)

| Slice | New end-to-end value | Demonstration |
| --- | --- | --- |
| 1. Useful briefing | A saved need leads to real investigation, evidenced findings and a usable briefing in the UI | User can inspect findings, citations and limitations |
| 2. Research that remembers | The same journey consults and reuses relevant historical findings | A follow-up run demonstrates correct reuse with freshness/provenance checks and reduced redundant work where applicable |
| 3. Meaningful updates | Follow-up research distinguishes repetition, new evidence, corrections and actual world change | Updated briefing reports substantive changes and can truthfully report no meaningful update |
| 4. Personal intelligence | Authorized user knowledge and exposure history influence relevance and communication | Improved prioritization, fewer unnecessary repeats, preserved explicit Intent authority |
| 5. Specialized intelligence | One optional, approved domain specialization improves the complete journey | Domain-specific quality gain demonstrated against the generic baseline |

Order, boundaries, and contents may change with evidence. Capability ideas such as vector retrieval, graph relationships, multi-agent collaboration, MCP, additional orchestration, or admin-managed skills are **options**, not prerequisites or defaults.

## Architectural discipline

- **LLM-first, not LLM-only:** use models for semantic reasoning where valuable; enforce authorization, consent, budgets, integrity and canonical state mutation outside unconstrained model authority.
- **Do not equate the original six responsibilities with six agents.** Dedicated planning, integrated research, selectively delegated specialists, and hybrid workflows remain architectural alternatives.
- **Keep World Knowledge, User Knowledge and Exposure History conceptually distinct**, with appropriate information-boundary and provenance protection.
- **Reuse before reinventing:** prefer the existing Runtime, service layer, UI and persistence until observable requirements show a gap.
- **Minimize speculative infrastructure:** avoid universal ontologies, premature graph/vector infrastructure, generic plugin platforms and elaborate multi-agent coordination before experiments justify them.
- **Evaluate evolution:** each architectural complication must earn its maintenance, latency, cost and reliability burden.

## Scope clarification

Complete **end-to-end value** does not mean production-grade completeness. Local development may constrain scenarios, users, sources and operating limits; the demonstrated happy and representative failure paths must still be real and truthful. Production deployment, broad scale, enterprise administration and full automation can be deferred without misrepresenting current capability.

## Related exploration

See the [adaptive intelligence architectural exploration](adaptive-intelligence-exploration-2026-10-08.md) in PR #43, which is intentionally unmerged as of the recording of this principle. The exploration contains working hypotheses and open architecture alternatives; this engineering delivery principle does not decide them.
