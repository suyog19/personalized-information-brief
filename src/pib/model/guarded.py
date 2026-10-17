"""Revalidate a caller-owned dependency before and after every raw dispatch."""

from collections.abc import Awaitable, Callable

from pydantic import BaseModel

from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort


class RevalidatingModel:
    def __init__(
        self,
        delegate: ModelPort,
        check: Callable[[], Awaitable[None]],
        screen: Callable[[ModelResponse], Awaitable[None]] | None = None,
    ) -> None:
        self.delegate, self.check = delegate, check
        self.screen = screen

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        await self.check()
        result = await self.delegate.generate(request, output_type)
        await self.check()
        if self.screen:
            await self.screen(result)
        return result
