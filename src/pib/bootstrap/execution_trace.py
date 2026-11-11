"""One DEV sink at composition root; never an agent setting or telemetry sink."""

import os
from weakref import WeakValueDictionary

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.execution_trace import PostgresExecutionTrace
from pib.model.execution_trace import ExecutionTraceService

_services: WeakValueDictionary[Database, ExecutionTraceService] = WeakValueDictionary()


def execution_trace_service(database: Database) -> ExecutionTraceService | None:
    if os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV":
        return None
    if database not in _services:
        sink = PostgresExecutionTrace(database)
        service = ExecutionTraceService(sink)
        sink.on_toggle = service.setting_changed
        _services[database] = service
    return _services[database]


def configure_execution_trace(database: Database) -> PostgresExecutionTrace | None:
    service = execution_trace_service(database)
    return service.sink if service and isinstance(service.sink, PostgresExecutionTrace) else None
