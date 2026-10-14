"""Standalone, opt-in live hosted web-search comparison. No PIB runtime dependencies."""
import json
import os
import time
import unittest
from datetime import UTC, datetime
from pathlib import Path

INTENTS = [
    {
        "id": "fact",
        "intent": (
            "Identify the official Python 3.13 release "
            "date, citing the primary release announcement."
        ),
    },
    {
        "id": "recent",
        "intent": (
            "Identify the latest published Python security release "
            "announcement as of the search date, with date and official URL."
        ),
    },
    {
        "id": "compare",
        "intent": (
            "Compare OpenAI and Anthropic official documentation "
            "on web-search API citation support; cite both vendors."
        ),
    },
    {
        "id": "conflict",
        "intent": (
            "Investigate whether research establishes that AI coding assistants always "
            "improve developer productivity; report contradictory evidence and study limitations."
        ),
    },
    {
        "id": "narrow",
        "intent": (
            "Find primary empirical studies measuring reliability of AI-generated code under "
            "independently executed tests, distinguishing benchmarks from real-world deployment."
        ),
    },
]
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results"
CONTRACT = (ROOT / "RESEARCH_CONTRACT.md").read_text(encoding="utf-8")
MODE = os.getenv("HOSTED_SEARCH_MODE", "baseline")
if MODE not in {"baseline", "contract"}:
    raise ValueError("HOSTED_SEARCH_MODE must be baseline or contract")


def run_live(provider, intent):
    if os.getenv("HOSTED_SEARCH_LIVE") != "1":
        raise unittest.SkipTest("Set HOSTED_SEARCH_LIVE=1 to authorize paid live calls")
    if os.getenv("HOSTED_SEARCH_MAX_CALLS") != "10":
        raise unittest.SkipTest("Explicit ten-call ceiling required: HOSTED_SEARCH_MAX_CALLS=10")
    query = intent["intent"]
    if MODE == "contract":
        query = CONTRACT + "\n\nAccepted intent:\n" + query
    if provider == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            raise unittest.SkipTest("OPENAI_API_KEY missing")
        from openai import OpenAI
        model = os.getenv("OPENAI_SEARCH_MODEL", "gpt-5")
        started = time.perf_counter()
        response = OpenAI(max_retries=0, timeout=90).responses.create(
            model=model,
            tools=[{"type": "web_search"}],
            input=query,
        )
        raw = response.model_dump(mode="json")
        answer = response.output_text
    else:
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise unittest.SkipTest("ANTHROPIC_API_KEY missing")
        from anthropic import Anthropic
        model = os.getenv("ANTHROPIC_SEARCH_MODEL", "claude-sonnet-4-5")
        started = time.perf_counter()
        search_tool = {
            "type": "web_search_20250305",
            "name": "web_search",
            "max_uses": 3 if MODE == "contract" else 1,
        }
        response = Anthropic(max_retries=0, timeout=90).messages.create(
            model=model,
            max_tokens=6000 if MODE == "contract" else 2048,
            tools=[search_tool],
            messages=[{"role": "user", "content": query}],
        )
        raw = response.model_dump(mode="json")
        answer = "\n".join(
            block.text for block in response.content if block.type == "text"
        )
    elapsed = round(time.perf_counter() - started, 3)
    target = OUTPUT / MODE
    target.mkdir(parents=True, exist_ok=True)
    payload = {
        "provider": provider,
        "model": model,
        "intent": intent,
        "mode": MODE,
        "contract_version": "v0.1" if MODE == "contract" else None,
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "latency_seconds": elapsed,
        "answer": answer,
        "response": raw,
        "cost_usd": None, "cost_note": "Not calculated; check provider billing.",
    }
    path = target / f"{provider}-{intent['id']}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    (target / f"{provider}-{intent['id']}.md").write_text(
        f"# {provider}: {intent['id']}\n\n**Intent:** {intent['intent']}\n\n"
        f"**Model:** {model}  **Latency:** {elapsed}s\n\n{answer}\n", encoding="utf-8"
    )
    return payload


class TestOpenAIWebSearch(unittest.TestCase):
    def test_intents(self):
        for intent in INTENTS:
            with self.subTest(intent=intent["id"]):
                self.assertTrue(run_live("openai", intent)["answer"])


class TestAnthropicWebSearch(unittest.TestCase):
    def test_intents(self):
        for intent in INTENTS:
            with self.subTest(intent=intent["id"]):
                self.assertTrue(run_live("anthropic", intent)["answer"])


if __name__ == "__main__":
    unittest.main()
