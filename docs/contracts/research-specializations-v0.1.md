# Research specializations v0.1 / shared catalog v0.2 amendment

Status: development implementation under owner-approved RES Architecture v0.1,
amended by [Specialization architecture v0.2](../architecture/specialization-v0.2.md).
The shared registry now lives in `pib.specialization.catalog`; Research retains
its scoped content adapter and compatibility exports. Existing v0.1 evidence is
historical; scoped v0.2 verification is recorded separately.
This contract extends the existing generic Research Agent; it changes neither
CanonicalIntent nor Runtime admission, source rights, financial authority or
independent sufficiency/publication criteria. Functional owner acceptance remains
separate from implementation and scripted tests.

## Trusted definitions and approval

A `TrustedSpecialization` is bounded applicability text plus bounded investigative
instructions, a stable skill identifier, explicit version, provenance reference and
mutually compatible skill identifiers. There is no executable entrypoint. Its
`SkillRef` binds identifier, version and SHA-256 of the canonical JSON definition,
including provenance and compatibility. Registration requires an exact matching
`SkillApproval` with platform reviewer attribution and independent evaluation
evidence references. Registered definitions and approval records are immutable.
An existing version cannot silently acquire different instructions.

The catalog is a small trusted configuration interface owned by the application
and platform. Registration, activation, deactivation, deprecation and rollback are
not Research Agent tools. Platform callers must be separately authorized; this
module does not authenticate operators or confer IAM authority. Untrusted source
content, user-supplied instructions and model recommendations cannot register or
activate skills. The default development registration is code-reviewed repository
configuration; its cited scripted controls do not assert real-model reliability,
production readiness or final owner acceptance.

## Eligibility, selection and composition

Application admission supplies authorized skill identifiers. `snapshot()` returns
only active, nondeprecated authorized versions, with their exact definitions and
approval evidence. At most eight eligible skill identities form a bounded model
catalog. `catalog_entries()` exposes applicability, exact reference and declared
compatibility. Instructions are rendered only for selected references. The LLM
chooses useful capabilities; eligibility does not imply mandatory selection and
there is no domain classifier or keyword route. Generic skills remain available
when selection is empty.

`validate_selection(snapshot, refs)` validates exact references against the trusted
application-owned run snapshot, rejects duplicates and permits at most two mutually
compatible skills. `selection_guidance()` renders only validated selected content.
The snapshot is not model-authored input; callers persist it at trusted run admission.
`catalog.revalidate()` additionally checks the current registry for revocation.
`eligible_snapshot()` refreshes revocations for unselected pinned definitions without
adopting newly active versions; mismatched definitions or approval records fail
closed. Unknown authorized identifiers are rejected rather than silently ignored.
Every operation that uses selected instructions must retain application admission,
including the current program authorization. These instructions cannot grant
provider access, credentials, source rights, consent, budget or publication rights.

## Version lifecycle and historical attribution

A run pins exact approved definitions and references. Activating a new version
changes new snapshots; already pinned versions remain available to their admitted
runs. Platform deactivation revokes all versions for that identity, and deprecation
revokes an exact version, including selections from old snapshots. Both preserve
retained snapshots and historical outputs. Rollback activates a previously approved,
nondeprecated exact version for new runs. It cannot rewrite prior findings, history,
financial records or run attribution. Registered immutable versions remain retained.
The application persists pinned snapshots and selected references in the existing
run state/history; no specialization database is introduced.

An optional operator-owned local control file persists activation, disablement and
deprecation across process restart. `default_specialization_catalog(control_path)`
loads existing controls after registering trusted code-owned definitions. Initial
creation requires explicit `initialize_controls=True`; an existing file cannot be
overwritten by initialization. Custom composition registers all approved versions
before `configure_control_path(path)` (or supplies `control_path` to the constructor
and completes registration before the first lifecycle operation). The file contains
only fixed-schema exact skill references, never instructions, approvals or executable
code. Unknown versions/digests, malformed or missing configured state fail closed.
Snapshot, eligibility and live selection boundaries reload state; lifecycle writes
use flushed same-directory atomic replacement.

This optional configuration is single-writer: one authorized platform controller
serializes mutations; multiple worker readers reload at each boundary. Concurrent
writers are unsupported and may lose updates; deployment must not enable them.
The file must reside in an operator-controlled directory. A local catalog without
a configured file intentionally remains process-local development configuration.
Distributed administration, cross-host locking and production operator UI are
deferred; no new cloud service or database is introduced.

## Domain guidance

`ai-ml-research@v0.2` covers original papers and authoritative documentation,
publication status and versions, benchmark/dataset comparability, methodology,
reproducibility, populations, metric limitations, corrections and competing results.

`cricket-news@v0.2` covers format/tournament/season and fixture identity, live versus
completed states, official scorecards, innings/player/venue identity, timestamps,
corrected scores and results, original reporting and contextual disagreement.

Both skills extend generic evidence reasoning, may compose for a cross-domain
investigation, and preserve unresolved disagreement. They do not supply static
facts or independently establish evidence sufficiency.

## Verification and limits

The deterministic lifecycle contract is exercised by
`tests/unit/test_research_specializations.py`; integrated agent/provider/history and
independent-review evidence belongs to the consolidated RES module record. Scripted
selection is control-path evidence only. Live-model choice quality and domain
investigation reliability require separately authorized evaluation and expenditure.
The frozen evaluation corpus and historical mismatches remain intact.


## Shared scope amendment v0.2

Definitions now explicitly carry domain identity, one of the six conceptual
responsibilities, bounded task scope and governance status, all bound into the
exact digest. Research content is `understand-world`, tasks `investigation` and
`synthesis`, domains `ai-ml` and `cricket`. The shared registry's `snapshot()`
requires explicit responsibility/task; the compatibility Research adapter supplies
`understand-world` / `investigation`. Scoped snapshots reject incompatible roles,
tasks and nonapproved governance even when identifiers are otherwise authorized.
Generic skills remain available when no specialization is useful.

Catalog and durable-control schemas are `specialization-catalog-v0.2` and
`specialization-controls-v0.2`. Legacy snapshots or control files fail closed rather
than silently rebinding old history to new instructions. One domain can contain
multiple responsibility/task-specific skills, without requiring separate agents.
No additional consumer application integration is implied by shared contract tests.
