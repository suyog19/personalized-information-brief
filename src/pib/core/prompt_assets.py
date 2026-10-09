"""Small PII-owned loader for immutable, component-owned instruction resources."""

import json
from importlib.resources import files

from pib.core.semantic_contract import text_digest


class PromptResourceError(ValueError):
    """Missing, unsupported or changed trusted instructions; never fall back."""


def load_instructions(package: str, identity: str, version: str) -> str:
    """Load an explicitly registered revision, validating its portable text digest.

    The package and identity come from trusted application code, never user input.
    Composition and context remain the owning component's responsibility.
    """
    label = f"{package}:{identity}:{version}"
    try:
        assets = files(package)
        manifest = json.loads(assets.joinpath("prompt-manifest.json").read_text(encoding="utf-8"))
        entry = manifest[identity][version]
        name = entry["resource"]
        if not isinstance(name, str) or "/" in name or "\\" in name or name in {".", ".."}:
            raise ValueError("invalid resource name")
        text = assets.joinpath(name).read_text(encoding="utf-8")
        if not text.strip() or text_digest(text) != entry["sha256"]:
            raise ValueError("content fingerprint mismatch")
        return text
    except (ImportError, OSError, ValueError, KeyError, TypeError) as error:
        raise PromptResourceError(f"Unavailable or invalid prompt resource {label}") from error
