"""Refused search queries decline the action instead of failing the run (opt-in v0.1).

Discovery arguments that resemble a secret, payment data or the principal's own
identifiers are never sent to a provider. That guard is unchanged. Under this
version a refused query becomes a declined search in the agent's history, so the
agent can rephrase or finish, instead of the whole run failing. Refused text is
never echoed into history, events or telemetry.
"""

import os

QUERY_REFUSAL = "research-query-refusal"
QUERY_REFUSAL_VERSION = "v0.1"
QUERY_REFUSAL_ENV = "PIB_RESEARCH_QUERY_REFUSAL"
QUERY_REFUSAL_CODE = "RESEARCH_PRIVATE_IDENTIFIER_QUERY"

QUERY_REFUSED_SUMMARY = (
    "Search declined before dispatch: the query resembled personal, credential or "
    "payment data and was not sent. Rephrase it as a public-topic query without "
    "personal identifiers, credentials or long runs of digits."
)


def query_refusal_requested() -> bool:
    return os.environ.get(QUERY_REFUSAL_ENV) == "1"
