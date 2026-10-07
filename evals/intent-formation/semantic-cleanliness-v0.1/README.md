# Semantic value narration evaluation v0.1

Additive issue #29 coverage; canonical v0.1/v0.2 corpora and HOLDOUT are untouched.
Frozen before model execution: six Development cases and six Validation cases
across unrelated domains. Each partition covers tentative confirmation, subject
correction, geography, cadence, rejected suggestion and tentative replacement.
Validation runs all six cases with three trials. Do not tune to Validation failures.

Run `python scripts/run_semantic_cleanliness.py --output <new ignored results dir>`.
The runner compares archived baseline Formation/Fidelity and shared instructions
against current instructions on Development; performs full canonical Development
regression and three-trial canonical/supplement Validation. All semantic grading
uses real calls. Seeded contamination exercises the real production Fidelity and
Formation revision loop; deterministic injection supplies an initial candidate
only and is never presented as semantic-quality evidence. Clean and world-facing
status controls measure false positives. Review metadata, original conversation,
source refs, artifacts, versions and hashes remain separately available.

Grader v0.5 adds the representation gate without changing prior hard requirements.
Automated grading is provisional and not newly human-calibrated. Inspect cited
source evidence and report failures separately, never average away hard violations.
