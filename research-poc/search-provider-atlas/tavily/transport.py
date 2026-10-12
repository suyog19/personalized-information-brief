"""Offline boundary. No provider or credential access is implemented in this phase."""

from typing import NoReturn


def dispatch(*args: object, **kwargs: object) -> NoReturn:
    raise PermissionError("Tavily authority is zero credits / USD 0; live activation required")


def credential() -> NoReturn:
    raise PermissionError("Credential reads disabled in the offline phase")
