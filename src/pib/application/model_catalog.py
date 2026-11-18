"""Versioned, closed LLM catalog. Prices are reference data, never spending authority."""

CATALOG_VERSION = "llm-catalog-2026-11-18-v2"
TARIFF_VERSION = "llm-standard-global-2026-10-26-v1"
MODELS_BY_PROVIDER: dict[str, tuple[str, ...]] = {
    "openai": ("gpt-6-sol", "gpt-6.1-sol", "gpt-6.2-sol"),
    "anthropic": ("claude-sonnet-5-5", "claude-opus-5-5"),
}
# Verified reference floors, USD/token. Caller grants and conservative ceilings
# remain separate; processing/cache modes must match their approved tariffs.
STANDARD_TOKEN_PRICES = {
    "openai": {
        "gpt-6-sol": (0.000002, 0.000010),
        "gpt-6.1-sol": (0.000002, 0.000010),
        "gpt-6.2-sol": (0.000002, 0.000010),
    },
    "anthropic": {
        "claude-sonnet-5-5": (0.000002, 0.000010),
        "claude-opus-5-5": (0.000004, 0.000020),
    },
}


def supported_model(provider: str, model: str | None) -> bool:
    return model is not None and model in MODELS_BY_PROVIDER.get(provider, ())
