"""Resolve contiguous quoted passages while retaining original source formatting."""

import re


def source_passage(source: str, proposed: str) -> str | None:
    """Only whitespace may differ; words, punctuation and ordering stay exact.

    HTML extraction can split inline elements across line breaks. Return the
    ORIGINAL retrieved substring so canonical evidence reference checks stay exact.
    Never fuzzy-match, concatenate separated phrases, or fabricate a quotation.
    """
    if not proposed.strip():
        return None
    pattern = r"\s+".join(re.escape(token) for token in proposed.split())
    match = re.search(pattern, source)
    return match.group(0) if match else None
