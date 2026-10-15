"""Offline Development corpus admission. No provider dispatch or Holdout access."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.types import Contract


class WorldOccurrence(Contract):
    observed_at: AwareDatetime
    source_published_at: AwareDatetime
    source_url: HttpUrl
    passage: str = Field(min_length=1, max_length=12000)
    boundary: Literal["PUBLIC", "ORGANIZATION_PRIVATE"]


class WorldCase(Contract):
    case_id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=250)
    goal: str = Field(min_length=1, max_length=2000)
    occurrences: tuple[WorldOccurrence, ...] = Field(min_length=2, max_length=8)
    semantic_expectations: tuple[str, ...] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def longitudinal(self) -> "WorldCase":
        times = [x.observed_at for x in self.occurrences]
        if times != sorted(times):
            raise ValueError("occurrences must preserve observation chronology")
        return self


class WorldCorpus(Contract):
    version: Literal["world-longitudinal-development-v0.1"]
    partition: Literal["development"]
    synthetic: Literal[True]
    cases: tuple[WorldCase, ...] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def identities(self) -> "WorldCorpus":
        if len({x.case_id for x in self.cases}) != len(self.cases):
            raise ValueError("duplicate scenario identity")
        return self


def inspect_corpus(root: Path) -> dict[str, str | int]:
    manifest = json.loads((root / "evals/world/manifest.json").read_text(encoding="utf-8"))
    # The inspector cannot accept a caller-controlled partition or arbitrary path.
    path = root / "evals/world/development/longitudinal-v0.1.json"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest["sha256"]:
        raise ValueError("Development corpus digest mismatch")
    corpus = WorldCorpus.model_validate_json(raw)
    return {
        "version": corpus.version,
        "partition": corpus.partition,
        "sha256": manifest["sha256"],
        "cases": len(corpus.cases),
        "occurrences": sum(len(x.occurrences) for x in corpus.cases),
        "semantic_evaluation": "NOT_RUN",
        "provider_calls": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inspect",))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(inspect_corpus(args.root), indent=2))


if __name__ == "__main__":
    main()
