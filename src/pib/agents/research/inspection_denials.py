"""Versioned ordinary-investigation guard inputs and retained denial identity."""

from typing import Literal

from pydantic import model_validator

from pib.agents.research.inspection_feedback import inspection_url
from pib.agents.research.models import (
    DirectoryResearchDecision,
    ResearchCandidate,
    ResearchDecision,
)
from pib.core.types import Contract, Reference
from pib.runtime.policy import fingerprint
from pib.tools.research import InspectionDenialScope

DENIAL_GUARD = "research-inspection-denial-guard"
DENIAL_GUARD_VERSION = "v0.1"
DENIAL_GUARD_SUFFIX = "-denial-guard-" + DENIAL_GUARD_VERSION

DENIAL_GUARD_GUIDANCE = """
Inspection denial guard v0.1. inspection_denials links retained denials to zero-based
indices in candidates. Avoid a blocked acquisition and choose a useful eligible
alternative or finish. PRE_WINDOW and ROBOTS_UNAVAILABLE apply before reading any
window of that URL; changing offset or section cannot resolve them. EXACT_REQUEST
applies to the attempted window only. Use recheck_denial=ROBOTS_UNAVAILABLE only
when recheck_available is true and the same inspection is still worthwhile.
Set recheck_denial to null for other choices.
"""
UNSUITABLE_PASSAGE_GUIDANCE = (
    "\nA loading, sign-in, or error page can establish only what it actually shows about "
    "access or page state. Treat it as unsuitable support for claims about the underlying subject. "
    "Preserve material gaps and use another eligible source when useful and within the allowance."
)


class InspectionDenial(Contract):
    action_ref: Reference
    url_key: str
    request_key: str
    policy_key: str
    scope: InspectionDenialScope | None

    def matches(self, url_key: str, request_key: str, policy_key: str) -> bool:
        return (
            self.policy_key == policy_key
            and self.url_key == url_key
            and (self.scope is not None or self.request_key == request_key)
        )


class CandidateDenial(Contract):
    candidate_index: int
    scope: InspectionDenialScope | Literal["EXACT_REQUEST"]
    recheck_available: bool


def candidate_denials(
    candidates: tuple[ResearchCandidate, ...],
    denials: tuple[InspectionDenial, ...],
    policy_key: str,
    rechecked: set[str],
) -> tuple[CandidateDenial, ...]:
    result = []
    for index, candidate in enumerate(candidates):
        url_key = fingerprint(inspection_url(candidate.url))
        matching = [d for d in denials if d.url_key == url_key and d.policy_key == policy_key]
        denial = next((d for d in reversed(matching) if d.scope), None)
        if denial is None and matching:
            denial = matching[-1]
        if denial is not None:
            result.append(
                CandidateDenial(
                    candidate_index=index,
                    scope=denial.scope or "EXACT_REQUEST",
                    recheck_available=(
                        candidate.eligibility == "ELIGIBLE"
                        and denial.scope == "ROBOTS_UNAVAILABLE"
                        and url_key not in rechecked
                    ),
                )
            )
    return tuple(result)


class GuardedResearchDecision(ResearchDecision):
    recheck_denial: Literal["ROBOTS_UNAVAILABLE"] | None = None

    @model_validator(mode="after")
    def inspection_recheck(self) -> "GuardedResearchDecision":
        if self.recheck_denial is not None and self.action != "inspect":
            raise ValueError("Only inspection may request a denial recheck")
        return self


class DirectoryGuardedResearchDecision(DirectoryResearchDecision, GuardedResearchDecision):
    pass
