"""Generate a synthetic digest collision without hardcoding an identity or hash."""

from pib.core.communication_meaning import CommunicationMeaning
from pib.core.final_brief import fingerprint
from pib.memory.research_privacy import contains_research_secret_or_payment_data


def cardlike_meaning_digest(meaning: CommunicationMeaning) -> CommunicationMeaning:
    statement = meaning.statements[0]
    for width in range(1, 4096):
        candidate = meaning.model_copy(
            update={
                "statements": (
                    statement.model_copy(update={"meaning": statement.meaning + " " * width}),
                    *meaning.statements[1:],
                )
            }
        )
        candidate = CommunicationMeaning.model_validate_json(candidate.model_dump_json())
        if contains_research_secret_or_payment_data(
            {"meaning_fingerprint": fingerprint(candidate.model_dump(mode="json"))}
        ):
            assert not contains_research_secret_or_payment_data(candidate.model_dump(mode="json"))
            return candidate
    raise AssertionError("No synthetic digest collision within the bounded search")
