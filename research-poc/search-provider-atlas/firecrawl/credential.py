"""Prepared credential lookup. Current authorization boundary refuses before reading."""

from __future__ import annotations

import sys

LIVE_AUTHORIZED = False


def credential() -> str:
    if not LIVE_AUTHORIZED:
        raise ValueError("credential access disabled until reviewed Firecrawl authorization")
    if sys.platform != "win32":
        raise ValueError("live workbench requires Windows user credential store")
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
        value, _ = winreg.QueryValueEx(key, "FIRECRAWL_API_KEY")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing Firecrawl credential")
    return value
