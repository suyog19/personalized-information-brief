import pytest

from pib.agents.research.passages import source_passage


@pytest.mark.parametrize(
    "quote,expected",
    [
        ("Free-threading is not default.", "Free-threading\nis not\tdefault."),
        ("is not default", "is not\tdefault"),
        ("Free-threading is default.", None),
        ("Free threading is not default.", None),
        ("default. Other result.", None),
        ("", None),
    ],
)
def test_passage_retains_original_contiguous_text(quote, expected):
    source = "Prefix: Free-threading\nis not\tdefault. Unrelated sentence. Other result."
    assert source_passage(source, quote) == expected
