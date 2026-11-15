# Part 1 personalization baseline readiness

15 November 2026. [Issue #188](https://github.com/suyog19/personalized-information-brief/issues/188),
Part 1 only. **HOLD Stage A execution.** The package is ready for review; the complete
T0 release, its installed binding, an independent assessor and separate paid
authorization are still required. Attention and Part 2 remain excluded.

This preparation package can merge independently of #194. Its merge does **not**
authorize Stage A, provider spending or changes to the T0 ingestion work.

The completed T0 source ingestion was merged into `main` via PR #195 while this
preparation PR was under review. Stage A still requires checking its exact frozen
release, installed binding, assessor and funded approval before execution.

## Package and stages

| Artifact | Use |
| --- | --- |
| [scenarios.json](scenarios.json) | Versioned intents, 18 run definitions, cohorts, controls and pending source binding |
| [rubric.md](rubric.md) | Independent research, brief and operational assessment |
| [runbook.md](runbook.md) | Source verification, isolated setup, execution, capture and recovery |
| [report-template.md](report-template.md) | Private evidence inventory and sanitized stage report |

Only the chosen `model_visible_intents` string enters the normal request box.
Everything under `operator_only`, including alternatives and scoring criteria,
stays outside PIB prompts, research tools and source data. Normal authorized
knowledge retrieval supplies the unchanged fixture narratives.

| Stage | Partition | Additional runs | Required next decision |
| --- | --- | ---: | --- |
| A smoke | Development | 2 | Review genuine path, ON/OFF isolation, receipts and final readback before B |
| B pilot | Development | 5 | Review replication, profile suitability, failures and costs before improvement/C |
| C broader validation | Validation | Up to 11 | Freeze evaluated code/prompts first; no tuning on these results |

The packet includes all ten primary users and two optional matched identities,
four matched pairs, three descriptive profile groups and one neutral control.
Stage A orders OFF then ON; B repeats ON then OFF in another clean installation.
No stage starts automatically and no execution has been authorized by this package.

## Confirmed reuse and limitations

Inspection baseline: `f39fc8e099300954edfbab483791608d8e5526f2`, merged PR #192.
At that revision, [Research personalization guidance](../../../../src/pib/agents/research/personalization.py)
is wired into decisions, synthesis and independent Research review. The
[Composer input](../../../../src/pib/core/final_brief.py) contains approved research
but no personal presentation context. Receiving context is verified; semantic
benefit is still unmeasured.

Reuse [paired benefit contracts](../../../../src/pib/evaluation/personalization_benefit.py),
[research export/source audits](../../../../src/pib/evaluation/research_study.py),
[Composer evaluation components](../../../../src/pib/evaluation/briefing.py),
[DEV originals](../../../../docs/contracts/dev-llm-execution-trace-v0.2.md),
[reviewed-user tooling](../../../../docs/development/demo-users.md) and the existing
Snapshot Library. Historical runners bind old studies, budgets or IAM; they are
not turnkey #188 execution commands. This package uses the ordinary UI and manual
authorized exports, with no runner, new application schema or dependency.

Known confounds: personal context can affect Agent #1 before Research; material
accepted-intent differences invalidate pairing. ON runs have privacy-review calls
and constrained recovery paths; attribute those operational effects separately.
Different profiles are descriptive, not causal controls. Two repetitions cannot
establish general reliability. Snapshot lexical search returns at most seven
candidates and six total tools do not imply exhaustive inspection. Corpus gaps,
process-local privacy caches, execution order and model variability can affect
results. Composer differences currently include upstream Research effects; there
is no direct Composer personalization treatment yet.
Academic Demo email identity is unverified and every email has Admin access. Use
a controlled localhost study; owner/task guard evidence is not production IAM acceptance.

## Remaining dependencies and cost planning

The inspected T0 release `5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4`
has 11 sources and no cricket records. It and the Cedar pilot are excluded.
[#194](https://github.com/suyog19/personalized-information-brief/issues/194) owns
completion and launcher selection; this package changes neither. Its approved T0
amendment supersedes the historical 2025 cutoff. Pin the final execution SHA and
one complete 18-record release in the private freeze before any dispatch.

Planning estimates include formation/presentation, Research, reviews, composition
and ON-arm privacy calls. They exclude a paid external assessor; assessment starts
with independent humans. Repairs and larger contexts may exhaust funding early.

| Scope | Calls | Input / output tokens | Token cost estimate | Proposed inclusive funding ceiling |
| --- | ---: | --- | ---: | ---: |
| A only | 35–60 | 0.25–0.8M / 0.02–0.07M | USD0.70–2.30 | USD12 |
| B additional | 95–140 | 0.75–2.2M / 0.06–0.18M | USD2.10–6.20 | USD28 |
| C additional | 200–320 | 1.5–5M / 0.12–0.4M | USD4.20–14.00 | USD50 |

These use repository reference prices of USD2/M input and USD10/M output tokens
from [model_catalog.py](../../../../src/pib/application/model_catalog.py). Recheck
actual pricing and immutable programme compatibility before funding. Proposed
ceilings include unresolved exposure and are **not spending approval**. A+B totals
seven runs/130–200 calls/USD40 proposed ceiling; all stages total 18 runs/330–520
calls/USD90 proposed ceiling. Do not add overlapping Runtime/shared-ledger totals.

## Minimum route to Stage A

Accept the packet, assign an independent assessor, obtain #194's completed release
and verified setup command, freeze exact bindings, then obtain explicit two-run
paid authorization and ceiling. Follow the runbook in a new localhost installation;
seed/verify the matched cohorts, preflight guards and diagnostics, then submit AI-A
once per arm. Review results before any Stage B decision. Failed or withheld
publication is a valid smoke finding, never a semantic success.

Offline package checks validate wording, counts, pairing, fixture pin, controls,
links and current command parsers. They do not establish provider availability,
fresh-install acceptance, independent calibration or semantic quality. No paid,
database, browser or deployment verification belongs to this preparation change.

Preparation verification on Windows/Python 3.11.9: focused package, existing paired
benefit and exact fixture/cohort checks **18 passed**; targeted Ruff lint and format
checks passed. The three CLI help checks (`dev.py up`, `scripts/demo_users.py`,
`scripts/pib_snapshot.py`) passed without starting services. Use the runbook's
offline commands to recheck the package. Full application/type/frontend/integration
suites were not run for this documents/data-only change with one integrity test.
