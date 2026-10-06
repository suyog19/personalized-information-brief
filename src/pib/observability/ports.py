from typing import Protocol

from pib.observability.models import TelemetryEvent


class TelemetryPort(Protocol):
    def emit(self, event: TelemetryEvent) -> None: ...
