# Tavily campaign validation record

2026-10-10. No provider dispatch occurred during validation or CI.

| Checked head | CI | Result |
| --- | --- | --- |
| Documentation89c511b414d099610d7b9d9d545fbbc1b5293cbf | [Historical controls, Windows/Linux](https://github.com/suyog19/personalized-information-brief/actions/runs/38061524716) | Pass |
| Documentation89c511b414d099610d7b9d9d545fbbc1b5293cbf | [Foundation Python/web](https://github.com/suyog19/personalized-information-brief/actions/runs/38061524642) | Pass |
| Workbench252af142b81059e1c2a1807fb0eb16f5141b4201 | [Tavily safety/integrity, Windows/Linux](https://github.com/suyog19/personalized-information-brief/actions/runs/38061613059) | Pass |
| Workbench252af142b81059e1c2a1807fb0eb16f5141b4201 | [Foundation Python/web](https://github.com/suyog19/personalized-information-brief/actions/runs/38061613093) | Pass |

Full Python/browser/durable CI jobs were skipped by existing draft-PR policy, not
represented as executed. Locally the repository suite passed737 tests, skipped166
service-prerequisite cases; strict typing150 source files and src/tests Ruff passed.
Workbench33 deterministic tests, Ruff/format, strict typing19 files,117 artifact
hashes/credential patterns, nine denied-network MCP interception checks, the synthetic
parent-mailbox path and22 documentation snapshots/local links passed.

An initial Ubuntu typing failure at54a858d identified Windows-only winreg symbols;
the Windows matrix sibling was cancelled by fail-fast. Correction explicitly targets
win32 in strict mypy configuration because the credential boundary is Windows-only.
No ignore/error suppression, executed code change, historical manifest rewrite or
safety weakening. The executed code hashes and original evidence remain unchanged.

The persistent and committed fresh ledger agree, with nine reservations and a clean
seal at11 credits/USD0, no open jobs or ambiguous outcomes. Original historical
evidence, recovery/activation records, sources and schemas have no diff from the
previous workbench head15a0729426eba08d3f2e4af734d81f3ee7bb22f7. Campaign execution
is independently checked by verify_campaign.py; the old offline verifier's zero
execution field describes historical preparation only.

Both [PR63](https://github.com/suyog19/personalized-information-brief/pull/63) and
[PR64](https://github.com/suyog19/personalized-information-brief/pull/64) remain draft,
open and unmerged. This validation record does not activate the ten blocked paid
cases or close the unresolved provider-wide [gaps](16-final-capability-matrix-and-residual-gaps-v0.1.md).
