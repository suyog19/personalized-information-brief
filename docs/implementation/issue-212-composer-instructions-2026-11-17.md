# Issue #212: coherent reader composition instructions

This change introduces optional `brief-reader-composition:v0.3` for new admissions,
selecting Composer `brief-composition-v0.15` with existing independent Fidelity
`brief-fidelity-v0.16` and unchanged `final-brief-content-v0.2` wire content.
It implements the Composer/prompt reference-utility slice of #212, building on
#198/#200 and the #205 optional-mapping clarification. It does not claim complete
integrated acceptance of #212.

## Instruction ownership and compatibility

`src/pib/agents/brief_composition_instructions.py` holds the complete new writing
instructions, copied from the externally tested `generic-v15` candidate. Their
UTF-8 text digest is
`5e8846137fc7107f8225779e5eee398ecfdab904fb31f270b82c21562e2187e3`.
This is the LF-normalized text actually read into the study's provider requests,
not the digest of its Windows text file's CRLF bytes.

Only the qualified, all-findings reader-composition path uses this complete text.
It replaces that path's legacy base-string rewrite plus appended reader guidance.
The qualification catalog, authorized presentation input and existing conditional
PDF, change-context, source-rights and capacity guidance remain intact. There is
one existing composition call and its independent Fidelity call, with existing
bounded recovery; no polishing call, new agent, output schema or provider change.

Reader v0.1 and v0.2 retain their original request instructions, admitted version
pins and replay behavior. New admissions default to v0.3. Capability admission and
transactional publication enforce the exact reader pin, including rejecting a
v0.3 run's attempt to publish a legacy or differently versioned composition.
Runtime already resolves the admitted version through the shared registry; no
new orchestration path is needed. Existing stored records are not migrated.

The new reader pin explicitly selects existing Fidelity v0.16 behavior, including
empty/partial qualification mappings. Fidelity instruction bytes, privacy/consent
checks, source permissions, fingerprints and every independent/deterministic veto
remain unchanged. The external quality evaluator is not installed as a runtime
reviewer. The five capability review lanes remain intact; cross-boundary review
of Relevance/Personalization, Evidence/Evaluation and Product/Platform is recommended.

## General failure classes addressed

- An introduction or findings inventory obscures the supported answer and major gap.
- Reported figures and procedures lack the interpretation needed by the reader.
- Practical requests leave the reader to assemble already supported implications.
- Per-entry paraphrases repeat equivalent/general-and-specific qualification meanings.
- Incidental process narration obscures actual evidence limits.

The new instructions require supported answer-first synthesis, necessary
explanations and practical connections before optimizing length. They make
faithful within-field consolidation an editing obligation while keeping complete
original meanings, mappings, field membership and required cross-field copies.
No missing evidence, definition, measurement or reader preference may be invented.

## External evidence and limits

The owner's retained Development study used identical original Composer inputs,
model settings and content schemas. Evaluator v0.2 scores seven reader-utility
metrics independently of factual faithfulness, citation fidelity, qualification
preservation, required coverage and privacy/source-rights gates. It distinguishes
upstream evidence limits from Composer defects without relaxing the quality bar.

The earlier coherent candidate `generic-v13` completed all 35 retained cases:
3/35 unchanged baseline briefs passed a first evaluation, 28/35 candidate briefs
passed a first evaluation, and 23/35 passed two reviews conservatively. These are
different confirmation depths, not interchangeable rates. The subsequent v14
and v15 candidates were developed only against the 11 Development cases. V15
passed 10/11 using the lower of two independent reviews. Its remaining failure
lost the affirmative executable/repeated-test-signal premise from a qualification's
required uncertainty rendering, although that meaning appeared in a finding.
That failure remains a failure; the new prompt does not relax field coverage.

The owner stopped paid testing after the v15 Development reviews. V15 has **no
35-case confirmation and no demonstrated 90% corpus-wide acceptance**. The 24
previously reserved cases had already been inspected for v13 and could not be
presented as fresh independent Validation in a repeat. No official Holdout was
accessed. Earlier failures and uncertain financial exposure remain in the private
owner-held evidence; private inputs, identities, responses and ledgers are not
committed. No additional paid model calls are authorized or made by this change.

For the 11 retained Development cases, provider usage averaged 12,990.3 input /
1,627.4 output tokens for the original calls and 14,012.3 input / 2,356.9 output
for v15. Output counts include reasoning and are not visible-prose word counts.
V15 median composition latency was 16,516 ms (12,328?24,328 ms range). Baseline
latency comparability is not established from the retained response copies; no
latency improvement is claimed. More useful explanations can increase tokens.
These are historical Development measurements, not new execution by this PR.

## Reusable evaluator

`scripts/brief_composer_evaluation/evaluate.py` is the portable evaluator extracted
from the latest external utility. The bundled rubric preserves the exact evaluator
instruction and schema hashes. Campaign-specific paths, operator state, corpus and
approvals are removed. Offline comparison against the 11 retained v15 Development
requests confirmed identical evaluator payload values, including the input strings,
when supplied the same historical-rights records. Preparation is offline by default; an explicit single-call
mode retains approval, cost reservation, usage, failure and no-retry accounting.
See its [usage and comparison rules](../../scripts/brief_composer_evaluation/README.md).

## Verification

Deterministic tests cover instruction/input parity, legacy instruction bytes,
new-run version routing, unchanged Fidelity, optional qualification mappings,
independent vetoes, privacy/binding and publication rejection of mismatched pins.
Evaluator tests use synthetic data and mock HTTP transports, including unknown
charges, incomplete output, invalid deductions and refused retries. They do not
establish real-model semantic quality. Executed commands/results and platform
coverage are recorded in the PR and the verification record below.

### Local execution record (17 November 2026)

Developer worktree branched from `ce117ae5eda17eee893c6745b8277fd1136680ed`.
Python checks used the existing Python 3.11 environment with this worktree's `src`
and root on `PYTHONPATH`. No model/provider requests were made.

| Command / check | Result |
| --- | --- |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | Passed |
| `python -m mypy --platform linux` | Passed: 329 source files |
| `python -m mypy --platform linux scripts/brief_composer_evaluation/evaluate.py` | Passed |
| `python -m pytest tests/unit tests/evaluation -q --tb=short` | 4,199 passed, 146 platform/environment skips |
| Focused portable evaluator checks after accounting typing correction | 9 passed; mock HTTP only |
| Retained external evaluator request parity | Exact payload values for all 11 v15 Development cases; offline |
| `python -m pib.evaluation inspect-corpus --partition development` | 34 Development scenarios; no Holdout inspection |
| `pytest tests/integration/test_reader_composition.py tests/integration/test_final_briefs.py tests/integration/test_personalized_research.py -q --tb=short --maxfail=1` | 55 passed on isolated PostgreSQL 17.6 container |
| `npm test` in `web` | 213 passed |
| `npm run build` / `npm run build:admin` in `web` | Both passed |
| `npx playwright test browser-tests/briefs.spec.ts --workers=1` in `web` | 2 passed: 360px and 1440px; synthetic fixtures |
| `python -m build` | Isolated sdist/wheel build passed |
| `python scripts/check_onboarding_readiness.py` | Tracked-path/link checks passed |

Host evidence is Windows, with Linux Docker PostgreSQL and Linux-targeted static
analysis. PostgreSQL execution used the Windows Selector event-loop policy. The
first disposable-cluster attempt omitted the required `pii_app` role and failed
setup; roles were corrected before the complete 55-test passing rerun. Plain
Windows-target mypy reports existing POSIX API typing errors in unchanged files;
the Linux target is reported explicitly rather than presented as Windows runtime
coverage. An initial non-isolated package build found an older host setuptools;
the passing isolated build installed the project's declared `setuptools>=77`.

Desktop/mobile fixture screenshots were inspected for answer, uncertainty and unmet
need visibility and no horizontal overflow. These checks do not establish semantic
readability of actual model outputs. Full Dapr/Runtime integration, Linux ownership
checks, real macOS hardware and fresh real-model acceptance were not executed
locally. Latest-head hosted Foundation remains required before any merge; this PR
makes no merge or deployment claim.

### Hosted CI follow-up

The first Foundation run on `4d05d67` passed every selected group except Runtime
shard 0 (77 passed, one failed). Its reader journey still asserted the prior
Composer v0.14 default, while execution correctly returned the newly admitted
v0.15. The assertion now explicitly expects v0.15 and still requires independent
Fidelity v0.16. No fixture scenario, execution path, publication check, partition
or acceptance threshold is removed. A new head receives the full normal CI run.
