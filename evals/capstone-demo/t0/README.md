# Issue #194 T0 eligible subset — HOLD

The fixed target is 18 records. This release admits **11** (6 Python, 5 AI, 0
cricket); **7 are BLOCKED**. It is not the completed three-area baseline.
The [ingestion manifest](ingestion-manifest.json) accounts for every selection,
exact acquired/derived hashes, real capture times, rights and limitations.
[Retrieval observations](retrieval-preflight.json) are engineering diagnostics,
excluded from runtime images and model context.

Immutable release identity:
`5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4`.
The release JSON file SHA-256 is
`1e0dbde9243004a1c8ab54a0f6bfc9a25c9c2734baddbd3222951eef969eca8b`.
These differ because release identity hashes the existing canonical JSON encoding.
The Cedar fixture remains in its existing parent library with its original digest.

Eligibility cutoff is **2025-12-31 23:59:59 UTC**. Physical captures are in November
2026, never backdated. Git source dates mean pinned file revision timestamps,
not first publication; arXiv dates mean version submission times. Original HTTP
payloads and Cricsheet archives remain in private curation storage. Small licensed
source files and the papers' article HTML components are retained in `originals/`
for offline extraction reproduction, with licences in `notices/`. Only `assets/`
and the exact pinned release JSON enter the serving image. Captured article
components omit arXiv site chrome; the manifest distinguishes their hash from
the full acquired HTTP payload hash.

From a Python 3.11 developer checkout:

```powershell
python scripts/pib_snapshot.py --help
python -m scripts.verify_snapshot_t0
python -m scripts.verify_snapshot_t0 --rebuild local-dev-private/t0-reproduced-new
python scripts/pib_snapshot.py --root evals/capstone-demo/t0 validate --release 5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4
```

`--rebuild` requires a new output directory and delegates each `create`, then
`freeze --ids <all eleven versions>`, to the existing CLI. It never activates
source policy. `--captured-originals local-dev-private/t0-curation/raw` additionally
verifies complete private original payloads and blocked cricket archive hashes.

In a **separate new developer checkout/installation**, the setup choice is
`python dev.py up --demo --demo-snapshot-library t0-v1`. Default setup remains
`pilot-v1`. Retained bundle changes are refused. Ordinary users log in, choose
Snapshot Library, enter an intent and Research; no topic/T0 selector or source
permission steps exist. Model keys and paid calls retain their separate controls.
This partial subset is available for engineering review; the full #194 acceptance
and merge recommendation remain HOLD.
