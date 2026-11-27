"""Versioned deterministic text coordinates, not raw HTML byte offsets.

Keep all visible text. Only link-dominated, unprotected structural chrome moves
after substantive content. No topic, URL or semantic relevance classification.
"""

import re
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from itertools import chain

VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}
BLOCK = {
    "p",
    "div",
    "section",
    "main",
    "article",
    "nav",
    "header",
    "footer",
    "aside",
    "ul",
    "ol",
    "li",
    "table",
    "tr",
    "pre",
    "blockquote",
    "figure",
    "figcaption",
    "dl",
    "dt",
    "dd",
    "br",
    "hr",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
INVISIBLE = {"script", "style", "noscript", "template"}
INLINE_CALENDAR_FIELDS = {"span", "time"}


def _is_calendar_field(text: str) -> bool:
    value = text.strip()
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}(?:-[0-9]{2})?", value):
        return False
    try:
        date.fromisoformat(value if len(value) == 10 else value + "-01")
    except ValueError:
        return False
    return True


@dataclass(slots=True)
class _Region:
    parent: int
    kind: str
    start: tuple[int, int, int]
    counts: tuple[int, int, int] = (0, 0, 0)


@dataclass(slots=True)
class _Locator:
    region: int
    token: int = 0
    href: str = ""
    parts: list[str] = field(default_factory=list)


@dataclass(slots=True)
class _Frame:
    tag: str = ""
    region: int = 0
    protected: bool = False
    ignored: bool = False
    verbatim: bool = False
    title: bool = False
    heading: int | None = None
    anchor: int | None = None
    own_region: int | None = None
    start_token: int = 0


class ContentText(HTMLParser):
    """Linear stack/event extraction bounded by the inspector's one-MB input cap."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack = [_Frame()]
        self.open_tags: dict[str, list[int]] = {}
        self.regions = [_Region(0, "content", (0, 0, 0))]
        self.tokens: list[tuple[str, int]] = []
        self.headings: list[_Locator] = []
        self.anchors: list[_Locator] = []
        self.title: list[str] = []
        self.characters = self.link_characters = self.link_count = 0
        self.previous_calendar_field: tuple[_Frame, int] | None = None

    def _counts(self) -> tuple[int, int, int]:
        return self.characters, self.link_characters, self.link_count

    def _emit(self, text: str, region: int) -> None:
        if text:
            self.tokens.append((text, region))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        parent = self.stack[-1]
        attributes = dict(attrs)
        role = (attributes.get("role") or "").lower()
        content = tag in {"main", "article"} or role in {"main", "article"}
        current = _Frame(
            tag,
            parent.region,
            parent.protected or content,
            parent.ignored or tag in INVISIBLE,
            parent.verbatim or tag in {"pre", "code"},
            parent.title or tag == "title",
            parent.heading,
            parent.anchor,
            start_token=len(self.tokens),
        )
        kind = (
            "nav"
            if role == "navigation"
            else "header"
            if role == "banner"
            else "footer"
            if role == "contentinfo"
            else tag
        )
        if not current.ignored and (
            content or (not current.protected and kind in {"nav", "header", "footer", "aside"})
        ):
            current.region = len(self.regions)
            current.own_region = current.region
            self.regions.append(
                _Region(parent.region, "content" if content else kind, self._counts())
            )
        if not current.ignored:
            if tag in BLOCK:
                self._emit("\n", current.region)
            elif tag in {"td", "th"}:
                self._emit("\t", current.region)
            if tag in HEADINGS:
                current.heading = len(self.headings)
                self.headings.append(_Locator(current.region, len(self.tokens)))
            if tag == "a" and attributes.get("href"):
                current.anchor = len(self.anchors)
                self.anchors.append(_Locator(current.region, href=attributes["href"] or ""))
                self.link_count += 1
        if tag not in VOID:
            self.open_tags.setdefault(tag, []).append(len(self.stack))
            self.stack.append(current)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def _pop(self) -> None:
        frame = self.stack.pop()
        self.open_tags[frame.tag].pop()
        if not frame.ignored and frame.tag in BLOCK:
            self._emit("\n", frame.region)
        if frame.tag in INLINE_CALENDAR_FIELDS and not frame.verbatim and not frame.title:
            self._preserve_calendar_field_boundary(frame.start_token)
        if frame.own_region is not None:
            region = self.regions[frame.own_region]
            region.counts = (
                self.characters - region.start[0],
                self.link_characters - region.start[1],
                self.link_count - region.start[2],
            )

    def _preserve_calendar_field_boundary(self, start: int) -> None:
        # A complete calendar value in a standalone inline element is a field.
        # Keep the separator between sibling fields, as for table cells, without
        # separating digit groups within a value or moving extracted coordinates.
        if len(self.tokens) != start + 1 or not _is_calendar_field(self.tokens[start][0]):
            return
        parent = self.stack[-1]
        previous = self.previous_calendar_field
        if previous is not None and previous[0] is parent and previous[1] + 2 == start:
            separator, region = self.tokens[start - 1]
            if separator == " ":
                self.tokens[start - 1] = ("\t", region)
        self.previous_calendar_field = (parent, start)

    def handle_endtag(self, tag: str) -> None:
        positions = self.open_tags.get(tag)
        if not positions:
            return
        position = positions[-1]
        if self.stack[-1].ignored:
            hidden_boundary = max(
                (indexes[-1] for name in INVISIBLE if (indexes := self.open_tags.get(name))),
                default=0,
            )
            if position < hidden_boundary:
                return  # An outer closing tag cannot expose an unclosed hidden region.
        while len(self.stack) > position:
            self._pop()

    def handle_data(self, data: str) -> None:
        frame = self.stack[-1]
        if frame.ignored:
            return
        if frame.title:
            self.title.append(" ".join(data.split()))
            return
        normalized = re.sub(r"\s+", " ", data)
        visible = len(normalized.strip())
        self.characters += visible
        if frame.anchor is not None:
            self.link_characters += visible
            self.anchors[frame.anchor].parts.append(data)
        if frame.heading is not None:
            self.headings[frame.heading].parts.append(data)
        self._emit(data if frame.verbatim else normalized, frame.region)

    def extract(self) -> tuple[str, list[tuple[str, int]], list[tuple[str, str | None]]]:
        self.close()
        while len(self.stack) > 1:
            self._pop()
        deferred = [False]
        for region in self.regions[1:]:
            chars, linked, link_count = region.counts
            threshold = 0.5 if region.kind == "nav" else 0.7
            deferred.append(
                False
                if region.kind == "content"
                else (
                    deferred[region.parent]
                    or (link_count >= 3 and linked >= threshold * max(chars, 1))
                )
            )
        primary: list[int] = []
        secondary: list[int] = []
        for index, (_, region_index) in enumerate(self.tokens):
            (secondary if deferred[region_index] else primary).append(index)
        parts: list[str] = []
        offsets = [0] * len(self.tokens)
        length, previous = 0, -1
        for index in chain(primary, secondary):
            if parts and index != previous + 1:
                parts.append("\n\n")  # Never splice claims across a moved region.
                length += 2
            offsets[index] = length
            text = self.tokens[index][0]
            parts.append(text)
            length += len(text)
            previous = index
        headings = []
        for item in sorted(self.headings, key=lambda item: deferred[item.region]):
            name = " ".join("".join(item.parts).split())[:200]
            if name and item.token < len(offsets):
                headings.append((name, offsets[item.token]))
        links = [
            (item.href, " ".join("".join(item.parts).split())[:500] or None)
            for item in sorted(self.anchors, key=lambda item: deferred[item.region])[:300]
        ]
        return "".join(parts), headings, links
