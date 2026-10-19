"""Revalidate a caller-owned dependency before and after every raw dispatch."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar

from pydantic import BaseModel

from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort


class RevalidatingModel:
    def __init__(
        self,
        delegate: ModelPort,
        check: Callable[[], Awaitable[None]],
        screen: Callable[[ModelResponse], Awaitable[None]] | None = None,
        *,
        typed_screen: Callable[[ModelRequest, ModelResponse, type[BaseModel]], Awaitable[None]]
        | None = None,
    ) -> None:
        self.delegate, self.check = delegate, check
        self.screen = screen
        self.typed_screen = typed_screen

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        await self.check()
        result = await self.delegate.generate(request, output_type)
        await self.check()
        if self.screen:
            await self.screen(result)
            # Semantic privacy screening may itself await a provider. Recheck
            # source rights and generations before releasing text to the ledger.
            await self.check()
        if self.typed_screen:
            await self.typed_screen(request, result, output_type)
            await self.check()
        return result


_dispatch_scope: ContextVar[Callable[[], Awaitable[None]] | None] = ContextVar(
    "pii_model_dispatch_scope", default=None
)


@asynccontextmanager
async def model_dispatch_scope(check: Callable[[], Awaitable[None]]) -> AsyncIterator[None]:
    """Carry owning capability fences into nested privacy/minimization calls."""
    token = _dispatch_scope.set(check)
    try:
        yield
    finally:
        _dispatch_scope.reset(token)


async def revalidate_model_dispatch_scope() -> None:
    check = _dispatch_scope.get()
    if check is not None:
        await check()


def has_model_dispatch_scope() -> bool:
    return _dispatch_scope.get() is not None
