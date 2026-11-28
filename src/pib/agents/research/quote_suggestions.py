"""Bounded source-derived suggestions; never an authorization or quote rewrite."""

import re

# Only paragraph separators with ASCII spaces and LF. A single trailing space
# may be accidental; two or more can encode Markdown hard breaks and stay exact.
_BLANK_LINES = re.compile(r"(?<![ \t]) ?\n(?: *\n)+")


def _comparison_with_positions(value: str) -> tuple[str, list[tuple[int, int]]]:
    """Map comparison characters back to original spans without altering evidence."""
    result: list[str] = []
    positions: list[tuple[int, int]] = []
    previous = 0
    for match in _BLANK_LINES.finditer(value):
        for index in range(previous, match.start()):
            result.append(value[index])
            positions.append((index, index + 1))
        # Preserve paragraph versus single-line distinction; do not normalize
        # indentation, tabs, Unicode whitespace, words, or punctuation.
        result.extend(("\n", "\n"))
        positions.extend(((match.start(), match.end()), (match.start(), match.end())))
        previous = match.end()
    for index in range(previous, len(value)):
        result.append(value[index])
        positions.append((index, index + 1))
    return "".join(result), positions


def exact_source_suggestion(source: str | None, quote: str | None) -> str | None:
    """Offer one exact source span for a unique blank-line-only alignment.

    This value is untrusted producer context, not proof of support. The caller
    must keep the complete original proposal and all final validation gates.
    """
    if not source or not quote or len(quote.encode("utf-8")) > 1024 or not quote.strip():
        return None
    haystack, positions = _comparison_with_positions(source)
    needle, _ = _comparison_with_positions(quote)
    if "\n\n" not in needle:
        return None
    start = haystack.find(needle)
    if start < 0 or haystack.find(needle, start + 1) >= 0:
        return None
    span = source[positions[start][0] : positions[start + len(needle) - 1][1]]
    if len(span.encode("utf-8")) > 1024 or span == quote:
        return None
    return span


# Typographic variants a model commonly retypes when copying a quote. Each maps one
# character to one character, so positions stay aligned with the original source.
_TYPOGRAPHIC = str.maketrans(
    {
        "‘": "'",
        "’": "'",
        "‚": "'",
        "‛": "'",
        "′": "'",
        "“": '"',
        "”": '"',
        "„": '"',
        "″": '"',
        "‐": "-",
        "‑": "-",
        "‒": "-",
        "–": "-",
        "—": "-",
        "−": "-",
        " ": " ",
        " ": " ",
        " ": " ",
        " ": " ",
        "…": "…",
    }
)


def _folded_with_positions(value: str) -> tuple[str, list[int]]:
    """Fold typographic variants and collapse whitespace runs, keeping original indices."""
    folded: list[str] = []
    positions: list[int] = []
    previous_space = False
    for index, char in enumerate(value.translate(_TYPOGRAPHIC)):
        if char.isspace():
            if previous_space:
                continue
            folded.append(" ")
            positions.append(index)
            previous_space = True
        else:
            folded.append(char)
            positions.append(index)
            previous_space = False
    return "".join(folded), positions


def typographic_source_span(source: str | None, quote: str | None) -> str | None:
    """Return the exact source span a quote matches up to typography and spacing.

    Differences allowed: curly versus straight quotes and apostrophes, dash variants,
    non-breaking or thin spaces, and runs of whitespace. Words, letters, digits and
    other punctuation must match exactly, and the match must be unique. The returned
    span is copied from the source, so the stored quote remains exact source text.
    """
    if not source or not quote or len(quote.encode("utf-8")) > 1024:
        return None
    needle, _ = _folded_with_positions(quote.strip())
    if len(needle) < 12:
        return None
    haystack, positions = _folded_with_positions(source)
    start = haystack.find(needle)
    if start < 0 or haystack.find(needle, start + 1) >= 0:
        return None
    span = source[positions[start] : positions[start + len(needle) - 1] + 1]
    if span == quote or len(span.encode("utf-8")) > 1024:
        return None
    return span


def source_span_for_quote(source: str | None, quote: str | None) -> str | None:
    """The exact source span used to reconcile a quote, or ``None``.

    The single rule shared by the producer (which applies the reconciliation) and the
    independent reviewer (which re-verifies it), so the two can never disagree.
    """
    return exact_source_suggestion(source, quote) or typographic_source_span(source, quote)
