# Senior UX Engineer — Independent Design Review Charter (Draft v0.1)

Status: the original frozen v0.2 received independent **REVISE** in [review 6654286279](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6654286279). The corrected v0.4 remains **DESIGN CANDIDATE — PENDING INDEPENDENT RE-REVIEW AND OWNER APPROVAL**. This charter separates the designer and reviewer responsibilities; no acceptance is recorded here.

## Review authority and independence

Latest prior verdict: [v0.3 targeted REVISE](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6654967243), closing R01/R03–R07 only within prototype scope and retaining R02 plus new R08/R09. The v0.4 author correction record requests independent assessment of those remaining findings and preservation of closed regressions; it does not amend this charter's acceptance gate.
- Senior UX Engineer must be a separate reviewer (person or independently run agent with separate context/process) who **did not author the candidate**. A critique made by the same assistant that wrote a document does not count as independent review.
- Reviewer receives the frozen designer artifact, journey matrix, product API/current-system context, accessibility standards and project constraints. Reviewer may inspect code/read contracts but has **read-only** authority for the review.
- Reviewer must not implement, approve a merge, relax safety/privacy/evidence gates, run paid providers, or assert user-study results without actual observations.
- Reviewer records findings in an independently authored document/review, with issue references and severity, then provides **ACCEPT / REVISE / BLOCK** recommendation. Design owner makes acceptance decision only after all blockers are closed.

## Materials to review
1. [UX design brief](./design-brief.md) — intent, IA, screen behavior and language.
2. [Journey inventory](./journey-inventory.md) — each user path and failure state.
3. [Architecture and sessions](./architecture-and-session.md).
4. UX Engineer's [candidate workbook](ux-engineer-workbook.md), including wireframes/prototype, design system, copy, 46-row audit and verification. Review the exact frozen revision linked by PR #142, not merely its moving branch.
5. Current Product API and actual frontend code for feasibility checks, not as a style template.

## Mandatory adversarial walkthroughs

1. **Nontechnical first visit:** Understand value, choose example, authenticate, clarify, save, find result without learning product internals.
2. **Older or low-confidence digital user:** Readability, targets, error recovery, nontechnical language, progressive disclosure. Do not assume age causes inability.
3. **Mobile + assistive tech:** 360px, zoomed text, screen reader labels, keyboard/switch, reduced motion, long translated strings and right-to-left readiness.
4. **Returning user:** Multiple topics, one pending question, published results, blocked/disabled monitoring and historic versions; can tell what requires action.
5. **High-risk publication:** No result, withheld result, evidence gap, stale source, PARTIAL/INCONCLUSIVE and authorized published result are visibly different.
6. **Interruption:** Drop network during save/edit/answer, refresh, use Back, reopen browser, open two tabs. No double execution, silent loss or leaked data.
7. **Privacy:** Decline optional learning/use, inspect inferred knowledge, correct/delete/clear, explicit sign-out and sensitive data after Back.
8. **Monitoring controls:** ONE_SHOT vs recurring/bounded, pause/resume/complete, admin OFF, unauthorized, unsupported, expired. Does UX accidentally claim work is happening?
9. **Authenticity of examples:** User understands examples are illustrative, not fabricated actual brief results or guaranteed use cases.
10. **Split deployment:** User app not loading/admin imports; user/app and backend on different origins/hosts; independent frontend version skew.
11. **30-day authentication:** True session persistence, server-side revocation, logout across tabs, expiry, IAM failure and role changes.
12. **Feedback:** Can clearly distinguish chat question, deeper paid investigation, correctness report and personalization consent.

## Scoring (1 to 5, with evidence)
- Clarity for first-time users
- Simple but discoverable information architecture
- Task completion / continuity
- Reading experience for briefs
- Truthfulness about limitations/statuses
- Source transparency / evidence and uncertainty
- Privacy / consent / user control
- Accessibility / inclusive localization
- Failure recovery and long-lived sessions
- Frontend independence / contract feasibility

Ratings are qualitative until empirical usability tests; do not misrepresent them as measured performance.

## Severity rubric
- **BLOCKER:** Fails a mandatory journey, leaks confidential data, silently misrepresents publication/monitoring/session behavior, violates accessibility-critical functionality, or requires impossible/unapproved architecture.
- **MAJOR:** A common task is confusing or inaccessible in important environments; significant source/uncertainty caveat buried; large mismatch against supported API.
- **MINOR:** Readability, hierarchy or consistency issue with a usable workaround.
- **SUGGESTION:** Optional improvement that does not justify delaying core UX.

Every finding must have: `ID`, `severity`, `journey ID`, `reproduction steps`, `observed vs expected`, `source/prototype reference`, `recommended resolution`, `owner`, `closure evidence`.

## Release/acceptance gate
- 100% P0 journeys mapped to either designed & prototyped, explicitly **blocked by backend**, or explicitly **out of scope with owner agreement**. No silent omissions.
- No open blockers or majors; any deferral needs explicit owner risk acceptance.
- Independently confirm no raw internals, diagnostic routes or admin elements in consumer navigation/bundle.
- Realistic **synthetic** examples/copy, no invented tested-user feedback or arbitrary app capabilities.
- Accessibility target WCAG 2.2 AA with planned/recorded manual tests. Automated scanners alone do not suffice.
- Candidate version frozen; reviewer result attached to same exact candidate revision. Any material changes after review require targeted re-review.
- Owner approves the revised design separately before implementation PRs.

## Suggested review report structure

```text
Candidate commit and exact prototype version:
Reviewer identity / independence statement:
Scope and reviewed materials:
Walkthrough completion matrix J01-J46:
Critical findings (severity, evidence, proposed change):
Gaps between UI promise and backend / IAM contract:
Accessibility and localization assessment:
Security/session risks needing specialist review:
Remaining open decisions:
Recommendation: ACCEPT / REVISE / BLOCK
```

The UX reviewer is not a replacement for a security review, IAM approval, technical architecture review or actual usability testing.
