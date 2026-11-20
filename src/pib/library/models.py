"""Library value types shared by the application service and its adapters."""

from dataclasses import dataclass
from datetime import datetime


class LibraryLimit(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class LibraryConflict(Exception):
    pass


@dataclass(frozen=True)
class Upload:
    original_filename: str
    media_type: str
    content: bytes
    content_sha256: str


@dataclass(frozen=True)
class Limits:
    owner_bytes: int
    owner_documents: int
    owner_queued: int


@dataclass(frozen=True)
class Claim:
    tenant_scope: str
    owner_scope: str
    document_id: str
    version: int
    media_type: str
    claimed_at: datetime
    attempts: int
