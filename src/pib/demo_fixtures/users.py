"""Exact-byte admission for the owner-reviewed #193 academic baseline only."""

import hashlib
from importlib.resources import files
from typing import Literal

from pydantic import Field

from pib.bootstrap.developer_auth import normalize_email
from pib.core.types import Contract
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import Narrative

FIXTURE_SHA256 = "12b80cd688bfa1e12bc2afc6285179a8f8b74a2a56c5b88ae3a1dcc70165ce87"
VERSION = "capstone-demo-users-v1"
KINDS = ("background", "existing_knowledge", "interests", "priorities", "presentation_preferences")


class Statement(Contract):
    id: str = Field(pattern=r"^user[1-9]-s[1-5]$")
    kind: Literal[
        "background", "existing_knowledge", "interests", "priorities", "presentation_preferences"
    ]
    prose: str = Field(min_length=10, max_length=1000)
    applicability: str = Field(min_length=1, max_length=100)


class Profile(Contract):
    id: str
    email: str
    persona: str
    area: str
    level: Literal["Beginner", "Practitioner", "Specialist", "Control"]
    personalization_enabled: bool
    learning_enabled: Literal[False]
    statements: tuple[Statement, ...]

    def narratives(self, incarnation: int) -> tuple[Narrative, ...]:
        if incarnation < 1:
            raise ValueError("Positive fixture incarnation required")
        return tuple(
            Narrative(f"{VERSION}:{s.id}:{incarnation}", 1, s.prose, "EXPLICIT", s.applicability)
            for s in self.statements
        )


class Fixture(Contract):
    version: Literal["capstone-demo-users-v1"]
    users: tuple[Profile, ...]
    experiments: dict[str, object]


def load_fixture(content: bytes | None = None) -> Fixture:
    content = (
        content
        if content is not None
        else files(__package__).joinpath("users-v1.json").read_bytes()
    )
    if len(content) > 40000 or hashlib.sha256(content).hexdigest() != FIXTURE_SHA256:
        raise ValueError("Reviewed immutable v1 fixture hash mismatch")
    fixture = Fixture.model_validate_json(content)
    ids: set[str] = set()
    prose: set[str] = set()
    if len(fixture.users) != 10:
        raise ValueError("Ten primary profiles required")
    for i, user in enumerate(fixture.users, 1):
        if (
            user.id != f"user{i}"
            or user.email != f"user{i}@demo.test"
            or normalize_email(user.email) != user.email
            or user.personalization_enabled != (i != 10)
            or len(user.statements) != (5 if i != 10 else 0)
        ):
            raise ValueError("Fixture identity/count/controls mismatch")
        for j, statement in enumerate(user.statements, 1):
            if (
                statement.id != f"user{i}-s{j}"
                or statement.id in ids
                or statement.prose in prose
                or statement.kind != KINDS[j - 1]
                or statement.applicability != user.area
                or contains_obvious_secret_or_payment_data(statement.prose)
            ):
                raise ValueError("Invalid synthetic statement")
            ids.add(statement.id)
            prose.add(statement.prose)
    return fixture
