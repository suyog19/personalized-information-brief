"""Synthetic examples only; suggestions never change a provenance decision."""

import pytest

from pib.agents.research.quote_suggestions import exact_source_suggestion
from pib.core.research import supporting_excerpt_present


@pytest.mark.parametrize(
    "source,quote",
    [
        ("Alpha\n \nBeta", "Alpha \n \nBeta"),
        ("Alpha\n \n \n \nBeta", "Alpha\n \n \nBeta"),
    ],
)
def test_unique_blank_line_alignment_returns_original_span(source, quote):
    assert not supporting_excerpt_present(source, quote)
    suggestion = exact_source_suggestion(source, quote)
    assert suggestion == source
    assert supporting_excerpt_present(source, suggestion)


@pytest.mark.parametrize(
    "source,quote",
    [
        ("Alpha\n \nBeta", "Alpha\n \nGamma"),
        ("Dose 10\n \nper day", "Dose 100 \n \nper day"),
        ("Do not mix\n \nwith water", "Do mix \n \nwith water"),
        ("Alpha\n \nBeta", "Alpha\n \nBeta!"),
        ("Alpha\n \nBeta", "Alpha\nBeta"),
        ("Alpha  \n \nBeta", "Alpha \n \nBeta"),
        ("Alpha\n\t\nBeta", "Alpha\n \nBeta"),
        ("Alpha\n\u00a0\nBeta", "Alpha\n \nBeta"),
        ("Alpha  Beta\n \nGamma", "Alpha Beta\n \nGamma"),
        ("Alpha\n \nBeta / Alpha\n \nBeta", "Alpha \n \nBeta"),
        ("Alpha\n \nBeta", "Alpha\n \nBeta"),
    ],
)
def test_no_suggestion_for_substantive_structural_or_ambiguous_mismatch(source, quote):
    assert exact_source_suggestion(source, quote) is None


def test_suggestion_is_bounded_and_rejects_missing_sources():
    assert exact_source_suggestion(None, "Alpha \n \nBeta") is None
    assert exact_source_suggestion("A" * 1100 + "\n \nB", "A" * 1100 + " \n \nB") is None


@pytest.mark.parametrize(
    "first,second",
    [
        ("Rainfall was 42 mm.", "The station remained operational."),
        ("表は公開済みです。", "別の観測が必要です。"),
        ("| year | count |", "| 2026 | 7 |"),
        ("if ready:", "    publish()"),
    ],
)
def test_source_independent_suggestion_preserves_exact_text(first, second):
    source = first + "\n \n" + second
    quote = first + " \n \n" + second
    assert exact_source_suggestion(source, quote) == source
