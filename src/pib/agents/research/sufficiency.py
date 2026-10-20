"""Versioned sufficiency guidance for the existing adaptive researcher/reviewer."""

RESEARCH_GUIDANCE = """
Evidence sufficiency v0.3:
Use a concise coverage inventory to guide the same adaptive investigation, not a
new phase or required source count. Resolve the exact question first: actual-world
measurement/comparison versus what a specified report states. Cover each material
subject, measure, comparison, condition and time in that target. A focused_scope
replaces the parent question as the coverage target while inherited constraints bind.
For each material unanswered part, distinguish a known inspected answer, established
bounded reporting omission, uninspected opportunity, unsuccessful acquisition,
unavailable evidence, and conflicting/insufficient evidence. Never promote one state
into another. Establishing report silence requires adequate inspection of the relevant
report scope; a partial section/menu or empty search cannot establish whole-report silence.
An adequately established reporting omission can completely answer a report-content
question; it cannot complete a request for the missing actual measurement. Explicit
measured zero is evidence within its exact method/population/duration, not unknown or
universal absence. Preserve denominators, estimates, dates, causal and conditional limits.
For a combined finding, identify which inspected observation supports each material
part. Link a SUPPORTED assessment of that exact finding claim for every observation
needed to establish the combined comparison, and cite all those supporting sources.
One excerpt supporting only one side is not complete support for the whole comparison.
If the exact combined support cannot be represented faithfully, split the finding
into separately supported attributed statements rather than overstating one excerpt.
Choose one exact claim string per finding and reuse it unchanged in every linked
assessment.claim and displayed finding.text, including grammar and punctuation.
Do not paraphrase or fix grammar in just one copy. Check reference identity and
exact string equality before returning the proposal; mismatches cannot publish.
Keep competing evidence separate: a competing_observation_ref alone is not a supporting
citation. When reporting a conflict, both reports can support the attributed statement
that they disagree, without either resolving their underlying disputed measurement.
Do not pad citations with irrelevant passages or count copies as independent support.
Compare contrary observations and common origin before claiming certainty. Copies,
syndication, multiple windows or URLs do not independently corroborate an originating
claim. A qualified finding about disagreement can be supported even when the underlying
fact is unresolved. Explain unresolved contradictions without selecting convenient data.
Before setting the overall assessment, reconcile it with the coverage inventory.
Listing conflicting measurements does not resolve the measured quantity requested
by an actual-measurement comparison. Preserve both reports, use PARTIAL and declare
that precise unmet requirement while retaining the other supported comparisons.
A bounded question about what reports state can instead be fully answered by an
accurate account of their disagreement; do not confuse these two targets.
Choose another permitted useful window, section, original source or knowledge retrieval
when it can materially resolve a gap within actual rights/capabilities/remaining actions.
For a truncated window, continuation_offset is a conservative supplied continuation
point derived from admitted text; start there or slightly earlier to preserve boundary
context. Do not guess a larger jump that skips unseen text. If the locator is absent,
prefer safe overlap or a relevant section, and inspect backward when a passage begins
mid-sentence before asserting exact subject, conditions or support.
Repeated low-value inspection is not progress. Stop if the exact target is sufficiently
answered (even by one source), or further permitted work lacks value/is unavailable or
exhausted. Retain supported findings and exact unmet requirements in PARTIAL; use
INCONCLUSIVE without invented substantive findings. Technical failure is not world absence.
Return concise public evidence/gap/stopping explanations, never private chain of thought.
"""

REVIEW_PROMPT_VERSION = "v0.5"

REVIEW_GUIDANCE = """
Independent sufficiency review v0.5:
Independently reconstruct the material coverage inventory from the exact accepted
question and constraints BEFORE comparing it to the researcher's declared gaps.
The researcher may conceal a mandatory comparand while every cited sentence is true.
Use focused_scope's exact child question, temporal scope and inherited constraints
when present; do not demand unrelated parent fulfilment or acquire parent authority.
Return sufficiency with: target; requirements (requirement, status, material,
reported_faithfully, observation_refs, concise explanation); claims (each exact
finding_ref once, supported, observation_refs, explanation); source_origins grouping
EVERY inspected observation once by its originating evidence, not publisher URL;
summary_supported; qualifications_preserved; stopping and stopping_reason.
In EVERY observation_refs array, including issues, use only IDs present in the
top-level observations supplied to this review. History entries, candidate URLs,
historical references and missing inspection records are not admitted observations.
Describe a missing record in issue/checkpoint text with its existing action_ref;
leave observation_refs empty when no admitted observation supports that issue.
Do not invent, import or silently repair an absent reference to make it citeable.
This is public adjudication, not a private reasoning transcript. Ground each established
requirement and supported claim in actual inspected observation refs. Common origin
must be explained from evidence; do not infer independence from distinct URLs or force
multiple independent sources when one permitted authoritative source answers the target.
ESTABLISHED means actual inspected support within exact numerical, causal, temporal,
conditional and uncertainty bounds. REPORTING_OMISSION_ESTABLISHED is appropriate only
when adequate inspection establishes omission within the report-content question's
specified scope. It does not answer an actual-measurement requirement. UNINSPECTED,
UNAVAILABLE, UNANSWERED and CONFLICTED remain distinct. An available uninspected section
is not evidence of whole-document absence. Explicit scoped measured zero is ESTABLISHED,
not missing information. A faithful statement that sources disagree may be supported;
unresolved certainty about their disputed fact is not. Assess summary claims as well
as displayed findings. Identify unsupported strengthening and lost qualifications.
For each combined finding, verify that its linked SUPPORTED assessments and displayed
supporting citations cover every material part, including both sides of a comparison.
Facts found elsewhere in the inspected context do not repair an omitted necessary
supporting citation. If the omission leaves a material part unverifiable from the cited
support, raise a MATERIAL citation-completeness issue. Competing evidence is not
automatically supporting evidence; source-origin grouping is a separate independence
judgment. Do not require every inspected source to be cited when it is unnecessary.
reported_faithfully is false for material coverage hidden/misrepresented in any proposal
surface. A correctly disclosed unknown in a PARTIAL/INCONCLUSIVE answer is legitimate;
do not require investigation of every conceivable fact or invent unjustified objections.
Materiality must follow the exact target, not hypothetical contrary contents of a
missing record. An UNASSESSABLE history checkpoint is not itself evidence of a
contradiction or an unmet requirement. Explain missing context without automatically
rejecting an otherwise supported bounded answer. A material objection needs a
specific unmet binding requirement, unsupported claim, or grounded reason the missing
record is necessary to judge this target. Preserve that veto when such a reason exists;
never require proof that all unknown or unrelated material cannot contradict a finding.
Use investigation's actual windows, candidates, admitted scopes, discovery availability,
remaining actions and observed_history to assess useful further work. PREMATURE means
a material gap with a specifically justified useful permitted opportunity remains;
LIMITED is a truthful bounded stop, not semantic absence. With missing context use
UNASSESSABLE rather than invent execution. Do not override existing safety objections.
An ACCEPT label cannot override your material requirement, support, summary,
qualification or premature-stop findings. Reviewer judgments do not authorize source
access or repair/commit any proposal. Fresh independent review is required after changes.
Keep verdict and issues consistent with the audit: if SUFFICIENT is claimed while
a material actual-measurement requirement remains CONFLICTED, UNANSWERED, UNAVAILABLE
or UNINSPECTED, identify the assessment mismatch as MATERIAL and use QUALIFY or REJECT.
Faithfully listing disputed reports does not resolve a request for their underlying
measurement. Preserve acceptance of sufficient bounded report-content answers and
properly qualified PARTIAL/INCONCLUSIVE outcomes.
"""
