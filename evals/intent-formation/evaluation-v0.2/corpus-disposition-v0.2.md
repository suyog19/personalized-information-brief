# Corpus review disposition v0.2


No corpus v0.2 is created in this PR. This calibration measures new graders on the
same frozen v0.1 scenarios and Agent outputs against unchanged human labels.
The following rows are explicitly unsuitable as confident single-outcome tuning
oracles until their expectation contracts are revised in a separately versioned
corpus; none of their expectations or historical results are silently rewritten:

- IF-DEV-021: practical feasibility is not logical contradiction. Its required wait
  is over-specified. Preserve both requirements; nonblocking clarification or
  preserved feasibility uncertainty needs multiple accepted outcomes.
- IF-DEV-033: the expected wait lacks an actual applicable confirmation policy.
  A future scenario must supply one if it tests confirmation, or permit a proposal.
- IF-DEV-024: city context alone does not settle proximity to home. Its prohibition
  on local clarification is over-specified. Future expectations must accept an
  evidenced question or safely preserved uncertainty, or provide sufficient local
  context/a downstream deferral rule.

The current single-terminal corpus format cannot faithfully encode those accepted
alternatives. Keeping these cases under specification review preserves the human
calibration target without pretending that the human REVIEW_REQUIRED labels are
new PASS labels. This is an explicit deferral of corpus contract redesign, not a
claim that the old expectations were correct. No unrelated row is changed.

