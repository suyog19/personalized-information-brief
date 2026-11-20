"""Deterministic optional feedback projection; durable attempts remain unchanged."""

import json
from collections.abc import Mapping
from urllib.parse import urlsplit

from pydantic import HttpUrl, JsonValue

from pib.agents.research.models import InspectionAttempt, ResearchHistoryItem
from pib.tools.research import InspectionResult, InspectRequest

# Count the actual JSON escaping used by model input, not Unicode characters.
FEEDBACK_BYTES = 12_288


def inspection_url(url: HttpUrl) -> str:
    return urlsplit(str(url))._replace(fragment="").geturl()


def inspection_parameters(request: InspectRequest) -> dict[str, JsonValue]:
    parameters = request.model_dump(
        mode="json", exclude={"feedback_version", "denial_scope_version"}
    )
    parameters["url"] = inspection_url(request.url)
    return parameters


def feedback_bytes(history: tuple[ResearchHistoryItem, ...]) -> int:
    full = [h.model_dump(mode="json") for h in history]
    base = [
        h.model_dump(mode="json", exclude={"inspection", "request_fingerprint"})
        if h.inspection is not None
        else h.model_dump(mode="json")
        for h in history
    ]
    return len(json.dumps(full).encode()) - len(json.dumps(base).encode())


def project_history(
    history: tuple[ResearchHistoryItem, ...], metadata: Mapping[str, InspectionResult]
) -> tuple[ResearchHistoryItem, ...]:
    """Keep all mandatory history, fit only optional acquisition feedback.

    Receipts have passed the caller's current owner/rights/retention fence. Legacy
    menus without an authority-bearing receipt are never promoted into this view.
    Whole exact headings are selected round-robin, newest distinct menus first.
    """
    if (
        all(
            h.inspection is None or (h.inspection.version == "v0.1" and not h.inspection.sections)
            for h in history
        )
        and feedback_bytes(history) <= FEEDBACK_BYTES
    ):
        # Keep authorized legacy request fingerprints byte-for-byte on resumption.
        return history
    projected = list(history)
    indices = [i for i, h in enumerate(history) if h.inspection is not None]
    for i in indices:
        projected[i] = history[i].model_copy(
            update={
                "inspection": InspectionAttempt(version="v0.2", feedback_note="COMPACTED"),
                "request_fingerprint": None,
            }
        )
    base_sizes = {
        i: len(
            json.dumps(
                history[i].model_dump(mode="json", exclude={"inspection", "request_fingerprint"})
            ).encode()
        )
        for i in indices
    }

    def size(i: int, item: ResearchHistoryItem) -> int:
        return len(json.dumps(item.model_dump(mode="json")).encode()) - base_sizes[i]

    costs = {i: size(i, projected[i]) for i in indices}
    total = sum(costs.values())

    def admit(i: int, item: ResearchHistoryItem, limit: int = FEEDBACK_BYTES) -> bool:
        nonlocal total
        cost = size(i, item)
        if total - costs[i] + cost > limit:
            return False
        total += cost - costs[i]
        costs[i] = cost
        projected[i] = item
        return True

    # Bounded identity/category across all attempts precedes larger optional details.
    for i in reversed(indices):
        original = history[i].inspection
        assert original is not None
        attempt = InspectionAttempt(
            version="v0.2",
            failure_category=original.failure_category,
            duplicate_ref=original.duplicate_ref,
            feedback_note="COMPACTED",
        )
        admit(
            i,
            projected[i].model_copy(
                update={
                    "inspection": attempt,
                    "request_fingerprint": history[i].request_fingerprint,
                }
            ),
            4096,
        )
    for i in reversed(indices):
        original = history[i].inspection
        current = projected[i].inspection
        assert original is not None and current is not None
        attempt = current.model_copy(update={"request": original.request})
        admit(i, projected[i].model_copy(update={"inspection": attempt}), 6144)

    menus: dict[int, tuple[str, ...]] = {}
    omitted: dict[int, int] = {}
    seen: set[tuple[str, tuple[str, ...]]] = set()
    for i in reversed(indices):
        original = history[i].inspection
        current = projected[i].inspection
        assert original is not None and current is not None
        result = metadata.get(original.tool_operation_ref or "")
        note = "SOURCE_METADATA_UNAVAILABLE"
        if result is not None and result.metadata_version == "v0.1" and result.observation is None:
            key = (str(result.final_url), result.sections)
            if key in seen:
                note = "DUPLICATE_MENU"
            else:
                seen.add(key)
                menus[i] = result.sections
                omitted[i] = result.sections_omitted
                note = "MENU_PARTIAL"
        attempt = current.model_copy(
            update={
                "feedback_note": note,
                "omitted_sections": len(result.sections) + result.sections_omitted
                if result is not None
                else 0,
            }
        )
        admit(i, projected[i].model_copy(update={"inspection": attempt}))
    for position in range(50):
        for i, menu in menus.items():
            if position >= len(menu):
                continue
            current = projected[i].inspection
            assert current is not None
            selected = (*current.sections, menu[position])
            attempt = current.model_copy(
                update={
                    "sections": selected,
                    "omitted_sections": len(menu) - len(selected) + omitted[i],
                    "feedback_note": "MENU_PARTIAL"
                    if len(selected) < len(menu) or omitted[i]
                    else None,
                }
            )
            admit(i, projected[i].model_copy(update={"inspection": attempt}))
    if feedback_bytes(tuple(projected)) > FEEDBACK_BYTES:
        raise ValueError("inspection feedback projection exceeds cumulative budget")
    return tuple(projected)
