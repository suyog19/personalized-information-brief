"""Task semantic view; full canonical authority stays in owner persistence."""

from pydantic import JsonValue

from pib.core.canonicalization import CanonicalIntent
from pib.core.conversation import fingerprint


def canonical_conversation_view(intent: CanonicalIntent) -> dict[str, JsonValue]:
    return {
        "version": "conversation-canonical-view-v0.1",
        "canonical_ref": intent.canonical_ref,
        "canonical_version": intent.version,
        "intent_semantics_version": intent.intent_semantics_version,
        "canonical_schema_version": intent.canonical_schema_version,
        "authority_fingerprint": fingerprint(intent.model_dump(mode="json")),
        "semantic_payload": intent.semantic_payload.model_dump(mode="json"),
        "provenance_refs": list(intent.provenance_refs),
    }
