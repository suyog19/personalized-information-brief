"""Adapter-local pool configuration and reusable-session hygiene."""

import os
from typing import Any

import psycopg
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field, model_validator


class PoolSettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    min_size: int = Field(default=1, ge=1, le=64)
    max_size: int = Field(default=4, ge=1, le=64)
    max_waiting: int = Field(default=8, ge=1, le=1024)
    acquire_timeout_seconds: float = Field(default=2, gt=0, le=60, allow_inf_nan=False)

    @model_validator(mode="after")
    def ordered_sizes(self) -> "PoolSettings":
        if self.min_size > self.max_size:
            raise ValueError("pool min_size must not exceed max_size")
        return self

    @classmethod
    def from_environment(cls) -> "PoolSettings":
        fields = {
            "enabled": "PIB_POSTGRES_POOL_ENABLED",
            "min_size": "PIB_POSTGRES_POOL_MIN_SIZE",
            "max_size": "PIB_POSTGRES_POOL_MAX_SIZE",
            "max_waiting": "PIB_POSTGRES_POOL_MAX_WAITING",
            "acquire_timeout_seconds": "PIB_POSTGRES_POOL_ACQUIRE_TIMEOUT_SECONDS",
        }
        return cls.model_validate({k: os.environ[v] for k, v in fields.items() if v in os.environ})


async def reset_connection(connection: psycopg.AsyncConnection[dict[str, Any]]) -> None:
    # DISCARD ALL invalidates server prepared statements; disable the driver's
    # automatic preparation too, otherwise its cache can reference missing statements.
    connection.prepare_threshold = None
    await connection.set_isolation_level(None)
    await connection.set_read_only(None)
    await connection.set_deferrable(None)
    await connection.set_autocommit(True)
    try:
        await connection.execute("DISCARD ALL", prepare=False)
    finally:
        await connection.set_autocommit(False)
    connection.row_factory = dict_row
