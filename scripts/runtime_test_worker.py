"""Failure-injection worker. Test composition is intentionally outside production."""

import asyncio
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests" / "runtime"))
from support import CrashTelemetry, application  # noqa: E402

from pib.adapters.postgres.database import Database  # noqa: E402


def main():
    dsn = os.environ["PIB_TEST_POSTGRES_DSN"]
    app = application(dsn, telemetry=CrashTelemetry(Database(dsn)))
    app.runtime.start_worker()
    Path(os.environ["PIB_TEST_WORKER_READY"]).write_text("ready", encoding="utf-8")
    while True:
        try:
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                runner.run(app.runtime.reconcile())
        except Exception:
            pass
        time.sleep(0.2)


if __name__ == "__main__":
    main()
