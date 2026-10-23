# Specialization v0.3 supplemental World witness: independent review

This addendum extends the World integration evidence identified in
[the Research/domain review](specialization-v0.3-research-domain-independent-review.md).
The reviewer is an internal implementation worker from a different subsystem than
the author of this test, not an external evaluator or an owner acceptance authority.
No production source, RES-05 criterion, accepted evidence or workbook status changed.

## Reviewed path and disposition

Reviewed test:
`tests/integration/test_specialization_world_reconciliation.py::test_domain_scoped_research_reconciles_authorized_retained_world_atomically`.
Exact file SHA256:
`c876ff710ed5cfbef07fd02632583f41d06e675d4946e66377322783c552b758`.
Final inspection used repository HEAD
`4b69d438dd08ae3d631aab26dd9622a2b46cdfde`; the hash identifies the reviewed bytes.

The actual ResearchAgent selects AI/ML guidance before the investigation query and
World/change synthesis. Its independent ResearchReviewer selects its own evaluation
scope. The actual WorldKnowledge service retrieves PostgreSQL history through an
exact fixture-owner/resource authorization callback and retained source-run checks.
The real research completion transaction publishes the corrected World revision;
repeating completion proves idempotence.

Assertions retain the original World revision and previous understanding, both
source-run references, the competing copied report, and the exact fresh source
observations. Historical support is not relabeled as fresh evidence. The final
fixture reloads the canonical PostgreSQL observation order and selects supporting
and competing observations by identity; it does not weaken the stale-review fence.

No blocking defect was found in this supplemental TEST path. This provides a
concrete witness joining domain-scoped Research and authorized World reconciliation
at PostgreSQL publication boundaries.

## Execution evidence and limits

The integration worker reports the final owned PostgreSQL-only Docker execution
under Python 3.11: **1 passed in 6.42s**, no warnings or skips.

```text
python -m pytest tests/integration/test_specialization_world_reconciliation.py::test_domain_scoped_research_reconciles_authorized_retained_world_atomically -q -x -p no:cacheprovider -o addopts= --basetemp=/tmp/specialization-v3-world-attempt2 --junitxml=/evidence/specialization-v3-world.xml
```

The original attempt is retained as `specialization-v3-world-attempt1.log`, its XML
and source receipt: **1 failed, 7 warnings in 9.01s**. It exposed a fixture
observation-order mismatch at the existing stale-review guard. The correction was
limited to this test; the successful result does not erase that experiment.

The semantic decisions are scripted through a direct ModelPort. Runtime admission
and storage are real, but a fixture creates and checkpoints the Runtime record as
completed. This witness does not execute DurableModelGateway or Dapr and does not
establish real-model semantic reliability. The review uses the existing World
proposal review path, not a new RES-05 sufficiency or World-omission review claim.
The authorizations and rights callbacks are explicit synthetic TEST fixtures, not
evidence of live platform IAM or provider permissions. No paid calls occurred.
