# Fidelity optional qualification mappings: implementation candidate

16 November 2026. Local branch `fix/fidelity-optional-qualification-mappings`,
based on main `d57b8c2dd4b374de358e4658c133b856638b4d37`.
Owner authorized this narrow implementation and unpaid local verification.
**Ready for engineering review; real-model correction remains unverified.**

## Correction and evidence boundary

The retained #205 P0 reviewer rejected an empty mapping array even though all six
original qualifications appeared exactly in the corresponding visible limitations.
The investigation found no missing reviewer input or deterministic preservation
defect. Misinterpreting optional mappings is confirmed; a particular ambiguous
instruction causing that response remains a hypothesis.

New reader Fidelity guidance explicitly permits empty and partial mappings. Each
unmapped qualification must remain exact in its corresponding visible array.
Each mapped qualification must have its specified visible rendering there and
preserve its complete meaning, including negation, time, population, methodology
and scope. Identities alone prove no semantic fidelity. Omitted, weakened,
misleading or misplaced qualifications remain defects.

The generation instructions, catalog, per-entry validator, payload projection,
revision bound and independent veto policy are unchanged. No automatic ACCEPT,
objection filtering, identity-map insertion or extra model stage was added.
Citation, unsupported-claim, privacy, source-rights, consent and material-objection
publication checks remain mandatory.

Private forensic authority: `engineering-decision-report.md` and
`forensic-reconstruction-py311.private.json` under
`C:\Users\ADMIN\pib-assessments\independent-205-20261116\fidelity-investigation-v1\`.
Original P0 record pairs are 69/70, 77/78, 85/86 and 93/94 under the campaign's
`cases/P0/research-originals`. Those records were read, never edited or executed.
This report contains no original user/model content. Assessment and implementation
used Codex source inspection and deterministic checks, not human or statistically
independent semantic review.

## Version and compatibility decisions

| Immutable optional reader pin | Composer prompt identity | Fidelity identity | Content schema |
| --- | --- | --- | --- |
| v0.1, retained | brief-composition-v0.13 | brief-fidelity-v0.15 | final-brief-content-v0.2 |
| v0.2, new admissions | brief-composition-v0.14 | brief-fidelity-v0.16 | final-brief-content-v0.2 |

The existing snapshot builder defaults to reader v0.2 for **new** admissions;
this adds no enable switch. Composition must already be enabled and admitted,
with the root qualification-rendering v0.1 dependency. Disabled composition retains
inactive reader metadata without changing Research or Attention behavior.
Manually constructing the legacy Composer with `reader_composition=True` retains
its v0.1 default; runtime always passes the exact durable admitted pin.

The tuple is defined centrally in `core/final_brief.py`. Admission rejects unknown,
malformed or root-injected reader pins. Runtime uses that tuple for model requests
and composition-started tracing. Model-operation fingerprints/receipts already
bind prompt instructions, identity, schema, inputs, principal and version envelope;
this change preserves those mechanisms. Publication checks the exact admitted
reader tuple even without personal guidance, including mismatched withheld
records and attempts. A v0.2 all-findings admission cannot fall back to the neutral
path. Selected Attention execution remains on its existing contract.

No Runtime root bump, migration, response-shape change or historical backfill.
Original v0.13/v0.15 guidance strings and historical read methods remain intact.
Synthetic legacy requests and resulting compositions have fixed baseline hashes
in the regression tests, with personalization OFF and ON. A private deterministic
reconstruction also matched all four original P0 input strings byte-for-byte on
both baseline and candidate; instruction prefixes matched before the common
output-capacity suffix. This is request-construction verification, not a #205 rerun.
Same-policy durable replay returns the retained receipt; cross-policy replay at the
same operation identity conflicts without dispatch. Stored legacy and new
publications retain exact attribution and idempotent readback.

Implementation references:

- [Reader guidance](../../src/pib/agents/brief_presentation.py) and
  [Composer request routing](../../src/pib/agents/brief_composer.py).
- [Version tuple and publication validation](../../src/pib/core/final_brief.py).
- [Immutable capability admission](../../src/pib/application/research_capabilities.py)
  and [runtime event/request routing](../../src/pib/bootstrap/research_execution.py).
- [Transactional persistence/publication guard](../../src/pib/adapters/postgres/final_briefs.py).

## Requirement / scenario / test / result / evidence matrix

This is the change-specific QA matrix, supplementing the existing capability
workbook and [QA standard](../development/capability-development-qa-standard.md).

| Capability / requirement | Scenario and prohibited result | Tests | Result / evidence |
| --- | --- | --- | --- |
| Composer/Fidelity optional mappings | Empty, partial, identity and faithful paraphrase maps preserve every required array entry; no total-map requirement | `test_reader_qualification_policy.py::test_optional_map_preserves_all_original_qualifications` | PASS; exact payload/catalog and v0.14/v0.16 requests, two roles |
| Qualification structure | Missing or wrong-array caveats/unmet needs, foreign/duplicate map IDs, invisible mapped text and unknown citations never publish | Same module: omitted/misplaced and structural defect tests | PASS; structural failures do not acquire a reviewer ACCEPT |
| Independent semantic veto | Negation, time, population, methodology, unsupported claim and citation objections remain binding, including ACCEPT + MATERIAL | Same module: material objection tests; `test_brief_fidelity_boundary.py` | PASS; scripted judge faults remain WITHHELD; no proof of real-model detection |
| Rights and personal authority | Exact qualifications confer no source-display permission; stale/revoked/forged personal binding confers no authority | Same module rights test; `test_reader_composition.py` unit/integration | PASS; rights veto and consent/generation guards retained |
| Version authority | New default v0.2; explicit old v0.1; malformed/dependency/cross-pair/schema/review/downgrade failures | Policy unit tests; integration tuple test | PASS; mismatches rejected transactionally, no publication |
| Runtime attribution/replay | Exact durable pin controls requests and events; old receipt cannot authorize new policy | `test_capability_composition_execution.py`; policy durable receipt test | PASS for both pins; no second scripted dispatch on replay/conflict |
| Historical compatibility | Legacy full serialized requests/composition unchanged; stored publication readback/repeat finish unchanged | Policy golden tests; integration reader tests | PASS; hashes captured on d57b8c2, no historic payload committed |
| World/history continuity | Initial and subsequent prior/current understanding retain uncertainty/limitation arrays | Policy World tests; existing final-brief tests | PASS at request/validation boundaries; no new real longitudinal quality evidence |

## Verification and retained failures

Windows, Python 3.11.9. No real model/source/provider calls. Dependencies used the
existing Python environment; frontend dependencies were installed from the local
npm cache with `ci --offline --ignore-scripts`.

- Final focused Python collection: **393 passed**, two existing Pydantic serializer
  warnings from deliberately malformed legacy tests.
- Real PostgreSQL 17.6: **40 passed** across reader composition, final briefs and
  personalized research, including both reader pins and negative publication tuples.
- Ruff lint and format checks passed for source and changed tests.
- `mypy --platform linux src`: **328 source files passed**, executed on Windows
  against the Linux type target. Native Windows mypy retains 49 existing POSIX-only
  errors in seven unrelated files; no native clean pass is claimed.
- Frontend: **213 web tests**, **30 consumer tests** passed; web, Admin and
  consumer TypeScript/Vite builds passed. No UI code changed.
- Onboarding/link readiness passed: 5,356 tracked paths, 2,392 relative Markdown
  links. Staged whitespace checks passed. This scan is not a privacy/history clearance.

Exact commands, outputs, canonical legacy hashes, original-request construction
results and failure history are retained privately at
`C:\Users\ADMIN\pib-assessments\fidelity-mapping-implementation-20261116\`.

Earlier failures are not erased: the first focused run had 1 failure from an old
fixture implicitly inheriting the new default; it now explicitly selects its legacy
pin. A new-test run had 8 failures: six invalid synthetic SUFFICIENT/unmet fixtures
were corrected to eligible PARTIAL, and two exposed malformed list pins, now refused.
An expanded run had 4 failures from enforcing a qualification dependency on disabled
composition; the check now applies when composition is enabled, preserving unrelated
Research/Attention snapshots. Format checks identified one indentation error and
one test wrapping issue, corrected without behavioral changes. No frozen evaluation
expectations changed.

The initial disposable PostgreSQL database failed migrations because test roles
were absent (the first collection was interrupted; an isolated failure confirmed
the cause). Existing repository role bootstrap was applied in this task's container;
verification used a fresh separate database. The failed database/logs were retained
during verification. No production, demo, campaign or unresolved financial state was
reset. Only one task-owned PostgreSQL container was created; no application/Dapr
stack or Docker environment recreation was performed.
That container was stopped after verification; its failed and verified databases
remain retained with a private diagnostic log.

Dapr workflow, full repository FAST/integration, browser, fresh-clone and macOS
acceptance were not executed. The existing Dapr reader assertion is updated for
the new-admission tuple but remains unverified here. Real execution-step and
PostgreSQL integration evidence do not replace that end-to-end gate. No hosted CI,
push, PR, merge, deployment or paid calibration occurred.

## Review, risks and #189

Self-review found no need to change qualification semantics, Research, World,
Attention, Runtime authority or publication safeguards. Review is recommended in
Evidence & Independent Evaluation and Product & Platform lanes, plus the ongoing
fulfilment lane for history interaction. This is author self-review, not an
independent architecture challenge or owner semantic acceptance.

This is an engineering-review candidate and a suitable **separately attributed
candidate baseline** for #189, pending review and authorized semantic calibration.
It is not evidence of improved reviewer reliability or meaningful-change detection.
An unchanged #189 baseline may retain d57b8c2 and its known false-refusal risk.
Initial and subsequent publication can both encounter that risk. A withheld
publication must block any dependent sequence; it cannot become invented history
or a no-change result. The parallel #189 worktree was not edited.

Legacy v0.1 and neutral v0.12/v0.14 retain their original fallible policies.
The new wording can still be misunderstood; exact text and mapping checks cannot
detect every misleading narrative. An internal ACCEPT with no objection can still
be semantically wrong. Rollback for future admissions means explicitly selecting
the old pin in a separately reviewed change; never relabel or migrate admitted runs.
The separate $0.208014 unresolved Research obligation remains untouched.

## Proposed calibration: separate approval required

Freeze eight newly authored synthetic, non-frozen calibration cases: valid empty,
partial, identity and faithful paraphrase maps; then a missing/wrong-array case,
a negation weakening, a combined time/population/methodology weakening, and an
unsupported-claim/citation defect. Include initial/subsequent World history across
the valid cases. Freeze input, permitted alternatives and expected objections before
dispatch. Run the identical Fidelity input under each reader policy: **16 attempts
maximum, one per case/policy**, no Composer, Research, extra stage or selective retry.
Assess false rejection and false acceptance separately, retaining every result.
This small screen is not a statistical reliability claim or #189 acceptance.

Illustrative tariff assumption only: $2/million input tokens and $10/million output
tokens, with at most 40,000 total input and 2,500 output tokens per attempt.
The token-bound maximum is **$1.68**; propose a separate **$2 inclusive ceiling**
with stop-on-unknown-charge behavior. Current prices/model/provider, full schema
input allowance, authority, reservation and eligible versioned execution interface
must be pinned and approved first; if they do not fit, do not dispatch.
No new calibration runner or execution authority is added by this patch.
This proposal grants no paid permission and never reopens #205 or uses frozen
Development, Validation or Holdout cases.
