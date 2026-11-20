"""Best-effort diagnostic erasure within an existing authorized owner mutation."""

import logging
import os
from typing import Any


async def erase_owner_traces(connection: Any, scope: str) -> None:
    if os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV":
        return
    try:
        # A savepoint keeps optional diagnostic failures out of the PIB mutation.
        async with connection.transaction():
            await connection.execute("SELECT pii.erase_llm_trace_owner(%s)", (scope,))
    except Exception:
        # The existing owner mutation writes its authoritative erasure counter
        # atomically. This optional cleanup/cache is never the sole read-time fence.
        try:
            logging.getLogger("pib.execution_trace").warning("llm_trace.cleanup_pending")
        except Exception:
            pass
