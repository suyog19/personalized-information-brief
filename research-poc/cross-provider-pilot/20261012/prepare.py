"""Freeze only the six quoted intents; never pass adjudicator hints to the model."""
import json
import re
from pathlib import Path

from pilot import ROOT, MODEL, MAX_DECISIONS, MAX_SEARCHES, MAX_INSPECTIONS, now, save, sha

REPO = ROOT.parents[2]
source = REPO / "docs/research/search-provider-atlas/synthesis/08-initial-pilot-questions-and-success-criteria-v0.1.md"
text = source.read_text(encoding="utf-8")
tasks = dict(re.findall(r"#### ((?:SF|CP|CX)-\d\d).*?\*\*User request:\*\*\s*\n\s*> ([^\n]+)", text, re.S))
if len(tasks) != 6 or any("Adjudicator" in value for value in tasks.values()):
    raise ValueError("intent extraction failed")
save(ROOT / "intents.json", tasks)
save(ROOT / "admission.json", {
    "state": "ADMITTED", "recorded_at": now(), "budget_authority": "owner task: shared USD5, no billing setting changes",
    "admitted_cases": ["SF-01"], "source_hosts": {
        "www.postgresql.org": {"license_url": "https://www.postgresql.org/about/licence/", "permission": "PostgreSQL license includes documentation; retain bounded inspected text with copyright/license notice"}
    },
    "perplexity": {"surface": "standalone REST POST /search, web, single-query max_results=5", "account": "existing personal API project", "preflight": "signed-in UI: credits USD4.97, standard Search USD0.005/request, auto-refill Disabled", "tariff_usd": "0.005", "tariff_url": "https://docs.perplexity.ai/docs/getting-started/pricing", "rights": "synthetic nonpersonal query; transient output processing; factual title/URL/date metadata and investigator analysis only; no provider snippets retained", "terms": ["https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service-search", "https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service"]},
    "firecrawl": {"surface": "v2 REST /search, web only, no scrape, no partner routing", "preflight": "signed-in UI: Free, USD0/month, 976 credits, no card, no subscription, Smart Upgrade unchecked", "max_credits": 2, "effective_cash_usd": "0", "conservative_budget_equivalent_usd": "0.010", "equivalent_basis": "displayed Hobby topup USD5/1000, not activated; counts against USD5 even though Free credits", "tariff_url": "https://docs.firecrawl.dev/features/search", "rights": "noncommercial synthetic internal research; no third-party prose/images retained; factual title/URL/order and investigator analysis", "terms": "https://www.firecrawl.dev/terms-of-service"},
    "openai": {"surface": "standard Chat Completions, pinned gpt-4.1-mini-2025-04-14; store=false; no hosted tools", "preflight": "signed-in personal organization: prepaid PAYGO USD3.14, auto-reload OFF; billing links standard pricing", "input_usd_per_million": "0.40", "output_usd_per_million": "1.60", "max_reservation_usd": "0.43", "basis": "entire 1047576-token context plus 1536 output tokens costs <=USD0.421488; no generated tool fanout", "tariff_url": "https://developers.openai.com/api/docs/models/gpt-4.1-mini"},
    "excluded": {"exa": "standard terms 4.2(a) output copying/retention exception unestablished", "brave": "standard evaluation/storage restrictions", "parallel": "evaluation-publication consent absent", "tavily": "performance-disclosure permission absent", "google": "grounding not equivalent raw retrieval; entitlement/retention not established", "microsoft": "owned-index execution does not admit public-web grounding"},
    "managed_research": "excluded: total lifecycle/cost/recovery not established", "retries": 0,
    "credential_binding": "existing local environment credentials authorized; no values copied to evidence; dashboard account correspondence requires postflight meter correlation; public standard tariffs used, no custom contract evidenced",
    "human_calibration": "Two independent human assessors not available. Smoke is methodological/transport calibration, not calibrated evaluator-effectiveness evidence. Final model review plus operator source inspection; report this limitation.",
})
save(ROOT / "configuration.json", {
    "reference_pr": 71, "reference_commit": "d7dbeba03b9e0d1f4d0ce372e7bd27b2b281c3d8",
    "recorded_at": now(), "date_of_knowledge": "2026-10-12", "model": MODEL,
    "stage_ceiling_usd": "1.00", "shared_ceiling_usd": "5.00", "contingency_usd": "1.00",
    "initial_order": ["SF-01-A", "SF-01-B", "SF-01-C"], "order_limitation": "required smoke baseline first; no repetitions/randomized crossover; do not infer stable provider superiority",
    "arms": {"A": "Perplexity discovery", "B": "sequential always-second diagnostic: Perplexity then Firecrawl; agent chooses queries and source inspections", "C": "adaptive selection of either/both; no forced provider order"},
    "common": {"skill": "research-skill.md", "inspection": "direct licensed original-source HTTPS; no redirects, <=1MiB, text <=24000 chars", "evaluator": "evaluator.md; fresh context, no provider/arm identity or decision transcript; same pinned model", "max_decisions": MAX_DECISIONS, "max_searches": MAX_SEARCHES, "max_inspections": MAX_INSPECTIONS},
    "pins": {name: sha((ROOT / name).read_bytes()) for name in ["intents.json", "research-skill.md", "evaluator.md", "pilot.py", "admission.json"]},
})
print("Frozen six intent-only prompts and admitted SF-01 smoke; zero provider dispatch.")
