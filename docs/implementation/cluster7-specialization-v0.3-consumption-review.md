# Specialization v0.3 shared consumption review

Date: 2026-10-20. Reviewed HEAD `fa743d32415a219f7e51955a724997c44d32a969` with inspected file hashes below.
This is a narrow engineering review, not owner acceptance or workbook promotion.

## Independence, method and limits

The registry/domain worker inspected the separately authored shared consumer session
and wrapper implementation. This reviewer authored the catalog and domain content,
so this report does **not** claim independent approval of those definitions or their
semantic effectiveness. During review, this worker implemented the identified
receipt guards and authored the focused tests. Those fixes/tests likewise require
the coordinator's separate integrated review. The reviewer did not modify model
consumers, Research implementation, Runtime authorization or application bootstrap.

Method: read the complete shared consumption boundary and its catalog/domain
interfaces, inspect selection/application/replay paths and task privacy projection,
and execute the unpaid scripted tests described below. Compare actor/evaluator
scopes and instruction metadata flow for architectural separation. No real model,
provider transport, credit or external source was used. External API/model spend:
USD 0. No real-model semantic assurance is inferred.

## Findings and dispositions

1. **Receipt identity validation gap, corrected in `fa743d3`.** Replay originally
   checked successful status and context but not the loaded record's exact operation
   identity/kind or selection-phase attribution. It also accessed missing result
   output via a raw key error. The boundary now requires matching operation reference,
   MODEL kind, selection phase, output presence, exact context/revision/scope/evaluator
   metadata and valid catalog/selection. Failed, STARTED or malformed receipts block
   with no retry, generic fallback or additional model operation. Tests cover each
   rejection. The owning `load_record` callback must still enforce owner/run access;
   this pure module does not replace storage/IAM admission.
2. **Replay instruction-purpose check gap, corrected in `fa743d3`.** Purpose checks
   now apply after both fresh and restored selection, in addition to scoped catalog
   validation and live exact-reference revalidation. v0.3 evaluator definitions are
   independently scoped checking criteria. Historical v0.2 omitted-purpose records
   retain their exact trusted versions under the stated backward-compatibility policy.
3. **Multiple scoped preflights incur extra bounded operations, retained tradeoff.**
   Composing wrappers produces a separate attributable selection operation for each
   admitted responsibility/task, then one material model call. The tests demonstrate
   exactly two selectors plus one material call for two scopes, without selectors
   recursively selecting more skills. Existing gateways must independently reserve,
   trace, screen and account for every selector. Empty catalogs produce no selector.
   This architecture avoids copying a prior actor's instructions across task/evaluator
   boundaries, at the cost of additional operations when several scopes are eligible.
4. **Authored applicability is not semantic evidence, deferred.** The scripted gateway
   selects exact offered references deterministically. It establishes lifecycle,
   replay, attribution and rejection behavior, not whether a real model selects the
   right domain or uses domain guidance well. Independent review of actual v0.3 skill
   content and live applicability evidence remains separately required/authorized.

## Optionality and history conclusions

- No eligible/inactive/uncovered scope is normal generic operation. The material
  request passes through unchanged and no negative binding hides later trusted
  registration, grant admission or activation. Research-only coverage leaves other
  responsibilities generic without a classifier, wait or selection model call.
- A positive selection receipt, including an explicit none choice from a nonempty
  catalog, is pinned for its admitted context/revision. Subsequent operations reuse
  it rather than paying to reselect. `revise()` explicitly admits a different context
  revision; a new revision can select the current active version. Existing bindings
  and durable snapshots retain exact prior versions and approvals.
- Wrong references, wrong digest, unauthorized scopes, revoked selected content or
  changed selected grants fail closed; none silently degrades into generic output.
  Empty-catalog optionality does not excuse corrupt trusted configuration or unresolved
  operation exposure. Selected exact versions remain valid through active rollout
  unless disabled/deprecated or no longer admitted.
- Durable restoration reuses its exact selected snapshot and operation attribution
  without another selector call. It revalidates definitions/approvals, current grants
  and revocation before material use. Failure/mismatch does not discard a charged or
  potentially charged operation receipt.

## Domain and agent separation conclusions

The shared catalog and domain definitions import no agent implementation. Research's
adapter is a compatibility consumer over the same registry. Other tasks receive
separately scoped role definitions, and evaluators receive evaluation-task criteria;
actor-selected references cannot enter evaluator snapshots. Catalog instructions
confer no IAM, provider, financial, consent, evidence or publication authority.

Prior selected domain continuity in selector input consists of responsibility,
task, domain identifiers and exact references. It does not copy prior actor guidance
into the next selector's instructions or input. Each scope still chooses its own
eligible versioned definitions. Material-call metadata preserves composed scope
attribution. The existing accepted intent, sufficiency criteria and independent
veto remain responsibilities of their owning agents/application, not this catalog.

The selection privacy projector validates exact offered references before marking
only their skill/version/digest paths technical. Its rationale remains narrative
for existing Task Privacy screening. This is a narrow source inspection, not an
independent rerun of every gateway/privacy/financial/storage integration.

## Focused verification

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_specialization_consumption.py -q
18 passed in 0.75s

.venv-ci/Scripts/python.exe -m ruff check src/pib/specialization/consumption.py tests/unit/test_specialization_consumption.py
All checks passed

.venv-ci/Scripts/python.exe -m mypy src/pib/specialization/consumption.py
Success: no issues found in 1 source file
```

Formatting checks also passed. This is scripted ModelPort and operation-record
control evidence; it does not substitute for actual PostgreSQL/Dapr journeys or
real-model semantic evaluation. Those are recorded by their owning verification
lanes. No frozen evidence, Atlas file, review ZIP or workbook status was changed.

## Inspected file identities

| File | SHA-256 |
| --- | --- |
| `src/pib/specialization/consumption.py` | `984d3121e00863a75d03dfa162f3d14de5e8c0bc7a08e8f5f03f14e318594e07` |
| `src/pib/specialization/catalog.py` | `171b0cc6ecb1cecdd28fae4a6d0b74a1fdcb08dd6483b3f490d2d96bb83c8e8e` |
| `src/pib/specialization/domains.py` | `ffefb4837f8d8726a0185f4c3b92520d2bdb399ac7995666bfc1f4b5186205f9` |
| `src/pib/agents/research/specializations.py` | `a4b48652e193cc608ca0e40913c0afe98d7629bd093a438ba13fb95c5e37ad6f` |
| `tests/unit/test_specialization_consumption.py` | `78616f354bf70bc043aa16ce88207e3861450943126dbb7086dd7a0f56d2d130` |
