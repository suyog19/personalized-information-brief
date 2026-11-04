"""Revalidate a caller-owned dependency before and after every raw dispatch."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar

from pydantic import BaseModel

from pib.model.execution import guarded_model_call
from pib.model.execution_trace import trace_buffer_position, veto_trace_response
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
        since = trace_buffer_position()

        async def after(result: ModelResponse) -> None:
            await self.check()
            if self.screen:
                await self.screen(result)
                await self.check()
            if self.typed_screen:
                await self.typed_screen(request, result, output_type)
                await self.check()

        if self.preserve_receipt:
            try:
                return await guarded_model_call(
                    self.delegate, request, output_type, self.check, after
                )
            except BaseException:
                if self.screen or self.typed_screen:
                    veto_trace_response(
                        request.operation_ref, reason="OUTPUT_REVIEW_UNAVAILABLE", since=since
                    )
                raise
        # Preserve other capabilities' existing exception/consent contracts.
        await self.check()
        try:
            result = await self.delegate.generate(request, output_type)
        except BaseException:
            if self.screen or self.typed_screen:
                veto_trace_response(
                    request.operation_ref, reason="OUTPUT_REVIEW_UNAVAILABLE", since=since
                )
            raise
        try:
            await after(result)
        except BaseException:
            veto_trace_response(request.operation_ref, since=since)
            raise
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
