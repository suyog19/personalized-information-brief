"""Offline-testable extension of the existing authorized inspection abstraction.

No transport or provider dispatch. Trusted acquisition/rights callbacks are supplied
by the caller; a future live recovery must separately admit its adapters and ledger.
"""
import copy
import hashlib
from datetime import datetime, timezone
from html.parser import HTMLParser
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "20261012-cp01"))
from run_cp01 import admitted_url

EXTRACTOR = "semantic-html-or-text-v1"
MAX_WIRE = 1_048_576
MAX_PASSAGE = 24_000
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized_url(url, hosts):
    p, _ = admitted_url(url, hosts)  # unchanged host/path gate, before normalization
    return urlunsplit(("https", p.hostname, p.path or "/", "", ""))


def candidate_eligibility(candidate, hosts):
    """Preliminary URL class check only, never fetch/retain authorization."""
    # Match the existing metadata-only discovery projection; never retain snippets.
    result = {key: copy.deepcopy(candidate[key]) for key in (
        "title", "url", "date", "last_updated", "position"
    ) if isinstance(candidate, dict) and key in candidate}
    try:
        url = normalized_url(candidate["url"], hosts)
        _, rights = admitted_url(url, hosts)
        if not all(rights.get(key) for key in ("license", "license_url", "author")):
            raise ValueError("rights record missing")
        eligible, reason = True, "URL_IN_ADMITTED_CLASS_FINAL_CHECKS_REQUIRED"
    except (KeyError, TypeError, ValueError, AttributeError):
        eligible, reason = False, "URL_OR_RIGHTS_CLASS_NOT_ADMITTED"
    result["inspection_eligibility"] = {
        "inspectable_under_current_admission": eligible, "reason": reason,
        "scope": "preliminary host/path/rights-class only",
        "final_fetch_and_retention_authorized": False,
    }
    return result


class Content(HTMLParser):
    """Visible text and real heading locations, excluding navigation/TOC."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.tokens, self.headings = [], [], {}
        self.serial = 0

    def handle_starttag(self, tag, attrs):
        self.serial += 1
        attrs = dict(attrs)
        node = (self.serial, tag, attrs)
        if tag not in VOID:
            self.stack.append(node)
        if re.fullmatch(r"h[1-6]", tag):
            self.headings[self.serial] = int(tag[1])
        if tag == "br":
            self.handle_data("\n")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][1] == tag:
                del self.stack[i:]
                break
        if tag in {"p", "div", "pre", "li", "section", *[f"h{i}" for i in range(1, 7)]}:
            self.handle_data("\n")

    def handle_data(self, data):
        forbidden = {"nav", "header", "footer", "aside", "head", "script", "style", "noscript"}
        if any(tag in forbidden or attrs.get("role") == "navigation" or re.search(
            r"(?:^|[\s_-])(toc|table-of-contents)(?:$|[\s_-])",
            attrs.get("class", "") + " " + attrs.get("id", ""), re.I
        ) for _, tag, attrs in self.stack):
            return
        self.tokens.append((data, tuple(self.stack)))

    def render(self):
        roots = {}
        for _, ancestors in self.tokens:
            for identifier, tag, attrs in ancestors:
                rank = (0 if tag == "article" else 1 if tag == "main" or attrs.get("role") == "main"
                        else 2 if attrs.get("id") == "content" else None)
                if rank is not None:
                    roots[identifier] = rank
        selected = min(roots, key=roots.get) if roots else None
        chunks, headings, position = [], {}, 0
        for data, ancestors in self.tokens:
            if selected is not None and not any(node[0] == selected for node in ancestors):
                continue
            for identifier, _, _ in ancestors:
                if identifier in self.headings:
                    h = headings.setdefault(identifier, {"start": position, "end": position,
                                                         "level": self.headings[identifier]})
                    h["end"] = position + len(data)
            chunks.append(data)
            position += len(data)
        text = "".join(chunks)
        intervals = [(h["start"], h["end"], h["level"]) for h in headings.values()]
        # Embedded preformatted TOC: cut its labeled region before the next
        # actual structural heading. No TOC link is treated as section content.
        match = re.search(r"(?im)^\s*Table of Contents\s*$", text)
        if match:
            next_heading = next((start for start, _, _ in intervals if start > match.end()), None)
            if next_heading is not None:
                start, end = match.start(), next_heading
                text = text[:start] + text[end:]
                intervals = [(a if a < start else a - (end - start),
                              b if b < start else b - (end - start), level)
                             for a, b, level in intervals if b <= start or a >= end]
        return text, intervals, "semantic-content-region" if selected else "visible-text-fallback"


def extract(wire, mime):
    raw = wire.decode("utf-8", errors="strict")
    if "text/html" in mime:
        parser = Content()
        parser.feed(raw)
        text, headings, mode = parser.render()
    elif "text/plain" in mime:
        text, mode = raw, "plain-text"
        # Exclude dotted-leader TOC entries from this conservative heading index.
        headings = [(m.start(), m.end(), m.group(1).rstrip(".").count(".") + 1) for m in re.finditer(
            r"(?m)^([0-9]+(?:\.[0-9]+)*\.?)\s+[^\n]{1,160}$", text
        ) if not re.search(r"\.{3,}", m.group())]
        toc = re.search(r"(?im)^\s*Table of Contents\s*$", text)
        if toc and headings and toc.end() < headings[0][0]:
            start, end = toc.start(), headings[0][0]
            text = text[:start] + text[end:]
            headings = [(a - (end - start), b - (end - start), level) for a, b, level in headings]
    else:
        raise ValueError("unsupported MIME; no inferred extraction")
    sections = []
    for i, (start, end, level) in enumerate(headings):
        boundary = next((a for a, _, l in headings[i + 1:] if l <= level), len(text))
        body = text[end:boundary]
        for a, b, _ in reversed(headings[i + 1:]):
            if end <= a < boundary:
                body = body[:a - end] + body[b - end:]
        sections.append({"section_ref": f"section-{i + 1}", "title": text[start:end].strip(),
                         "heading_start": start,
                         "level": level, "body_start": end, "body_end": boundary,
                         "has_body": bool(body.strip())})
    return text, sections, mode


class Inspector:
    """Per-run authorized snapshot cache with bounded section/window selection."""
    def __init__(self, hosts, authorize, acquire, content_rights, max_documents=8, clock=None):
        if type(max_documents) is not int or not 1 <= max_documents <= 8:
            raise ValueError("document ceiling must remain within existing eight-document maximum")
        self.hosts = copy.deepcopy(hosts)
        self.authorize, self.acquire, self.content_rights = authorize, acquire, content_rights
        self.documents, self.observations, self.delivered = {}, {}, {}
        self.max_documents = max_documents
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())

    def inspect(self, url, *, section=None, start=0, limit=4000, index_only=False):
        try:
            if type(start) is not int or start < 0 or type(limit) is not int or not 1 <= limit <= MAX_PASSAGE:
                raise ValueError("invalid bounded window")
            eligibility = candidate_eligibility({"url": url}, self.hosts)["inspection_eligibility"]
            if not eligibility["inspectable_under_current_admission"]:
                return {"error": "URL_OR_RIGHTS_CLASS_NOT_ADMITTED", "new_evidence_characters": 0}
            normalized = normalized_url(url, self.hosts)
            cached = self.documents.get(normalized)
            # Recheck authorization for reuse as well as initial acquisition.
            purpose = "reuse" if cached else "fetch"
            metadata = {k: cached[k] for k in ("url", "observed_at", "artifact_sha256", "rights")} if cached else None
            if self.authorize(normalized, purpose, copy.deepcopy(metadata)) is not True:
                return {"error": "FINAL_AUTHORIZATION_DENIED", "new_evidence_characters": 0}
            if cached is None:
                if len(self.documents) >= self.max_documents:
                    return {"error": "DOCUMENT_CEILING", "new_evidence_characters": 0}
                captured = self.acquire(normalized)
                wire = captured["wire"]
                if not isinstance(wire, bytes) or len(wire) > MAX_WIRE or captured.get("http_status") != 200:
                    raise ValueError("HTTP/size failure")
                if captured.get("url") != normalized:
                    raise ValueError("redirect/source identity mismatch")
                # Rights check before caching/returning ANY source content.
                rights = self.content_rights(normalized, wire, captured["mime"])
                if not isinstance(rights, dict) or rights.get("retain") is not True:
                    return {"error": "CONTENT_RETENTION_DENIED", "new_evidence_characters": 0}
                if not isinstance(captured.get("observed_at"), str) or not captured["observed_at"]:
                    raise ValueError("missing acquisition time")
                text, sections, mode = extract(wire, captured["mime"])
                rights = {**copy.deepcopy(self.hosts[urlsplit(normalized).hostname]), **rights}
                cached = {"url": normalized, "wire": wire, "artifact_sha256": digest(wire),
                          "observed_at": captured["observed_at"], "rights": copy.deepcopy(rights),
                          "mime": captured["mime"],
                          "text": text, "rendered_text_sha256": digest(text.encode()),
                          "sections": sections, "extraction_mode": mode}
                self.documents[normalized] = cached
            elif self.content_rights(normalized, cached["wire"], cached["mime"]).get("retain") is not True:
                return {"error": "CONTENT_RETENTION_DENIED", "new_evidence_characters": 0}
            view = {"url": normalized, "artifact_sha256": cached["artifact_sha256"],
                    "observed_at": cached["observed_at"], "extractor": EXTRACTOR,
                    "inspected_at": self.clock(),
                    "rendered_text_sha256": cached["rendered_text_sha256"],
                    "cache_reused": purpose == "reuse", "snapshot_freshness": "captured snapshot, not current-world revalidation"}
            if index_only:
                return {**view, "sections": copy.deepcopy(cached["sections"][start:start + 200]),
                        "index_start": start, "index_has_more": start + 200 < len(cached["sections"]),
                        "index_is_evidence": False, "new_evidence_characters": 0}
            begin, end = 0, len(cached["text"])
            if section is not None:
                selected = next((s for s in cached["sections"] if s["section_ref"] == section), None)
                if selected is None:
                    raise ValueError("unknown section")
                begin, end = selected["body_start"], selected["body_end"]
            if begin + start >= end:
                raise ValueError("window outside section/document body")
            begin += start
            stop = min(end, begin + limit)
            passage = cached["text"][begin:stop]
            headings = {i for s in cached["sections"] for i in range(s["heading_start"], s["body_start"])}
            positions = set(range(begin, stop))
            body_positions = positions - headings
            if not any(not cached["text"][i].isspace() for i in body_positions):
                raise ValueError("no section body; title alone is not evidence")
            key = (cached["artifact_sha256"], cached["rendered_text_sha256"])
            seen = self.delivered.setdefault(key, set())
            novel = sum(not cached["text"][i].isspace() for i in body_positions - seen)
            seen.update(positions)
            receipt = {**view, "text": passage, "section_ref": section,
                       "rendered_start": begin, "rendered_end": stop,
                       "passage_sha256": digest(passage.encode()),
                       "truncated": begin > 0 or stop < len(cached["text"]),
                       "selection_has_more": stop < end, "extraction_mode": cached["extraction_mode"],
                       "rights": copy.deepcopy(cached["rights"])}
            receipt["id"] = "passage-" + digest((normalized + repr(key) + f":{begin}:{stop}").encode())[:20]
            already_returned = receipt["id"] in self.observations
            existing = self.observations.setdefault(receipt["id"], copy.deepcopy(receipt))
            return {**receipt, "new_evidence_characters": novel, "observation_reused": already_returned,
                    "original_observation_ref": existing["id"]}
        except (KeyError, TypeError, ValueError, AttributeError, UnicodeError, OSError, RuntimeError):
            return {"error": "INSPECTION_INVALID_OR_UNAVAILABLE", "new_evidence_characters": 0}
