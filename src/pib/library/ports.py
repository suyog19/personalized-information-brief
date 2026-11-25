"""PII-owned Library capability ports; vendor runtimes stay behind adapters."""

from typing import Any, Protocol

from pib.identity.models import Principal
from pib.library.models import Claim, Limits, Upload


class PassageEmbedder(Protocol):
    """Local, unpaid text embedding. Vectors are unit length."""

    model: str
    model_revision: str
    dimensions: int

    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class PassageReranker(Protocol):
    """Local, unpaid relevance scoring of (question, passage) pairs; higher is better."""

    model: str
    model_revision: str

    def score(self, question: str, passages: list[str]) -> list[float]: ...


class LibraryRepository(Protocol):
    async def usage(self, principal: Principal) -> dict[str, int]: ...

    async def list_documents(self, principal: Principal) -> list[dict[str, Any]]: ...

    async def document(self, principal: Principal, document_id: str) -> dict[str, Any] | None: ...

    async def create(
        self,
        principal: Principal,
        document_id: str,
        title: str,
        upload: Upload,
        limits: Limits,
        collection_id: str | None = None,
    ) -> None: ...

    async def replace(
        self, principal: Principal, document_id: str, upload: Upload, limits: Limits
    ) -> bool: ...

    async def rename(self, principal: Principal, document_id: str, title: str) -> bool: ...

    async def delete(self, principal: Principal, document_id: str) -> bool: ...

    async def collections(self, principal: Principal) -> list[dict[str, Any]]: ...

    async def create_collection(
        self, principal: Principal, collection_id: str, name: str, maximum: int
    ) -> None: ...

    async def rename_collection(
        self, principal: Principal, collection_id: str, name: str
    ) -> bool: ...

    async def delete_collection(self, principal: Principal, collection_id: str) -> bool: ...

    async def set_member(
        self, principal: Principal, collection_id: str, document_id: str, member: bool
    ) -> bool: ...

    async def search(
        self,
        principal: Principal,
        *,
        text: str,
        vector: list[float],
        model: str,
        model_revision: str,
        collection_id: str | None,
        document_ids: list[str] | None,
        candidates: int,
    ) -> dict[str, Any]: ...

    async def passages(
        self, principal: Principal, keys: list[tuple[str, int, int]]
    ) -> list[dict[str, Any]]: ...

    async def section_openings(
        self, principal: Principal, keys: list[tuple[str, int, str, int]]
    ) -> list[dict[str, Any]]: ...

    async def save_answer(self, principal: Principal, record: dict[str, Any]) -> None: ...

    async def answer(
        self, principal: Principal, answer_id: str
    ) -> tuple[dict[str, Any], list[dict[str, Any]]] | None: ...

    async def answers(self, principal: Principal, limit: int = 50) -> list[dict[str, Any]]: ...

    async def delete_answer(self, principal: Principal, answer_id: str) -> bool: ...

    async def answer_limit(self) -> dict[str, Any]: ...

    async def set_answer_limit(
        self, principal: Principal, max_calls: int, max_usd: Any, expected_version: int
    ) -> None: ...

    async def admit_answer(self, answer_id: str, calls: int, usd: Any) -> bool: ...

    async def settle_answer(self, answer_id: str, *, known: bool, calls: int, usd: Any) -> None: ...

    async def claim(self, *, lease_seconds: int, max_attempts: int) -> Claim | None: ...

    async def content(self, claim: Claim) -> bytes | None: ...

    async def complete(
        self,
        claim: Claim,
        *,
        extractor_version: str,
        chunker_version: str,
        units: int,
        chunks: list[tuple[str, dict[str, Any]]],
        vectors: list[list[float]],
        model: str,
        model_revision: str,
    ) -> bool: ...

    async def topic_links(self, principal: Principal, tracking_id: str) -> dict[str, list[str]]: ...

    async def set_topic_links(
        self,
        principal: Principal,
        tracking_id: str,
        document_ids: list[str],
        collection_ids: list[str],
    ) -> bool: ...

    async def topic_document_ids(self, principal: Principal, tracking_id: str) -> list[str]: ...

    async def linked_topics(self, principal: Principal) -> dict[str, list[str]]: ...

    async def missing_embeddings(
        self, *, model: str, model_revision: str, limit: int
    ) -> list[dict[str, Any]]: ...

    async def add_embeddings(
        self,
        rows: list[tuple[str, str, str, int, int]],
        vectors: list[list[float]],
        *,
        model: str,
        model_revision: str,
    ) -> int: ...

    async def fail(self, claim: Claim, code: str) -> bool: ...

    async def release(self, claim: Claim) -> None: ...
