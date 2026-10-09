# PII prompt management v0.1

**Date:** 2026-10-09
**Scope:** Engineering support for the existing first briefing milestone. No semantic,
model, cost, schema, authority or Runtime responsibility change.

## Resource convention

Prompts are trusted production/evaluator code, reviewed and versioned in Git. Each
component owns its resource package. Use UTF-8 human-readable `.txt` (or `.md` when
needed), named `<role>-<version>.txt`. Preserve meaningful leading/trailing newlines,
spaces and composition separators. Never add a final newline merely for style when
the original string did not have one. A prompt's identity and its revision are distinct;
existing full identities such as `adaptive-research-v0.5` remain unchanged.

Each resource package has `prompt-manifest.json`, mapping identity to supported version
to `{resource, sha256}`. The shared `pib.core.prompt_assets.load_instructions(package,
identity, version)` uses `importlib.resources.files`, explicit UTF-8 decoding and the
existing portable-LF `text_digest` convention. It neither strips text nor interpolates
context. Missing packages, manifests, revisions, files and checksum mismatches raise
`PromptResourceError` before dispatch. There is no default/latest fallback, prompt
download, external registry, new service, dependency or generic template engine.

Package names/identities/versions are trusted code selections, never paths selected by
user input. Add resources and JSON manifests to setuptools package-data. Verify both
the source distribution and the wheel built from it; verify installed resource loading
from a directory outside the checkout. The independently versioned shared Intent
Semantic Contract keeps its existing projection loader and source/fragment manifest.

## Composition and attribution

Prompt instructions define the role and policy. Skills are separately versioned trusted
guidance; runtime context is per-invocation evidence/data. Source content, user text,
search results and reviewer feedback remain in existing input envelopes and never enter
trusted instruction resources. Do not interpolate untrusted material into instructions.

Composition stays with the owning component, with exact existing boundaries:

- Intent Formation/Fidelity: `role.rstrip() + "\n\n" + shared_contract`.
- Grader: `role + "\n" + shared_contract`.
- Research: `role + "\nTrusted methodology skill:\n" + methodology_skill`.
- Presentation: complete renderer/reviewer resources retain the former shared RULES
  plus role suffix exactly. RULES remains exported for compatibility; prefix tests
  guard against accidental drift.
- Grader rubric/guidance remains a separate model-input field. Its packaged projection
  contains exactly the former rubric (excluding section 19) plus v0.4/v0.5 guidance.
  A source-equivalence test guards the projection; frozen sources are unchanged.
- Tool descriptions remain in the original catalog/input position with exact string
  values and unchanged tool schemas. Public tool revision is v0.1; research-local
  descriptions are pinned with the research v0.5 revision. Methodology has explicit
  v0.1 attribution in its manifest without adding model-visible version text.

`ModelRequest.prompt_version` retains its existing identity/version spelling; presentation
retains its existing configuration suffix. `output_schema_version`, output types,
token limits, model names, provider settings and instruction/input placement are unchanged.
`instructions_sha256` hashes the exact final UTF-8 instruction bytes, including composed
skills, without trimming or newline normalization. `prompt_attribution` exposes that hash
and existing version. Both are ordinary derived properties, absent from serialized
requests and JSON schemas, so durable request identities remain unchanged. Resource
checksums use portable LF; execution hashes bind the actual final string.

Runtime operation attribution and evaluator observation record the final hash/version.
OpenAI adapter diagnostic metadata records them for successful and failed dispatches;
they are not added to provider instructions or provider output schemas. ModelPort callers
can access the same properties, including calls that bypass durable execution. Existing
request fingerprints already bind full input JSON, catalog/context and output schema;
no new private prompt/context logging is introduced. Existing evaluator prompt hashes
and result schemas are retained; frozen evidence is not regenerated.

## Historical recovery, promotion and rollback

Retain immutable historical role resources and their manifests. The generic loader can
load every registered historical resource by exact identity/revision. Historical resource
availability does **not** authorize composing an old role with today's skills/contracts:
use the historical deployment's exact composer and dependency pins. Current Formation
and grader composers still fail closed on unsupported historical assembled revisions.
Missing v0.7–v0.11 Formation resources were never in this base and are not fabricated.

This migration leaves agent/run VersionEnvelopes and serialized ModelRequests unchanged.
Already recorded successful operations replay their recorded response without another
provider call. Legacy rows lacking the new attribution hash remain replayable under the
same exact request fingerprint. Resumed unsatisfied operations reproduce the identical
instructions and context from retained run state; existing Runtime compatibility,
authorization, concurrency, ambiguity and retry gates continue to apply. Tests exercise
actual PostgreSQL replay from old attribution through a fresh repository instance. This
does not extend compatibility to older incompatible Agent/Runtime definitions or grant
permission to retry an ambiguous external request.

For a future revision, add a new file and manifest entry; do not rewrite an existing
version. Pin composition dependencies and update the owning deployment's version envelope
as appropriate, recording the complete assembled hash. Any model-visible instruction,
skill, catalog guidance, shared-contract or rubric change requires separately versioned
semantic Development and Validation evidence with real models and explicit available
budget. Keep HOLDOUT protected. An extraction with exact equality requires deterministic
equivalence, packaging and replay evidence, and claims no semantic improvement.

Promote through a focused PR with review and green applicable CI. Roll back by deploying
the prior Git revision/artifact with its original resources, composer and configuration.
Retain compatible workers/artifacts for interrupted historical runs; never silently
substitute a new version. No automatic merge or deployment is part of this migration.


## Research quality candidate bundles (2026-10-09)

Research now supports explicit immutable bundles v0.5, v0.6 and v0.7 through
`ResearchAgent(..., prompt_version=...)` and `compose_adaptive_research`'s exact
version option. Unsupported revisions fail closed. The role/reviewer/local catalog
share that revision; v0.5 selects methodology v0.1, v0.6/v0.7 select v0.2. Composition
boundaries remain the same. Candidate input includes recorded assessment context;
v0.5 retains its historical input shape. Run state freezes the exact input before
provider dispatch, and the Runtime still requires exact deployment VersionEnvelopes.
A differently configured worker fails closed; recovery must retain its original
model/configuration/envelope. Reviewer prompt and schema versions are distinct:
all three bundles use the unchanged `research-fidelity-v0.5` output schema.

The quality experiment did not satisfy promotion criteria. Deployment defaults remain
v0.5; v0.6/v0.7 are retained for reproducibility, not silently promoted. See the
[quality assessment](../implementation/research-quality-increment-v0.1.md) for
real-call evidence, known defects, final hashes and the preserved browser reserve.
