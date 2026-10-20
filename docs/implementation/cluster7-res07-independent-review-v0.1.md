# Cluster 7 RES-07 independent narrow review v0.1

Date: 2026-10-20. Review baseline HEAD: `92828804e083bba1d2002d492630f76641e3a746` plus the
working-tree integration files identified by exact SHA-256 below. These hashes,
not HEAD alone, identify the inspected implementation. Subsequent changes require
review of the affected delta. This report does not promote workbook status.

## Reviewer independence and method

The specialization implementation worker reviewed the contradiction implementation
and its dedicated tests/specification/evidence. This reviewer did not author
`contradictions.py`, its tests or its RES-07 behavior/evidence records. The reviewer
authored the specialization catalog and therefore makes no independent approval
claim for that catalog or its own domain instruction content. Cross-domain review
here concerns compatibility of independently authored contradiction policy with
the already implemented domain instructions. This complements, rather than
replaces, the separate integrated architecture/security review.

Method: read the complete contradiction policy, dedicated tests and behavior/evidence
records; inspect guidance composition in research decision/synthesis and independent
review; inspect investigation-context fingerprint and publication receipt checks;
compare domain instructions for conflicting authority, temporal/scope, evidence and
uncertainty behavior; rerun existing adjacent-capability regression tests. No live
model/provider calls, external evidence acquisition or paid evaluation occurred.

## Findings and disposition

No blocking production defect was found in the inspected RES-07 implementation.

1. **Low severity documentation ambiguity, correction requested.** The development
   evidence record describes fixtures as supplying ?independently authored synthetic
   original accounts.? Both passages are authored in the same synthetic test helper.
   The test models separate originating reports; it does not establish independent
   human authorship or model judgment. Recommended wording: ?synthetic accounts modeled
   as separate original reports.? Reported to coordinator for correction. Existing
   explicit scripted-evidence limitations otherwise accurately bound the claim.
2. **Known semantic evidence limitation, retained/deferred.** New scripted examples
   demonstrate population differences, an explicit correction and qualified unresolved
   disagreement. They do not establish real-model discrimination of every geography,
   date, metric, definition or methodology ambiguity, nor a model's evidence-strength
   judgment. The behavior specification already labels these semantic judgments and
   explicitly defers live evaluation under the no-paid-calls assignment. This is not a
   reason to invent deterministic contradiction classification or additional agents.
3. **Known historical reconciliation coverage boundary, retained.** Dedicated new
   contradiction tests reuse existing history/World lineage and freshness controls
   rather than creating a new longitudinal semantic study. Existing historical
   evidence and the `qualified-contradiction-1` mismatch are explicitly retained.
   Owner acceptance must distinguish existing deterministic lineage coverage from
   fresh real-model reconciliation evidence.

## Policy and integration conclusions

- The policy compares exact propositions across event/as-of time, geography,
  population, metrics/denominators, definitions, methods and conditions. Missing
  metadata remains uncertain; publication recency alone cannot establish correction.
- Investigation remains adaptive and admitted: permitted discovery/inspection,
  original methods/data, remaining action and financial limits. Repetition and
  syndicated/preprint/publication versions cannot become independent corroboration
  merely through different URLs. No fixed source count or provider route is imposed.
- Resolution needs inspected target-relevant grounds addressing the alternative.
  Contrary accounts, quotes, limitations and observation references remain retained.
  Reporting disagreement is distinguished from answering the disputed actual fact.
- Existing evidence assessments, World revision proposals and independent reviewer
  criteria remain authoritative. No new store, authorization grant or publication
  authority was added. Material independent objections can withhold publication even
  when the reviewer response label says ACCEPT; qualified disagreement may publish.
- AI/ML guidance's benchmark/population/method/version checks and Cricket guidance's
  fixture/state/timestamp/scorecard checks agree with the generic contradiction
  policy. Neither asks the model to prefer domain prestige or recency automatically.
  Both preserve common origin, corrections, historical attribution and uncertainty.
- The inspected reviewer composition receives contradiction guidance separately from
  research synthesis and explicitly judges skill applicability without granting skill
  content factual authority. Its investigation fingerprint binds selected references,
  pinned catalog and public context. The application checks its expected fingerprint;
  PostgreSQL publication validates the application context receipt, latest decision,
  pinned catalog fingerprint, exact selected references and program grant before
  accepting specialized publication. This is a narrow inspection of that delta,
  not a complete independent review of PostgreSQL/IAM or all publication paths.

## Verification

Executed with repository `.venv-ci/Scripts/python.exe`:

```text
-m pytest tests/unit/test_research_contradictions.py tests/unit/test_research_sufficiency.py tests/unit/test_research_historical_review.py tests/unit/test_res05_foundation.py tests/unit/test_world.py -q
82 passed in 2.16s
```

All seven new contradiction controls and existing adjacent regressions passed.
No fixture result was treated as real-model semantic reliability. Runtime/Dapr,
PostgreSQL and consolidated checks are reported by the coordinator; this narrow
review did not independently rerun them. Expenditure: USD 0 external API/model usage.

## Inspected file identities

| File | SHA-256 |
| --- | --- |
| `src/pib/agents/research/contradictions.py` | `ca796892a00dadb4844d04c55a9726f7cbfdfd680230975aaa761ab37477a85a` |
| `tests/unit/test_research_contradictions.py` | `75a116426823c3aebb4e70f29496af0fbf3e3354e5bc15acb2297410320a6cb6` |
| `docs/implementation/cluster7-res07-behaviors-v0.1.md` | `bf848765d65e5bc7ce209b36563fd41b57f4a387edc656273143ae2416fc1b16` |
| `docs/quality/reports/cluster7-res07-development-evidence-v0.1.md` | `61110726abc8d589540076351bfcbda0f8916d074ea7e3672b1fc91b53105c8c` |
| `src/pib/agents/research/agent.py` | `ea78692d33d21c900f60362decd585079066006e4f590e84f5579f8a06bb75d6` |
| `src/pib/agents/research/specializations.py` | `cca8271298786204c4efe38ec89dcbdf6d1d100bb98b5982dc5716a67a91cc32` |
| `src/pib/bootstrap/research_execution.py` | `494e6f146f93e472d30ad18a6fb5454904cbb1dee8e56e8c1ad5e89f38becd9b` |
| `src/pib/core/research_review.py` | `46a145196c13e242e61c1f913c5993345381a2e278417fe638990a33acc51d33` |
| `src/pib/adapters/postgres/research_execution.py` | `22853bba9b7b2a00cbd0f3a6778a4b68244c2c4b50b6e1da0e0d29564d486145` |
