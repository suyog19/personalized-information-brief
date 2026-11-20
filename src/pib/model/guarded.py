"""Revalidate a caller-owned dependency before and after every raw dispatch."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar

from pydantic import BaseModel

from pib.model.execution import guarded_model_call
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
        preserve_receipt: bool = False,
    ) -> None:
        self.delegate, self.check = delegate, check
        self.screen = screen
        self.typed_screen = typed_screen
        self.preserve_receipt = preserve_receipt

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        async def after(result: ModelResponse) -> None:
            await self.check()
            if self.screen:
                await self.screen(result)
                await self.check()
            if self.typed_screen:
                await self.typed_screen(request, result, output_type)
                await self.check()

        if self.preserve_receipt:
            return await guarded_model_call(self.delegate, request, output_type, self.check, after)
        # Preserve other capabilities' existing exception/consent contracts.
        await self.check()
        result = await self.delegate.generate(request, output_type)
        await after(result)
        return result


_dispatch_scope: ContextVar[
    tuple[Callable[[], Awaitable[None]], Callable[[], Awaitable[None]] | None] | None
] = ContextVar("pii_model_dispatch_scope", default=None)


@asynccontextmanager
async def model_dispatch_scope(
    check: Callable[[], Awaitable[None]],
    *,
    provider_check: Callable[[], Awaitable[None]] | None = None,
) -> AsyncIterator[None]:
    """Carry owning capability fences into nested privacy/minimization calls."""
    token = _dispatch_scope.set((check, provider_check))
    try:
        yield
    finally:
        _dispatch_scope.reset(token)


async def revalidate_model_dispatch_scope(*, provider: bool = False) -> None:
    scope = _dispatch_scope.get()
    # Full caller checks can acquire the funding lock. Only an explicitly
    # supplied late check may run inside the already-funded provider path.
    check = scope[1 if provider else 0] if scope is not None else None
    if check is not None:
        await check()


def has_model_dispatch_scope() -> bool:
    return _dispatch_scope.get() is not None
