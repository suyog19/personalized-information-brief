# Research evaluator checkpoint references v0.1

The evaluator's checkpoint `action_ref` identifies an offered observed action; it
does not authorize a new action or establish that the action was satisfactory.
Unconstrained strings could produce a foreign reference and correctly fail the
existing post-response subset guard.

New optional Research admissions pin `research-checkpoint-references: v0.1`.
Execution uses that durable pin, independently of World/admin capability switches.
Legacy snapshots remain accepted and keep their previous schema. The root Runtime
envelope, retained operations and existing failed runs are unchanged.

The evaluator response now uses a per-request Pydantic checkpoint subtype whose
reference is a literal from the sorted, deduplicated offered history (at most 40
items). Response variants retain their existing sufficiency/continuity fields,
limits and independent judgments. Subsets and repeated checkpoint references are
still permitted; this change adds no completeness or uniqueness requirement.
Empty history sets the checkpoint array's maximum length to zero without an empty
enum. Prompt and output schema versions include `checkpoint-references-v0.1`.

The original exact subset guard remains. Invalid responses fail closed, without
fuzzy matching, reference repair, a new model call or retry. An already enabled
audit correction reuses the same constrained response type; it cannot introduce a
foreign checkpoint or weaken its existing negative-judgment controls.

The ModelPort carries the full dynamic schema. DurableModelGateway includes that
schema in the request fingerprint, provider-schema evidence and input reservation.
Stable set ordering preserves schema identity on replay; changing the offered set
changes the identity even if other request data stays equal.

OpenAI and Anthropic intercepted transport tests establish that nonempty literal
sets reach their respective wire schemas. Anthropic's existing projector carries
array length limits as instructions rather than grammar constraints, including
the empty-history zero limit; local validation and the exact subset guard remain
authoritative. No provider projection policy changes here.

Verification is deterministic fixture evidence, not provider/live semantic quality
or end-to-end consumer acceptance. No paid execution, deployment, failed-run
rewrite, publication authorization or rerun permission is part of this change.
