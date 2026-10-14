"""Bounded Dapr outbound-health readiness probe; never retries application requests."""

from __future__ import annotations

import time
from urllib.error import URLError
from urllib.request import urlopen


def wait_for_dapr(*, timeout: float = 60, process=None) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            raise RuntimeError("Dapr exited before becoming ready")
        try:
            with urlopen("http://127.0.0.1:3500/v1.0/healthz/outbound", timeout=1) as response:
                if response.status == 204:
                    return
        except (URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(0.2)
    raise TimeoutError("Dapr outbound health did not become ready within the deadline")


if __name__ == "__main__":
    wait_for_dapr()
