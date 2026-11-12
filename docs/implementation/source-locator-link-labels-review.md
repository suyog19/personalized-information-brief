# Descriptive source-link metadata: separate review

12 November 2026. This is a bounded follow-up proposal, not an implemented source
ranking rule or evidence of improvement in a real-model journey.

The generic failure is reproducible: a source anchor labelled “previous” can have
a descriptive title, yet `ContentText.extract()` returns only its visible anchor
text. The inspector keeps the first admissible unique URL and the application
keeps an existing candidate over a duplicate. Descriptive information can be lost.
The motivating run did not have the correct locator until its last initial tool
action; this metadata weakness cannot explain the first guessed URL.

A small correction is justified as metadata fidelity work: retain bounded
source-supplied accessible/title text alongside the anchor label, and allow a
descriptive duplicate to enrich that same locator without changing order or
authority. Preserve exact href, source observation, rights, labels' untrusted
status, inventory bounds and text/excerpt coordinates. Secret/unsafe metadata
must still be withheld. Do not introduce semantic URL ranking or prefer a topic.

It must be independently versioned at the inspection request/result boundary:
current cached receipts and historical provider-visible candidate projections
must not change. Default extraction and existing admitted requests remain exact.
No new network request or LLM call is needed; a bounded metadata field can still
increase future model context and must fit its existing profile.

Before implementation, cover descriptive title/accessible-name preservation,
duplicate URL labels, malicious instructions/secret attributes, denied URLs,
inventory caps, unchanged content coordinates and legacy cache fingerprints.
Keep this proposal separate from the qualified-gap and locator-guidance changes;
their correctness and activation do not depend on it.
