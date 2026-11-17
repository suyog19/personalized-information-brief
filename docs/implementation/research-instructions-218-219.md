# Research instruction integration: #218 and #219

This source change integrates the exact accepted combined offline guidance into
`src/pib/agents/research/skills.py`. It adds no Research action, tool, agent,
service, schema, permission, retry or evaluation stage.

## Source and exact mapping

The owner-approved source is the private `combined218219-offline-20261117-v01`
experiment. `RESULTS.txt`, `section-source-mapping.json`,
`INTEGRATION-HANDOFF.txt` and every inventoried ZIP member were verified before
editing. ZIP SHA-256:
`2735290a0b0bf9859099e683c480252a482b86848f146f6c4c2c09316030a1a3`.
The implementation is based on remote `main` at
`3006f419b2d3c09abf9dda2eb4a45b270285a8a6`, whose original guidance hashes match.
Raw requests, outputs, user records, ledgers and provider receipts remain private
and outside Git. No #220/#221 candidate is included.

| Component | Before | After | Exact guidance SHA-256 |
| --- | --- | --- | --- |
| `SKILLS[name="strategy"]` | v0.1 | v0.2 | `c10643fb3ad1f19db7db73ac5c0605c3c47b1f85cfbd8e4c90fd537bea744f5c` |
| `SKILLS[name="inspection"]` | v0.1 | v0.2 | `cd775fac48b45de12afd50f40caca2956da0efb75e156043e59355fe315ad5a8` |
| Research agent / decision prompt | v0.15 | v0.16 | Exact v0.15 decision assembly retained |
| Synthesis prompt | v0.15 | v0.15 | Unchanged |
| Decision schema / independent review | v0.7 / v0.2 | v0.7 / v0.2 | Unchanged |

Original strategy SHA-256:
`b8da3fc3a5ff4c30f90469e127b5e412fc408503baf1f8a7fd25779f1068c215`.
Original inspection SHA-256:
`67a79ae2c46c805f24a9ccd12cd4c41ab1888d92c2dd2a466e3236e1889f5b04`.
The source diff retains both original bodies in `SKILLS_V01` and shows the
accepted replacements in `_UPDATED_SKILLS`.

Strategy copies accepted #218 Candidate 2 plus the original safeguard restored
exactly once: "Compare inspected windows, history and actual gap closure before
another fetch." Inspection copies accepted #219 Candidate 2 byte for byte,
including its PDF `Page N` and page-local-offset exception. Their skill-list
positions, names and inclusion stay fixed; discovery, evidence, synthesis and
knowledge guidance retain the original definitions. Conditional feedback, PDF,
source-access, directory, specialization, personalization, focused and recovery
assembly continues through the existing mechanisms.

## Historical compatibility

`SKILLS_V01` retains original skill definitions. `DECISION_INSTRUCTIONS_V015`
reconstructs the original rendered skill list inside the otherwise unchanged
assembly. `ResearchAgent(decision_prompt_version="research-prompt-v0.15")`
selects those exact instructions for internal replay; unsupported selectors fail
before model dispatch. New instances select v0.16. This constructor option does
not add a field to ResearchInput, ResearchDecision or a public API.

New Runtime admissions inherit agent/prompt v0.16 through the existing version
envelope. `compatible()` still requires complete equality: a v0.15 retained run
cannot silently resume under the v0.16 deployment. Retained records and approvals
are not rewritten or upgraded. The old selector is a reproducibility capability,
not an authorization bypass. Earlier-version fail-closed behavior is unchanged.
World synthesis v0.2/v0.3, ordinary synthesis and independent-review instructions
and prompt identifiers retain their existing behavior. New decision attribution
must not relabel unchanged synthesis requests.

## Accepted offline evidence and limitations

Seven independent retained Development decisions covered L10-R1, L11-R1, R04-R1,
L03-R1 and Python invalid-heading/recovery/known-section contexts. The combined
candidate changed L10's selected source and removed the unsupported Python
selector, preserving five other action arguments. Scores had five improvements,
fifteen ties and one L11 Resource Judgment regression (4 to 3). R04's score gains
with an unchanged action do not demonstrate improved research behavior.
Both targeted single-section L11 diagnostics also received resource score 3;
no interaction-specific failure was isolated. One sample per condition does not
prove causal independence or universal absence of regressions. That uncertainty
remains part of the accepted evidence; no new experiment is performed here.
Recovery is a conditional check on its original frozen history, not an observed
new trajectory. No subsequent investigation or complete-research coverage gain
has been measured.

## Deterministic verification

`tests/fixtures/research_instruction_versions.json` contains only public
instruction/provenance hashes, schema hashes and scenario labels. It pins the
accepted text, original v0.15 assembly, all other string constants and the six
existing input/output schemas including property order. Synthetic tests compare
old/new payloads and optional assembly, round-trip valid continuation/section
arguments, preserve the PDF exception and prove that an exhausted allowance
adds no model call. They do not hardcode production decisions or establish LLM
semantic quality. Existing privacy, source-policy, financial and review suites
remain required and unchanged in their enforcement.

The accepted decision text adds 1,011 UTF-8 bytes. Runtime's unchanged
conservative quote therefore reserves more tokens when usage is unknown;
an unchanged real allowance can accommodate less subsequent work. The existing
PostgreSQL optional-directory replay fixture crossed its synthetic token limit.
Its initial test allowance now includes exactly that byte difference, with an
assertion preserving its previous headroom. Production limits, quote accounting,
model/tool counts and financial safeguards are unchanged. The original fixture
passes on remote main, fails before this test adjustment, and passes afterward.

Verification commands/results and the latest-head hosted Foundation status are
recorded in the implementation PR. No paid LLM call, live source acquisition,
PIB research execution, deployment or merge is part of this integration task.

### Current-reference maintenance

Three pre-existing golden-request checks now explicitly select v0.15; their
independently captured expected fingerprints are unchanged. Four current QE
mapping digests for active-version assertion files are refreshed, and only the
current static coverage views are regenerated. The reconciliation receipt is
[retained separately](../quality/pr222-registry-reconciliation-v0.1.json).
Mapping identities, selectors, criteria, coverage/acceptance states and all
historical execution receipts remain unchanged; current registry passes stay zero.
