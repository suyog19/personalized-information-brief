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
