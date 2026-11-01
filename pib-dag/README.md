# PIB-DAG — Personalized Information Brief (7-Node DAG + Hybrid RAG + MLOps Workbench)

A self-contained, zero-vendor-lock-in **7-Node Directed Acyclic Graph (DAG)** application for generating **Personalized, Grounded, and Verifiable Information Briefs**. Built to satisfy all three Capstone engineering layers (**Layer 1: Intelligence**, **Layer 2: Evaluation**, **Layer 3: Deployment & Observability**).

---

## 🚀 Quick Start for a New User (Fresh Clone)

### Option A: Local Python Virtual Environment (Recommended for Development)

```bash
# 1. Create and activate an isolated virtual environment inside pib-dag/
python3 -m venv pib-dag/.venv
source pib-dag/.venv/bin/activate

# 2. Install dependencies
pip install -r pib-dag/requirements.txt

# 3. (Optional) Create your personal, Git-ignored .env file for cloud LLM/Search keys
cp pib-dag/.env.example pib-dag/.env
# Edit pib-dag/.env to add GEMINI_API_KEY, GROQ_API_KEY, or TAVILY_API_KEY if desired.
# Note: The app works 100% out-of-the-box with ZERO keys using the Grounded Local Engine!

# 4. Start the FastAPI + SSE Streaming Server on port 8080
pib-dag/.venv/bin/uvicorn app.main:app --app-dir pib-dag --host 127.0.0.1 --port 8080
```

Then open **`http://127.0.0.1:8080`** in your browser.

---

### Option B: Containerized Deployment with Docker Compose (API + Prometheus + Grafana)

```bash
cd pib-dag

# 1. (Optional) Create your local .env file from template
cp .env.example .env

# 2. Build and launch the 3-container stack
docker compose up --build -d
```

- **PIB-DAG Web Workbench & API:** `http://127.0.0.1:8080`
- **Prometheus Metrics & Alerts UI:** `http://127.0.0.1:9090`
- **Grafana MLOps Dashboard:** `http://127.0.0.1:3000` (login: `admin` / `admin`)

---

## 🔐 API Key Security & Multi-Developer Isolation Policy

1. **Never Uploaded to GitHub:**
   - Both root [`.gitignore`](../.gitignore) and [`pib-dag/.gitignore`](.gitignore) strictly exclude `.env`, `.env.*` (except `.env.example`), `.venv/`, and local SQLite runtime files (`data/*.db`).
   - Only [`pib-dag/.env.example`](.env.example) (which contains **empty placeholders**) is tracked in Git.
2. **Per-User / Per-Deployment Local Keys:**
   - Every new developer or deployment creates their own local `pib-dag/.env` (via `cp pib-dag/.env.example pib-dag/.env`) or enters keys directly in **Tab 5 (`🔑 Free-Tier External LLM & Search API Keys`)** of the UI.
   - Keys entered in the UI are held **strictly in-memory for the active server process** ([`RuntimeCredentials`](app/providers.py)) and are **never** written to SQLite databases, run logs, or Git-tracked files.

---

## 🐳 How Docker is Used in This Project

This repository contains two complementary Docker setups:
1. **In `pib-dag/` ([`pib-dag/Dockerfile`](Dockerfile) & [`pib-dag/docker-compose.yml`](docker-compose.yml)) — Lightweight MLOps Stack:**
   - **`pib-dag-api` container:** Packages the Python 3.11 FastAPI server, 7-Node DAG engine, and embedded SQLite Vector DB + User Profile Store using a named Docker volume (`pib_dag_data:/app/data`) so each developer's container has isolated local persistence.
   - **`prometheus` container (`prom/prometheus`):** Scrapes `http://pib-dag-api:8080/metrics` every 5 seconds using [`observability/prometheus.yml`](observability/prometheus.yml) and evaluates SLA alert rules in [`observability/alerts.yml`](observability/alerts.yml) (`HighHallucinationWithholdRate`, `DAGNodeP95LatencyBreach`, `VectorRetrievalLowSimilarityDrift`, `RunCostCeilingExceeded`).
   - **`grafana` container (`grafana/grafana`):** Visualizes node latency, token usage, cost, and faithfulness using [`observability/grafana_dashboard.json`](observability/grafana_dashboard.json).
2. **In the Root Original App (`docker-compose.yml`) — Heavy Enterprise Microservice Infrastructure:**
   - The original reference app uses Docker to run **PostgreSQL 16 (`pgvector`)**, **Redis**, **Dapr Placement & Scheduler sidecars**, and **OpenTelemetry Collector**. `pib-dag/` replaces those heavy external daemons with zero-config embedded SQLite + native async Python so any evaluator can run the entire system in seconds with zero infrastructure friction.

---

## 🧠 7-Node DAG Architecture & Core Mathematical Defenses

```text
[1. intent_formation] ──► [2. search_discovery] ──► [3. source_inspection]
                                                            │
[7. brief_composer] ◄── [6. independent_evaluator] ◄── [5. research_synthesis] ◄── [4. vector_rag_rerank]
```

1. **Node 1 — `intent_formation` ([`app/nodes.py`](app/nodes.py)):**
   - Injects auto-captured user location/currency (`Bengaluru, India • INR`), expertise level, active interests, negative exclusions, and progressively learned profile traits into `CanonicalIntent`.
   - Supports **Stateless Baseline Mode (`enable_personalization=False`)** and side-by-side comparison (`POST /api/v1/run/compare-personalization`).
2. **Nodes 2 & 3 — `search_discovery` & `source_inspection` ([`app/providers.py`](app/providers.py), [`app/vector_store.py`](app/vector_store.py)):**
   - Searches Tavily / Wikipedia / Local Vector Corpus.
   - Applies strict DOM/JS/JSON-LD sanitization (`sanitize_web_prose`, `is_clean_prose_chunk`), partitions chunks by `domain`, and stamps every chunk with a cryptographic **`content_sha256` digest**.
3. **Node 4 — `vector_rag_rerank` (Composite Mathematical Novelty & Feedback Ranker):**
   - Filters strictly by domain namespace (`WHERE domain = ?`) and ranks chunks via:
     $$\text{RankScore}(q, d) = 0.72 \cdot S_{\text{CrossEncoder}}(q, d) + 0.22 \cdot \left(1.0 - \max_{h \in \text{Seen}} \text{Sim}(d, h)\right) - 0.06 \cdot \text{AgeDecay}(t) + \delta_{\text{feedback}}(d)$$
   - Computes a composite **SHA-256 Evidence Fingerprint (`evidence_fingerprint_sha256`)**. If no new information has been published since the user's last search (`evidence_delta_status == "NO_CHANGE"`), Nodes 5 & 6 skip redundant LLM calls (`0 tokens`, `$0.00`) and serve the verified brief from the previous search.
4. **Node 5 — `research_synthesis` (Model A + Complexity-Based Multi-Agent Fan-Out):**
   - Classifies query complexity in Node 1 (`SIMPLE_SINGLE_HOP` vs. `COMPLEX_MULTI_AGENT_FANOUT`). For complex comparative/multi-metric queries, dynamically spawns **3 parallel Aspect Specialist Sub-Agents via `asyncio.gather(...)`**, scores each sub-agent's Aspect Coverage (`Citation Grounding 40% + Quantitative Density 30% + Aspect Lexical Coverage 30%`), and synthesizes grounded findings, quantitative `comparison_table` rows, and explicit metric abstentions (`_check_deliverable_abstentions`).
5. **Node 6 — `independent_evaluator` (Model B Cross-Model Judge + Two-Tier Gate):**
   - Enforces **Gate A (Topical Relevance)** + **Gate B (SHA-256 Byte Containment)** to prevent both hallucinations and cross-domain "faithful but irrelevant" leaks.
6. **Node 7 — `brief_composer`:**
   - Verifies that all caveats and limitations survive verbatim and attaches **"💡 Why Am I Seeing This?" (`why_surfaced`)** explanations to every finding.

---

## 🧪 Running Tests & Layer 2 Evaluation Scorecard

```bash
# Run the 14 unit & integration tests (DAG order, Hybrid RAG, Clarification Gate,
# Withhold Gate, Sanitizer, Domain Isolation, Personalization ON/OFF, SHA-256 Delta Cache,
# 3-Action Feedback Adaptation, and Complexity-Based Multi-Agent Fan-Out + Admin Scores)
PYTHONPATH=pib-dag pib-dag/.venv/bin/pytest pib-dag/tests/ -v

# Run the Layer 2 Evaluation & Ablation Scorecard (generates pib-dag/data/latest_eval_report.json)
PYTHONPATH=pib-dag pib-dag/.venv/bin/python pib-dag/eval/evaluate.py
```

---

## 📂 Directory Structure

```text
pib-dag/
├── .env.example                 # Template for personal API keys (copy to .env locally)
├── .gitignore                   # Ignores .env, .venv, and local SQLite *.db files
├── Dockerfile                   # Container image for pib-dag-api
├── docker-compose.yml           # 3-service stack: pib-dag-api + Prometheus + Grafana
├── requirements.txt             # Python dependencies
├── README.md                    # Deployment & architecture documentation
├── app/
│   ├── main.py                  # FastAPI endpoints & SSE stream controller
│   ├── schemas.py               # Pydantic v2 domain contracts (extra="forbid")
│   ├── dag_engine.py            # Topological DAG runner, SQLite store & Prometheus registry
│   ├── nodes.py                 # The 7 DAG node implementations & verification gates
│   ├── vector_store.py          # Hybrid 256-dim Dense + BM25 SQLite Vector Store & sanitizer
│   ├── user_store.py            # User profiles, auto-location, progressive learning & 3-action feedback
│   ├── providers.py             # Gemini, Groq, OpenAI, Tavily, Wikipedia & Local Grounded adapters
│   └── static/
│       └── index.html           # Editorial Light / Dark UI Workbench, SVG Charts & Source Receipt Drawer
├── eval/
│   ├── gold_dataset.json        # 10-query benchmark dataset (including adversarial unanswerable traps)
│   └── evaluate.py              # 3-Variant Personalization Ablation + 4-Variant Architecture Scorecard generator
├── observability/
│   ├── prometheus.yml           # Prometheus scrape config
│   ├── alerts.yml               # Alertmanager SLA rules
│   └── grafana_dashboard.json   # Grafana dashboard specification
└── tests/
    └── test_dag_pipeline.py     # 13 automated unit & integration tests
```
