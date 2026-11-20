"""Small local content-addressed library. No network, authority store or model calls."""

import hashlib
import json
import math
import os
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.snapshots import Digest, SnapshotId, SnapshotProvenance
from pib.core.types import Contract
from pib.runtime.policy import fingerprint

MAX_ASSET_BYTES = 100_000
STOP_WORDS = frozenset(
    "a an and are as at be by for from how in is it of on or the to what with".split()
)


class SnapshotDocument(Contract):
    document_id: SnapshotId
    version_id: SnapshotId
    title: str = Field(min_length=1, max_length=1000)
    publisher: str = Field(min_length=1, max_length=500)
    kind: Literal["captured_original", "authorized_excerpt", "synthetic_fixture"]
    original_url: HttpUrl | None = None
    captured_at: AwareDatetime | None = None
    published_at: AwareDatetime | None = None
    effective_at: AwareDatetime | None = None
    date_note: str = Field(min_length=1, max_length=1000)
    asset_sha256: Digest
    size_bytes: int = Field(gt=0, le=MAX_ASSET_BYTES, strict=True)
    content_type: Literal["text/plain"] = "text/plain"
    attribution: str = Field(min_length=1, max_length=2000)
    rights_basis: str = Field(min_length=1, max_length=2000)
    allow_model_processing: Literal[True]
    allow_display: bool
    expires_at: AwareDatetime
    supersedes: SnapshotId | None = None
    tags: tuple[str, ...] = Field(default=(), max_length=10)
    status: Literal["eligible", "retired"] = "eligible"

    @model_validator(mode="after")
    def attributable(self) -> "SnapshotDocument":
        if self.kind != "synthetic_fixture" and (
            self.original_url is None or self.captured_at is None
        ):
            raise ValueError(
                "Captured/excerpt material needs actual original and capture provenance"
            )
        if self.original_url and self.original_url.scheme != "https":
            raise ValueError("Original attribution requires HTTPS")
        return self

    def provenance(self, release: str) -> SnapshotProvenance:
        return SnapshotProvenance(
            release_sha256=release,
            document_id=self.document_id,
            version_id=self.version_id,
            asset_sha256=self.asset_sha256,
            kind=self.kind,
            original_url=self.original_url,
            captured_at=self.captured_at,
            published_at=self.published_at,
        )


class SnapshotRelease(Contract):
    version: Literal["snapshot-library-v0.1"] = "snapshot-library-v0.1"
    retrieval_version: Literal["snapshot-lexical-v0.1"] = "snapshot-lexical-v0.1"
    documents: tuple[SnapshotDocument, ...] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def membership(self) -> "SnapshotRelease":
        for values in (
            [d.version_id for d in self.documents],
            [d.document_id for d in self.documents],
            [str(d.original_url) for d in self.documents if d.original_url],
        ):
            if len(set(values)) != len(values):
                raise ValueError("Duplicate/ambiguous release membership")
        if tuple(sorted(self.documents, key=lambda d: d.version_id)) != self.documents:
            raise ValueError("Release membership must use stable version ordering")
        if any(d.status != "eligible" for d in self.documents):
            raise ValueError("Retired versions cannot enter a new release")
        return self

    @property
    def digest(self) -> str:
        return fingerprint(self.model_dump(mode="json"))


def safe_file(root: Path, relative: str, maximum: int) -> bytes:
    """Reject symlinks/junctions at every level and files escaping the approved root."""
    target = root / relative
    if not root.is_dir() or not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("Snapshot asset root/locator unavailable")
    for part in (target, *target.parents):
        if part.is_symlink() or (getattr(part.lstat(), "st_file_attributes", 0) & 0x400):
            raise ValueError("Snapshot links/reparse points are not admitted")
        if part == root:
            break
    with target.open("rb") as stream:
        body = stream.read(maximum + 1)
    if len(body) > maximum:
        raise ValueError("Snapshot exceeds its bounded size")
    return body


def activate_release(root: Path, release: str, expected: str | None) -> dict[str, str]:
    """Curator CAS, under the caller's snapshot-manager lock; grants no rights.

    An interrupted marker always vetoes, including retries of the active digest.
    Application quiescence/ownership are the installation operator's responsibility.
    """
    library = SnapshotLibrary(root, release)
    library.validate()
    pending = root / "active.pending"
    if pending.exists():
        raise ValueError("Interrupted release activation; developer inspection required")
    active = root / "active.json"
    current = SnapshotLibrary.active(root).digest if active.exists() else None
    if current == release:
        return {"release_sha256": current}
    if current != expected:
        raise ValueError("Active release changed; inspect before retrying")
    with pending.open("xb") as stream:
        stream.write((json.dumps({"release_sha256": library.digest}) + "\n").encode())
        stream.flush()
        os.fsync(stream.fileno())
    _sync_selection_directory(root)
    os.replace(pending, active)
    _sync_selection_directory(root)
    return {
        "release_sha256": library.digest,
        "notice": "Selection only; current source rights still required",
    }


def _sync_selection_directory(root: Path) -> None:
    if os.name == "posix":
        descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


class SnapshotLibrary:
    def __init__(self, root: Path, release_sha256: str) -> None:
        self.root = root
        if not re.fullmatch(r"[a-f0-9]{64}", release_sha256):
            raise ValueError("Invalid release digest")
        self.digest = release_sha256
        self.release = SnapshotRelease.model_validate_json(
            safe_file(root, f"releases/{release_sha256}.json", 131072)
        )
        if self.release.digest != release_sha256:
            raise ValueError("Immutable release content differs")

    @classmethod
    def active(cls, root: Path) -> "SnapshotLibrary":
        if (root / "active.pending").exists():
            raise ValueError("Interrupted release activation; developer inspection required")
        value = json.loads(safe_file(root, "active.json", 256))
        if set(value) != {"release_sha256"}:
            raise ValueError("Malformed active release")
        return cls(root, value["release_sha256"])

    def text(self, document: SnapshotDocument) -> str:
        body = safe_file(self.root, f"assets/{document.asset_sha256}.txt", MAX_ASSET_BYTES)
        if (
            len(body) != document.size_bytes
            or hashlib.sha256(body).hexdigest() != document.asset_sha256
        ):
            raise ValueError("Snapshot asset missing or changed")
        return body.decode("utf-8", errors="strict")

    def resolve(self, url: str) -> SnapshotDocument:
        matches = [
            d
            for d in self.release.documents
            if url == d.provenance(self.digest).locator
            or (d.original_url and url == str(d.original_url))
        ]
        if len(matches) != 1:
            raise ValueError("Locator is outside the pinned snapshot release")
        return matches[0]

    def validate(self, now: datetime | None = None) -> None:
        for document in self.release.documents:
            if document.expires_at <= (now or datetime.now(UTC)):
                raise ValueError("Snapshot retention/rights expired")
            self.text(document)

    def search(
        self, query: str, documents: tuple[SnapshotDocument, ...] | None = None
    ) -> tuple[SnapshotDocument, ...]:
        """Stable content/title relevance; no topics, user profiles or authored query rules."""

        def tokens(text: str) -> Counter[str]:
            return Counter(w for w in re.findall(r"[\w]+", text.casefold()) if w not in STOP_WORDS)

        terms = tokens(query)
        corpus = [
            (d, tokens(self.text(d)), tokens(d.title))
            for d in (self.release.documents if documents is None else documents)
        ]
        scores = []
        for document, content, title in corpus:
            score = sum(
                math.log(1 + len(corpus) / (1 + sum(t in c or t in h for _, c, h in corpus)))
                * (min(content[t], 3) + 2 * min(title[t], 2))
                for t in terms
            )
            if score > 0:
                scores.append((score, document))
        return tuple(d for _, d in sorted(scores, key=lambda x: (-x[0], x[1].version_id)))
