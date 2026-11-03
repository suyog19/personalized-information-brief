# F03/F07 Correction 5: stable evidence-gap references

Baseline: `b4e923ff49080dc70a2be257708736fb57b71c97`, consolidated Product Track branch.
This increment is unpaid engineering verification, not real-model acceptance.

## Demonstrated defect and Gate A

The six-journey browser campaign retained four new, semantically targeted recovery
actions with two actions available. All were converted to finish because the model
paraphrased free-text audit requirements used as exact execution identifiers.
The application then resynthesized/reviewed without acquisition; three results
were withheld after conflicting stopping explanations. Better acquisition was an
opportunity, not proof that those sources would have resolved the gaps.

`test_legacy_paraphrase_reproduces_browser_failure` reproduced the original behavior
before production edits and retains that regression for the legacy contract.
Independent Gate A challenge by `/root/gap_contract_challenge` passed the bounded
design with explicit evidence/receipt/authority guards on baseline reuse.

## Contract and ownership

New admissions pin `research-evidence-gap-recovery:v0.2` in the existing immutable
Research capability snapshot. The root Runtime envelope retains v0.1. The existing application
derives `gap:<digest>:<zero-based requirement position>` from the complete retained
independent review, including its identity and revision. The SHA-256 digest is
losslessly encoded with letters a-p rather than hex digits: generated identities
must not accidentally resemble payment data to unchanged privacy guards.

Only material, outstanding requirements receive references. Established and
REPORTING_OMISSION_ESTABLISHED judgments, nonmaterial requirements and withheld
reviews grant none. The model projection adds `requirement_ref` alongside each
original audit requirement; it does not duplicate or rewrite requirement prose.
Internal alignment is bounded to the existing 40-requirement maximum and validated.
There is no independent inventory, new persistence table or reviewer schema change.

During this v0.2 follow-up only, decision schemas `research-decision-gap-v0.8` and
`research-decision-directory-gap-v0.3` accept up to 20 `requirement_refs`. The prompt
and synthesis attribution carry `gap-recovery-v0.2`. `gaps` remains advisory prose;
references, not wording, select scope. Exact deterministic validation rejects
unknown, stale, fabricated, ineligible or repeated references. A valid reference
does not establish action usefulness, evidence adequacy or publication authority.

Research still chooses the semantic action. Existing source permissions, rights,
financial admission, evidence verification and independent review remain binding.

## Closure, continuation and compatibility

Existing decision/completion records distinguish admitted actions, invalid
references, duplicate acquisitions, exhausted action allowance, voluntary finish
and predispatch admission refusal. Refusal codes preserve financial/model/token
capacity distinctions. Bounded closure metadata records unused allowance and
actual recovery action count; it is included in the independent context binding.

With zero tool actions, unchanged original observation identities, and no prior
synthesis/review receipt (including ambiguity), closure reuses the existing
retained-baseline path. It preserves the original independently reviewed partial
without another synthesis/review pair. Existing current authorization, source
revalidation, Composer/Fidelity and final publication gates still apply.
After any acquisition action, fresh synthesis and independent review remain
required; no baseline rollback or automatic second pass is introduced.

Legacy absent/v0.1 pins retain the prior schema, instructions, projections and
operation identities. Golden requests were compared against the baseline module;
ordinary and v0.1 recovery request fingerprints remain exact. Checkpoints retain
the original full review and action counters; references are derived again rather
than stored as a second inventory. No paid request, evidence or receipt is rewritten.
Rollback must retain a v0.2 reader for already admitted v0.2 executions; never
relabel checkpoints or replay uncertain paid operations.

## Scenario-to-evidence matrix

| Requirement | Controlled evidence |
| --- | --- |
| Paraphrase accepted by reference; strict bad/stale/ineligible refs | `test_gap_requirement_references.py` |
| Similar wording, review/revision binding, full audit alignment | Same file |
| Duplicate action, exhausted capacity, voluntary finish | Same file |
| Original partial retained; new evidence/ambiguous judgment forbid rollback | Same file |
| Current rights still veto baseline reuse | Same file |
| Byte-exact legacy requests and unchanged legacy wire schema | Same file, baseline golden fingerprints |
| Bounded maximum 40-row projection and privacy compatibility | Same file; measured bytes, not provider tokens |
| Acquisition changes coverage after serialized continuation | `test_evidence_gap_capacity.py`: bridge, cold-chain and acoustic measurements, v0.1/v0.2 |
| Fresh independent veto and Composer/Fidelity publication | Same file: controlled positive and veto paths |
| Real PostgreSQL checkpoint, owner isolation and ambiguous operation fence | `test_gap_reference_checkpoint.py` |
| Budget predispatch refusal versus provider ambiguity | `test_evidence_gap_recovery.py`, both contract versions |

No additional mandatory model calls, tool allowances, dependencies or migration.
Zero-acquisition closure saves the existing synthesis/review pair; after acquisition
the existing finishing calls are unchanged. Hashing/serialization adds local work
proportional to the already bounded review. Reference metadata adds at most 4 KiB
per recovery request in the maximum-row fixture, without duplicating user needs,
evidence or mandatory review context. Provider token/cost/latency effects and actual
semantic benefit require separately authorized focused browser acceptance.

## Runtime continuation remediation

The initial unpushed candidate `a1de38002acd0c16e3ca30d50c8a2690fadc2eae`
changed the root capability pin. Independent review ultimately confirmed a Major
defect: Runtime's exact-envelope check rejected pre-Correction-5 checkpoints before
the legacy Research reader could run. The original PASS was withdrawn; no deployment
or push occurred. Model-request fingerprint tests alone did not cover this boundary.

The separate remediation restores the complete root envelope to the baseline
`b4e923f` behavior. Only newly admitted optional snapshots explicitly pin v0.2.
Existing snapshot shapes (including C1 feedback v0.1/v0.2, HTML and PDF pins) remain
valid; absent recovery keys retain the recorded root's v0.1 behavior. Validation
uses a local comparison copy, but dispatch reads only the original durable snapshot.
It never writes an upgraded snapshot or removes the legacy recovery pin. This pin
belongs to ordinary Research and is independent of World/Attention enablement.

No Runtime equality check, operation fingerprint, receipt, financial reservation,
source dependency, recovery limit, schema or stable-reference rule changes here.
There is no new configuration switch, dependency, table, migration or semantic call.

`test_gap_runtime_versions.py` reproduces the original VERSION_INCOMPATIBLE through
actual `RuntimeService.advance` from a PostgreSQL checkpoint. It also retains a
negative broken-root case, tests both contracts through one deployed Runtime and
reconstructs the repository between checkpoints. Real DurableModelGateway fixtures
prove successful receipt reuse and STARTED/ambiguous-failure fences without another
provider dispatch or financial reservation. These are controlled unpaid operations.
Application-admission tests verify immutable re-entry and unsupported-pin rejection;
the Dapr partial-gap-v2 cohort verifies an actual v0.8 decision receipt beneath the
unchanged v0.1 root, alongside legacy and publication-veto cohorts.

Previously admitted root-v0.1 executions can continue subject to their existing
authority, retention, version and ambiguity gates. The never-deployed root-v0.2
prototype remains incompatible rather than receiving a bypass or rewritten record.
Rollback to a reader predating the optional pin safely rejects new v0.2 snapshots;
retain the optional v0.2 reader to continue those executions. Do not relabel snapshots
or replay ambiguous operations. Browser acceptance is still a separate authorization.

Verification bookkeeping: manually reconciled only the current whole-file digest for
`MAP-RES05-CP1-022` after adding the optional-v0.2 Runtime case:
`d21a36ec3e234dba270e52961cc2460d06b0753c01dd38083d229aab75f16720` ? `41f52358cedb2a2e2846a73d2a74401dca3d4da3095cc2e9baa80335ce7c9dba`. Regenerated current static coverage reports; historical receipts, original hashes, selectors,
scenario expectations, acceptance states and frozen datasets are unchanged.

The subsequent [finishing-capacity admission correction](runtime-admission-compatibility-v0.2.md)
restores the complete root envelope to merged main, superseding the earlier
b4e923f root-baseline statement above. New snapshots pin capacity and references
independently; existing request bytes and receipts remain unchanged.
