"""Explicit paid-test worker. Never used by production bootstrap."""

import asyncio
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests" / "runtime"))
from support import CrashTelemetry, TestAuthorization  # noqa: E402

from pib.adapters.openai.scoped_model import ScopedOpenAIModel  # noqa: E402
from pib.adapters.postgres.database import Database  # noqa: E402
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions  # noqa: E402


def application():
    dsn = os.environ["PIB_TEST_POSTGRES_DSN"]
    return compose_durable(
        database=Database(dsn),
        model=ScopedOpenAIModel(api_key=os.environ["OPENAI_API_KEY"], model="gpt-6-sol"),
        authorization=TestAuthorization(),
        telemetry=CrashTelemetry(Database(dsn)),
        versions=deployed_versions("openai", "gpt-6-sol"),
        input_token_price_usd=0.000002,
        output_token_price_usd=0.000010,
    )


def main():
    app = application()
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
