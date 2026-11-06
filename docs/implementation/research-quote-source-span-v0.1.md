# Research quote-copy guidance v0.1

New research capability snapshots may pin `research-quote-source-span: v0.1`.
Older snapshots without that pin retain their original synthesis prompt and
correction request. The root Runtime envelope and historical operations remain
unchanged. For new pinned runs only, this separately versioned source-span
construction supersedes v0.2's no-quote-rewrite behavior: it does not change
the historical passage matcher or grant the original producer quote authority.

The synthesis prompt reminds the producer to preserve the exact spelling,
spaces, and line breaks of every supporting excerpt, including in assessments
not named by a correction. It must preserve counterevidence and limitations.

Before the existing single reference correction, an invalid quote can be
reconciled to an exact substring of its already cited, admitted observation.
Reconciliation occurs only if a bounded comparison finds a unique alignment
differing in ASCII-space-filled paragraph separators.
The comparison preserves single-line versus paragraph boundaries, meaningful
horizontal spacing, tabs, Unicode whitespace, words and punctuation; two or
more spaces before a newline remain exact to protect Markdown hard breaks.
Reconciliations are limited to 1,024 UTF-8 bytes each and 4,096 bytes in total.
Ambiguous, oversized or substantively altered text is not reconciled.

The original producer response remains in its durable operation receipt. The
independent reviewer receives the original producer quote and exact source span
as untrusted data and must judge whether the resulting claim is supported. The
replacement grants no evidence entitlement, semantic support or publication
authority. The review's versioned reconciliation fingerprint binds that exact
context into its publication-review input fingerprint; historical reviews omit
the field. A separate immutable, owner-scoped run event records the expected
digest before independent review; completion compares that event against the
review digest and, when any reconciliation occurred, binds the review identity
to the latest owner/run-scoped `evaluation.started` event. Removing the digest
or changing the review reference cannot silently alter the expected context.
The original exact-passage,
source-binding, rights, privacy and financial gates validate it. A second invalid proposal is handled by the separately pinned evidence-isolation
capability below or fails without a third model call.
The correction request is included in the existing fingerprint and token/cost
reservation. No change is made to the shared historical passage matcher.

This improvement is generic across sources and does not guarantee semantic recovery.

## Evidence isolation v0.1

New snapshots may also pin `research-evidence-isolation: v0.1`. After the existing
single correction, an invalid supporting quote may be excluded with its dependent
unsupported findings. Valid assessments and original observations remain available;
the result is partial and carries an explicit limitation. Isolation requires at
least one surviving supported finding and fails closed for invalid disputed or
insufficient evidence, foreign references, unsafe dependencies and World proposals.
It does not grant semantic support or publication authority. The independent
reviewer receives the original and corrected proposals, prior quote reconciliation
metadata and all observations as untrusted context, and must assess the remaining
claims and material contrary evidence. A bounded, owner/run-scoped immutable event
binds this context to the latest applicable independent review. All existing source,
privacy, retention, budget and publication gates still apply.

This isolation context is supplied only when isolation occurs. The older successful
reference-correction path does not explicitly carry the prior proposal to its
reviewer. The source observations remain available, but preservation of earlier
model-stated caveats on that path is not guaranteed by this capability.

Scripted provider tests demonstrate control paths, not live-model reliability or
consumer acceptance against a real backend. No additional provider call is made
for isolation. Unsupported or unsafe cases continue to fail or withhold truthfully.
