"""Versioned, closed LLM catalog. Prices are reference data, never spending authority."""

CATALOG_VERSION = "llm-catalog-2026-11-18-v2"
TARIFF_VERSION = "llm-standard-global-2026-10-26-v1"
MODELS_BY_PROVIDER: dict[str, tuple[str, ...]] = {
    "openai": ("gpt-6-sol", "gpt-6.1-sol", "gpt-6.2-sol"),
    "anthropic": ("claude-sonnet-5-5", "claude-opus-5-5"),
    "gemini": (
        "gemini-3.6-flash",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash",
        "gemini-2.5-pro",
        "gemini-2.0-flash",
    ),
    "groq": (
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "llama-3.3-70b-versatile",
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "qwen/qwen3-32b",
        "llama-3.1-8b-instant",
    ),
    "cerebras": (
        "llama-3.3-70b",
        "qwen-3-32b",
        "llama3.1-8b",
    ),
    "openrouter": (
        "nvidia/nemotron-3.5-lightning:free",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "openrouter/free",
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "inclusionai/ling-3.2-flash:free",
        "meta-llama/llama-3.3-70b-instruct:free",
        "qwen/qwen3-32b:free",
        "google/gemini-2.5-flash-preview",
        "deepseek/deepseek-chat-v3-0324:free",
    ),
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
    "gemini": {
        "gemini-3.6-flash": (0.0000003, 0.0000025),
        "gemini-3.5-flash": (0.0000003, 0.0000025),
        "gemini-3.5-flash-lite": (0.0000001, 0.0000004),
        "gemini-3.8-flash": (0.0000003, 0.0000025),
        "gemini-3.1-flash-lite": (0.0000001, 0.0000004),
        "gemini-2.5-flash": (0.0000003, 0.0000025),
        "gemini-2.5-pro": (0.00000125, 0.000010),
        "gemini-2.0-flash": (0.0000001, 0.0000004),
    },
    "groq": {
        "qwen/qwen3.8-27b": (0.00000025, 0.00000050),
        "openai/gpt-oss-120b": (0.00000050, 0.00000080),
        "openai/gpt-oss-20b": (0.00000010, 0.00000020),
        "llama-3.3-70b-versatile": (0.00000059, 0.00000079),
        "meta-llama/llama-4-scout-17b-16e-instruct": (0.00000011, 0.00000034),
        "qwen/qwen3-32b": (0.00000029, 0.00000059),
        "llama-3.1-8b-instant": (0.00000005, 0.00000008),
    },
    "cerebras": {
        "llama-3.3-70b": (0.00000085, 0.00000120),
        "qwen-3-32b": (0.00000040, 0.00000080),
        "llama3.1-8b": (0.00000010, 0.00000010),
    },
    "openrouter": {
        "nvidia/nemotron-3.5-lightning:free": (0.0000001, 0.0000002),
        "nvidia/nemotron-3-ultra-550b-a55b:free": (0.0000001, 0.0000002),
        "openrouter/free": (0.0000001, 0.0000002),
        "google/gemma-4-31b-it:free": (0.0000001, 0.0000002),
        "google/gemma-4-26b-a4b-it:free": (0.0000001, 0.0000002),
        "inclusionai/ling-3.2-flash:free": (0.0000001, 0.0000002),
        "meta-llama/llama-3.3-70b-instruct:free": (0.0000001, 0.0000002),
        "qwen/qwen3-32b:free": (0.0000001, 0.0000002),
        "google/gemini-2.5-flash-preview": (0.0000003, 0.0000025),
        "deepseek/deepseek-chat-v3-0324:free": (0.0000001, 0.0000002),
    },
}


def supported_model(provider: str, model: str | None) -> bool:
    return model is not None and model in MODELS_BY_PROVIDER.get(provider, ())
