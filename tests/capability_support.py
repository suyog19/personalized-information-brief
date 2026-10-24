"""Explicit capability state for unpaid fixtures exercising enabled pathways."""

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.application.capabilities import CapabilityPatch, CapabilitySettings
from pib.identity.models import Principal


class StaticCapabilities:
    def __init__(self, **flags):
        self.value = CapabilitySettings(**flags)

    async def current(self):
        return self.value


async def set_capabilities(database, **flags):
    controls = PostgresCapabilities(database)
    current = await controls.current()
    return await controls.update(
        Principal(user_id="synthetic-admin", roles=("ADMIN",)),
        CapabilityPatch(expected_version=current.version, **flags),
    )
