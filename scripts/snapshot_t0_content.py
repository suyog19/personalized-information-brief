"""Offline, versioned T0 extraction helpers; no acquisition, rights or activation authority."""

import json
import re
from html.parser import HTMLParser

TRANSFORM_VERSION = "t0-text-v1"
CRICKET_VERSION = "cricsheet-scorecard-v1"


def rst_sections(text: str, ranges: tuple[tuple[str, str], ...]) -> str:
    """Exact contiguous RST ranges, selected with unique boundary strings."""
    result = []
    for start, end in ranges:
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError("Ambiguous extraction boundary")
        first, last = text.index(start), text.index(end)
        if first >= last:
            raise ValueError("Reversed extraction boundary")
        result.append(text[first:last].strip())
    return "\n\n[Other sections omitted]\n\n".join(result) + "\n"


class ArticleText(HTMLParser):
    """arXiv article prose, with block boundaries and no script/style/math alternatives.

    Formulae use the MathML visible text once; annotations, images and SVG are omitted.
    This is an attributed text extraction, never a claim of PDF/figure fidelity.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "annotation", "svg"}:
            self.skip.append(tag)
        if not self.skip and tag in {
            "p",
            "div",
            "section",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "li",
            "tr",
            "br",
        }:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
        elif tag in {"p", "div", "section", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr"}:
            self.parts.append("\n")
        elif tag in {"td", "th"}:
            self.parts.append(" | ")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def article_text(html: str, start: str, end: str) -> str:
    selected = rst_sections(html, ((start, end),))
    parser = ArticleText()
    parser.feed(selected)
    lines = [re.sub(r"\s+", " ", line).strip() for line in "".join(parser.parts).splitlines()]
    return "\n".join(line for line in lines if line) + "\n"


def extract(
    text: str,
    method: str,
    ranges: tuple[tuple[str, str], ...] = (),
    match_id: str | None = None,
) -> str:
    if method == "verbatim-utf8":
        return text.rstrip() + "\n"
    if method == "rst-ranges":
        return rst_sections(text, ranges)
    if method == "arxiv-html-ranges":
        return "\n[Other sections omitted]\n\n".join(article_text(text, a, b) for a, b in ranges)
    if method == CRICKET_VERSION and match_id:
        return cricket_text(text.encode("utf-8"), match_id)
    raise ValueError("Unsupported extraction method")


def cricket_text(body: bytes, match_id: str) -> str:
    """Project only recorded metadata and computed innings totals, never tactics.

    Historical eligibility is a separate admission decision. Calling this on current
    data cannot establish that the bytes existed before T0.
    """
    match = json.loads(body)
    info = match["info"]
    if info["team_type"] != "international" or info["match_type"] not in {"ODI", "T20"}:
        raise ValueError("Unsupported scorecard scope")
    balls_per_over = info["balls_per_over"]
    if balls_per_over != 6 or len(info["teams"]) != 2 or not match["innings"]:
        raise ValueError("Unsupported or incomplete innings")
    lines = [
        f"Cricsheet match {match_id}: {' vs '.join(info['teams'])}",
        f"Dates: {', '.join(info['dates'])}. Gender: {info['gender']}. "
        f"Format: {info['match_type']}.",
        f"Competition: {info['event']['name']}. "
        f"Stage: {info['event'].get('stage', 'not recorded')}.",
        f"Venue: {info['venue']}.",
        f"Outcome (recorded): {json.dumps(info['outcome'], sort_keys=True)}",
    ]
    for index, innings in enumerate(match["innings"], 1):
        if (
            innings.get("super_over")
            or innings.get("miscounted_overs")
            or innings.get("absent_hurt")
        ):
            raise ValueError("Special innings requires separately reviewed projection")
        deliveries = [d for over in innings["overs"] for d in over["deliveries"]]
        if not deliveries or innings["team"] not in info["teams"]:
            raise ValueError("Missing or mismatched deliveries")
        runs = sum(d["runs"]["total"] for d in deliveries)
        runs += sum(innings.get("penalty_runs", {}).values())
        legal = sum(
            not (d.get("extras", {}).get("wides") or d.get("extras", {}).get("noballs"))
            for d in deliveries
        )
        wickets = sum(w["kind"] != "retired hurt" for d in deliveries for w in d.get("wickets", []))
        if wickets > 10 or legal > info["overs"] * balls_per_over:
            raise ValueError("Inconsistent innings bounds")
        overs, balls = divmod(legal, balls_per_over)
        lines.append(
            f"Innings {index}: {innings['team']} {runs}/{wickets}, "
            f"{overs}.{balls} overs ({legal} legal balls)."
        )
    lines += [
        "Player of match (recorded): "
        f"{', '.join(info.get('player_of_match', [])) or 'not recorded'}.",
        f"Transform: {CRICKET_VERSION}. No selected player statistics, tactical commentary "
        "or full-scorecard completeness claim.",
        "Coverage: only supplied deliveries; wides/no-balls excluded from legal-ball count; "
        "retired hurt excluded from wickets; innings penalty runs included. "
        "Missing/special innings fail closed.",
        "Data: Cricsheet (Stephen Rushe), https://cricsheet.org/; "
        "Open Data Commons Attribution License 1.0, "
        "https://opendatacommons.org/licenses/by/1-0/ . Derived scorecard text; no endorsement.",
    ]
    return "\n".join(lines) + "\n"
