import psycopg
from psycopg.types.json import Jsonb

from pib.observability.models import TelemetryEvent


class PostgresTelemetry:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def emit(self, event: TelemetryEvent) -> None:
        # Reject accidentally oversized facts without storing arbitrary bodies.
        if len(event.model_dump_json().encode("utf-8")) > 8192:
            raise ValueError("bounded telemetry exceeded")
        try:
            with psycopg.connect(self.dsn, connect_timeout=5) as connection:
                run_id = event.agent_run_id
                if event.name.startswith("intent.canonicalization."):
                    run_id = run_id.removesuffix(":canonicalize")
                row = connection.execute(
                    "SELECT conversation_id FROM pii.runs WHERE run_id=%s",
                    (run_id,),
                ).fetchone()
                event = TelemetryEvent.model_validate(
                    {
                        **event.model_dump(),
                        "agent_run_id": run_id,
                        "trace_ref": run_id,
                        "attributes": {
                            **event.attributes,
                            **({"conversation_id": row[0]} if row else {}),
                        },
                    }
                )
                connection.execute(
                    "INSERT INTO pii.audit(run_id,event) VALUES (%s,%s)",
                    (run_id, Jsonb(event.model_dump(mode="json"))),
                )
        except psycopg.Error:
            # Run/command/operation records are authoritative during DB outage.
            # Observability must not cause a paid operation to execute twice.
            pass
