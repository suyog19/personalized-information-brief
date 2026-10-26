"""Application World allocation context; never factual support or promotion authority."""

from typing import TYPE_CHECKING

from pydantic import JsonValue

from pib.core.world import allocated_world_refs

if TYPE_CHECKING:
    from pib.agents.research.models import ResearchInput
    from pib.persistence.research import ResearchPublication

WORLD_AUTHORITY_GUIDANCE = """
World application-authority context v0.1: new_world_identity_refs is the supplied
application allocation pool for this run. Choose only those exact IDs when establishing
new records; allocation does not establish factual support, novelty, semantic identity,
source rights or permission to commit/publish. Existing deterministic checks and
independent review remain mandatory. Do not fabricate IDs or promote every finding.
Preserve temporal precision. A date-only source does not establish a time of day or
timezone. If the existing timestamp schema needs a date anchor, explicitly qualify it
as a date-only anchor with unknown time/timezone, not a reported UTC-midnight instant.
Keep publication, observation and actual effective-event dates distinct; do not infer
one from another. Never fabricate missing precision or silently change the source date.
"""

WORLD_AUTHORITY_REVIEW_GUIDANCE = """
world_authorization is trusted application allocation context, not researcher/source
prose and not evidence. It contains the SAME new_world_identity_refs supplied to
synthesis for this run. For expected_version=0, judge allocation against that exact
list; do not reject an allocated ID merely because sources do not allocate identities.
An allocated ID still grants no semantic promotion, evidence, continuity, merge or
publication authority. Independently reject unsupported or duplicate World proposals,
unauthorized IDs and missing conditions. Existing revisions must retain their exact
reviewed identities/versions. Do not require a Signal or World update without support.
Date-only timestamps may be representational anchors ONLY with an explicit unknown
time/timezone qualification. Assess source precision and distinguish publication,
observation and effectiveness. An anchor is not evidence of the actual event instant.
"""


def world_authority_context(
    input: "ResearchInput", proposal: "ResearchPublication | None" = None
) -> dict[str, JsonValue] | None:
    if input.world_authority_version is None:
        return None
    refs = input.new_world_identity_refs
    if len(set(refs)) != len(refs) or not set(refs).issubset(allocated_world_refs(input.run_ref)):
        raise ValueError("World allocation context contains non-application identities")
    if not input.world_knowledge_available and refs:
        raise ValueError("World allocation supplied while capability unavailable")
    if proposal is not None:
        if proposal.outcome.run_ref != input.run_ref:
            raise ValueError("World authority run differs from reviewed proposal")
        if proposal.world_knowledge is None and input.world_context:
            raise ValueError("World review omitted consumed context")
        if proposal.world_knowledge is not None:
            if proposal.world_knowledge.context != input.world_context:
                raise ValueError("World review context differs from consumed context")
            if not input.world_knowledge_available:
                raise ValueError("World proposal capability is unavailable")
            if any(
                u.expected_version == 0 and u.identity_ref not in refs
                for u in proposal.world_knowledge.updates
            ):
                raise ValueError("new world identity was not allocated by the application")
    return {
        "version": "world-review-authority-v0.1",
        "run_ref": input.run_ref,
        "world_knowledge_available": input.world_knowledge_available,
        "new_world_identity_refs": list(refs),
    }
