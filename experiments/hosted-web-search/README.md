# Hosted web search: minimal manual smoke test

Standalone experiment: five identical research questions, two provider-native hosted web-search tools. No PIB orchestration, evaluator, production integration, or automated quality scores.

## Run

Install SDKs: `python -m pip install openai anthropic`

Set `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` in your local environment. Optionally override `OPENAI_SEARCH_MODEL` and `ANTHROPIC_SEARCH_MODEL` with supported models. Verify model/tool compatibility and pricing before live execution.

For a **single** live run (10 provider requests), set `HOSTED_SEARCH_LIVE=1` and `HOSTED_SEARCH_MAX_CALLS=10`, then run:

```bash
python -m unittest discover -s experiments/hosted-web-search -p 'test_*.py' -v
```

Without explicit live opt-in, tests skip without charging. **Do not rerun** without approving a fresh budget. The ceiling is per invocation, not an account-level budget enforcement mechanism; API errors may still incur charges. No automatic retries. Anthropic `max_uses=1` limits search invocations per request; OpenAI search invocations may vary. Inspect billing for actual costs.

Review the generated `results/*.md` and native `results/*.json` side by side. Results are local and gitignored. Check relevance, original sources, scope, contradictory findings, exact supporting quotations, citation accuracy and latency. A cited answer is not proof that the underlying source contains its claims.

**Privacy:** use only the five public synthetic questions; never upload user canonical intents or secrets. Native API responses can include sensitive metadata; do not commit generated results.

**Status:** code-only experiment. No paid calls executed by this PR; actual provider outcomes remain unverified.
