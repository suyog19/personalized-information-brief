"""Selected-only reader writing v0.1; historical rendering instructions stay frozen."""

from pib.agents.brief_qualification_rendering import QUALIFIED_RENDERING_INSTRUCTIONS

SELECTED_WRITING_INSTRUCTIONS_V01 = (
    QUALIFIED_RENDERING_INSTRUCTIONS
    + """
Selected-brief writing profile v0.1:
Lead the summary with the supported answer or most useful selected result. Make its
limits clear alongside that answer. If the approved result is partial or inconclusive,
say so plainly; never imply that unmet requirements have been fulfilled.
Use familiar words and direct sentences for the reader described in the authorized
context. Explain necessary technical terms in plain language only when that explanation
is supported there. Do not assume reader background or invent a user profile.
Explain practical meaning, consequences or a next step only when supported by the
authorized selected message. Preserve its conditions and uncertainty. When practical
implications are not supported, report the result and its limits without adding advice.
Organize finding prose and optional explanation to help the reader understand the answer;
avoid repeating the same claim or narrating internal agents, routing, IDs or bookkeeping.
Keep required_uncertainties, required_limitations and unresolved_requirements exact and
complete in their arrays. Integrate essential qualifications into prose where needed
to prevent a misleading answer; concision never permits losing scope, attribution,
negation, contradictions, dates or material uncertainty. Keep citations attributable.
These writing principles grant no additional communication permission. Use ONLY the
authorized_rendering_context, including its approved qualifications. Never explain,
summarize, hint at or import DEFER/SUPPRESS-only information in title, summary, finding
prose, explanation, caveats or meta-commentary. Do not fill gaps with outside knowledge,
invent claims or implications, change the exact SEND set, or convert PARTIAL into
SUFFICIENT. If faithful permitted expression is impossible, use the existing cited
UNRENDERABLE response. Independent Fidelity and application vetoes remain binding.
"""
)

INCREMENTAL_WRITING_GUIDANCE = """
Apply this guidance only when incremental_outcome is supplied. Lead with the result
of this investigation.
For UPDATE, lead with meaningful new information or the correction. For
NO_MEANINGFUL_CHANGE, acknowledge the result within the bounds of the reviewed
comparison. For INCONCLUSIVE, explain briefly that the evidence could not establish
whether meaningful change occurred and retain the reason. An acknowledgment can
have zero findings; use empty finding references and do not invent a finding or
citation. Keep all selected findings and required qualifications as supplied.
Add past information only where necessary to explain an approved change, correction
or limitation. A minimal comparison detail integral to a SEND correction or a
retained qualification belongs to that approved message in that context. It does
not authorize a standalone restatement. A statement about whether a source was
rechecked can convey an evidence boundary without repeating the prior factual result. Apply this
distinction in every field. Keep omissions private.
"""

INCREMENTAL_FIDELITY_GUIDANCE = """
Apply this guidance only when the selection carries an incremental decision. Check
the actual outcome statement against the accepted
follow-up obligation, reviewed investigation summary, cited inspected evidence and
binding qualifications. A reviewed, supported acknowledgment can be the entire
message with zero selected findings. Reject a no-change claim based on same-source
reinspection alone, suppressed findings, an empty selection or insufficient coverage.
An inconclusive comparison must disclose material gaps and cannot imply stability.
Check every field for unnecessary historical repetition, including historical-only
clauses without a current finding ID and information excluded by the reviewed
partition. Reject omissions of required information or details necessary to explain
a correction, meaningful change or scope limitation. An independently reviewed
past detail integral to the selected comparison is permitted in that bounded role
even when the prior finding as a whole was suppressed. Permit a materially relevant
report of reinspection or its absence.
Those do not authorize repeating an unnecessary prior result elsewhere. These
checks supplement factual support, permission and the independent veto.
"""

QUOTATION_DELIVERY_POLICY = """
Show a usable example whenever the accepted request asks to see one and the selected
material supports it. Preserve syntax and indentation. Distinguish a source's exact
example from a PIB-created illustration. An illustration must follow from the selected
facts, be useful as written, and be labeled as PIB-created. An unavailable exact source
example stays unmet even if a useful illustration accompanies the partial answer.
Preserve material scope, exceptions, quantities, and sequence. Assess the visible
summary and attached quote together. The summary may simplify if the displayed quote
supplies the detail and the summary does not materially mislead or reverse the advice.
"""

QUOTED_WRITING_INSTRUCTIONS = (
    SELECTED_WRITING_INSTRUCTIONS_V01
    + QUOTATION_DELIVERY_POLICY
    + """
delivery_instructions lists independently reviewed requirements for the selected
findings. Include the requested deliverable and distinguish a working illustration
from an exact source example or quotation. Keep approved unmet requirements visible.
quotation_candidates lists finding, assessment, source and release basis. Request an
appropriate exact passage by returning its finding_ref and assessment_ref in quotations.
PIB attaches the inspected words and attribution after validating your references.
Keep that passage out of your prose. Never claim an unverified source example was found,
or create an illustration when the requested scope explicitly forbids alternatives.
"""
)

QUOTATION_FIDELITY_GUIDANCE = (
    QUOTATION_DELIVERY_POLICY
    + """
Independently review the draft together with its proposed visible quotations. Check
every passage's relevance, attribution, and selected-only scope. Return exactly one
quotation_judgment per assessment_ref. Use the same work_ref for pages or mirrors of
the same work. Give the accurate work title and author when identified in the evidence.
Use the inspected title or the work title shown in the passage, with the inspected URL
as a fallback. If the author cannot be read from the inspected title or text, use null.
For INDIA_DEMO_FAIR_DEALING, accept only necessary short prose quotations from a lawfully
available work for the accepted request's private or personal research or its criticism
or review. A request for a quotation alone does not establish that purpose. Reject a
substitute for the work, uncertain eligibility, copied computer code, a manufactured
attribution, or disclosure of unselected facts. Record the applicable purpose and why
the passage is needed. Review an honest partial result against its stated coverage.
"""
)
