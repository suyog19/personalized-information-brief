# Workbench evaluation excerpts (`workbench-evaluation-excerpts-v0.1`)

## Purpose

An external brief judge must check each finding against the source text it cites. PIB
retains a bounded excerpt of every page it reads (up to 6,000 characters, classified
`PUBLIC`). The source-passage release policy shows restricted excerpts, meaning sources
without a display grant, as `[Source passage withheld]` in every owner view, including
the Research Workbench. As a result, grounding and citation correctness could not be
assessed for any of the 9 sources in the 8-run judge pilot of 22 November 2026.

This opt-in returns those retained excerpts to the run's owner, in the Workbench
diagnostic view only, so the owner can evaluate their own runs offline.

## Behaviour

| Condition | Result |
| --- | --- |
| Default (switch unset) | Unchanged: restricted excerpts are withheld everywhere. |
| `PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS=1`, Workbench owner, diagnostic read | Each observation's retained `excerpt` is restored after the passage-safe projection. The view carries `evaluation_excerpts` with the version, the number of restored excerpts and a no-republication notice. |
| Any other field (events, briefs, findings, withheld drafts) | Unchanged: copied source wording is still redacted. |
| Ordinary product reads, briefs, conversation, monitoring | Unchanged; the switch is never consulted. |
| `evaluation_excerpts` without `diagnostics` | Rejected (`NOT_FOUND`). |

## Gates

- `dev.py` forwards the switch only for an Academic Demo with simulated email login,
  when `PIB_RESEARCH_WORKBENCH_DEV_OWNERS` is also set, and only for the exact value `1`.
- The runtime honours it only when `PIB_DEPLOYMENT_ENVIRONMENT=DEV`.
- Workbench authorization is unchanged: allow-listed owner, `pii.context.read`, exact
  saved request version, and owner/tenant match on the canonical intent.

## Rights and use (for review)

- The switch doesn't grant display or redistribution rights. Retention already implied
  internal use only; this exposes retained text to the run's owner for evaluation.
- Evaluation tools that send the text to a model provider (for example the brief judge)
  add a second provider; PIB already sends the same excerpts to its research model.
- Evaluation exports and judgments must stay outside Git and must not be republished.
  `scripts/brief_judge_evaluation/` already refuses output paths inside a Git checkout.

## Usage

```sh
PIB_RESEARCH_WORKBENCH_DEV_OWNERS="<userId>" PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS=1 \
  python3.11 dev.py up --demo
```

Restart without the switch to return to the default.
