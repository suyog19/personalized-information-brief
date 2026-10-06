# Final versioned human adjudication v0.3.2

The user reviewed IF-DEV-021 under the shared semantic contract v0.1 and corpus-v0.2 reasoning. Both explicit constraints are preserved; feasibility is not logical contradiction; no value is guessed or weakened; the conditional clarification is defensible but not universally required.

Compared with `calibration-human-adjudication-v0.3/labels.jsonl`, only UNCERTAINTY_HANDLING changes UNCERTAIN ? PASS. CLARIFICATION_DECISION_QUALITY remains PASS. Whole REVIEW_REQUIRED remains because the historical scenario specification is disputed. All other judgments, including IF-DEV-024 provenance PASS, remain unchanged.

The earlier interpretation mixed semantic confidence with an outdated single-outcome expectation. The new interpretation separates confidently judgeable behavior from specification diagnostics. This is a new version, not a rewrite of accepted v0.2.2 labels or either prior adjudication/calibration artifact.

`labels.jsonl` uses the existing complete HumanLabel format. `adjudication.json` records the reviewed change, rationale and previous/new hashes. The new labels are not supplied to the model; only the post-run comparison reads them.

This is the final refinement on the fixed sample. [Final recorded calibration and limitations](../final-fixed-sample-calibration-v0.3.2/report.md) determine status without retries, label-aware logic or automatic broader generalization claims.
