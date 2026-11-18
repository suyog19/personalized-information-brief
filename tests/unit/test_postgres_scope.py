"""The optimized fixture owns and closes each pool, including failed journeys."""

import asyncio

import pytest

from tests.postgres_scope import pooled, run


@pytest.mark.parametrize("failure", [None, AssertionError, asyncio.CancelledError])
def test_pools_close_in_reverse_order_on_their_own_loop_after_any_outcome(failure):
    events = []

    class Database:
        def __init__(self, name):
            self.name = name

        async def open(self):
            self.loop = asyncio.get_running_loop()
            assert self.pool_settings.enabled
            events.append(("open", self.name))

        async def close(self):
            assert self.loop is asyncio.get_running_loop()
            events.append(("close", self.name))

    async def exercise():
        await pooled(Database("canonical"))
        await pooled(Database("application"))
        if failure:
            raise failure()

    if failure:
        with pytest.raises(failure):
            run(exercise())
    else:
        run(exercise())
    assert events == [
        ("open", "canonical"),
        ("open", "application"),
        ("close", "application"),
        ("close", "canonical"),
    ]
    # A second scope cannot inherit the first scope or its already-closed pools.
    if not failure:
        run(exercise())
        assert events[4:] == events[:4]
