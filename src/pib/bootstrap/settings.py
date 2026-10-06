import os
from collections.abc import Mapping
from pathlib import Path

from pib.core.types import Contract, Text
from pib.runtime.models import ResourceLimits


class Settings(Contract):
    model_provider: Text = "openai"
    model: Text | None = None
    limits: ResourceLimits = ResourceLimits()
    corpus_path: Path = Path("evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl")

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] | None = None) -> "Settings":
        """Environment access only at bootstrap. No secrets in printable settings."""
        values = os.environ if environment is None else environment
        model = values.get("PIB_MODEL")
        return cls(
            model_provider=values.get("PIB_MODEL_PROVIDER", "openai"),
            model=model,
            corpus_path=Path(values.get("PIB_CORPUS_PATH", str(cls().corpus_path))),
        )
