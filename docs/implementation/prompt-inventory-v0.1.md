# Repository-wide prompt inventory and extraction evidence

**Inspected base:** PR #48, OPEN at `0e2e812b861a1107d8503a0818f31aa0f7c6a157`,
with seven successful CI jobs. The migration branches from that exact implementation,
depends on #48, and does not merge or duplicate its implementation work.

Inventory covers all `src/pib` production/evaluation Python and `scripts` invocation
paths: ModelRequest construction, ModelPort generation, provider instruction submission,
string literals and concatenation, tool descriptions, role/system markers, resource
loaders and digest/evidence attribution. This includes prompts passed as model-input
data, rather than relying on PROMPT/INSTRUCTIONS names. Tests/fixtures and source
documents were classified separately. HOLDOUT contents were not inspected.

## Active instruction coverage

Paths below are relative to `src/pib`. Models are supplied through ModelPort/bootstrap
unless the table specifies the existing funded local research configuration. No model
selection/configuration changes accompany this migration.

| Component / invocation file | Purpose / previous storage | Existing identity/version | Assembly | Model / output schema | Before externalized? / migration and risk |
| --- | --- | --- | --- | --- | --- |
| `agents/intent_formation/agent.py`, `prompt_assets.py` | Formation role in `prompts/formation-v0.12.txt` | `formation-v0.12` | Role.rstrip + shared contract | Configured `PIB_MODEL` / FormationResponse, `semantic-v0.1.2` | Yes; preserve resources/composer, checksum validation added; whitespace/shared dependency risk |
| Same | Independent fidelity in `prompts/fidelity-v0.12.txt` | `fidelity-v0.12` | Same shared contract boundary | Configured ModelPort / FidelityReview, `semantic-v0.1.2` | Yes; same treatment |
| `core/semantic_contract/__init__.py` | Normative semantic projection and generated source/hash header | `intent-semantics-v0.1` | Header + projection | Shared by Formation/fidelity/grader / no separate call | Yes; existing loader/manifest/text untouched |
| `agents/knowledge_learning/agent.py` | Immediate learning in `prompts/learning-v0.8.txt` | `knowledge-learning-v0.8` | Static instructions; evidence/narratives in input | Configured ModelPort / LearningResponse, `knowledge-learning-response-v0.2` | Yes; shared checksum loader; no text/version changes |
| Same | Reflection in `prompts/reflection-v0.7.txt` | `knowledge-reflection-v0.7` | Static; time/evidence context in input | Same | Yes; same treatment |
| Same | Owner correction in `prompts/correction-v0.1.txt` | `knowledge-correction-v0.1` | Static; owner correction in input | Same | Yes; same treatment; authority preserved |
| `agents/research/agent.py` | Adaptive investigation; Python INSTRUCTIONS | `adaptive-research-v0.5` | Static role + methodology skill | Injected ModelPort; local funded path `gpt-4.1-2025-04-14` / ResearchDecision, `adaptive-research-actions-v0.1` | No; extract `agents/research/prompts/adaptive-research-v0.5.txt`; exact newline/skill boundary risk |
| Same | Independent factual fidelity; Python REVIEW_INSTRUCTIONS | `research-fidelity-v0.5` | Static | Independent injected review port; same local model / FidelityReview, `research-fidelity-v0.5` | No; extract `research-fidelity-v0.5.txt`; policy unchanged |
| `agents/research/skills/research-methodology.txt` | Trusted methodology skill | Existing research composition, manifest identity `research-methodology:v0.1` | Appended using existing separator | ResearchDecision call | Yes; retain content/name, add explicit revision/checksum |
| `adapters/model/presentation.py` / `application/presentation` | Render accepted Intent; Python RULES + render suffix | `intent-presentation-renderer-v0.1:<configuration>` | Full static role; candidate/revision data in input | Injected configured port / PresentationCandidate, `intent-presentation-v0.1` | No; full exact resource `application/presentation/prompts/renderer-v0.1.txt`; leading/intermediate newlines retained |
| Same | Independent presentation fidelity; Python RULES + fidelity suffix | `intent-presentation-fidelity-v0.1:<configuration>` | Full static role | Injected configured port / PresentationFidelityReview, `intent-presentation-v0.1` | No; full `fidelity-v0.1.txt`; RULES retained as `rules-v0.1.txt` and export; prefix equivalence tested |
| `adapters/model/local_knowledge_privacy.py` | Local excerpt/narrative privacy admission; Python INSTRUCTIONS | `local-knowledge-privacy-v0.2` | Static; mode/text in input | Injected configured port / PrivacyDecision, `local-knowledge-privacy-decision-v0.1` | No; `adapters/model/prompts/local-knowledge-privacy-v0.2.txt`; minimization/deny rules unchanged |
| `evaluation/graders/semantic.py` | Ten independent criterion graders; `graders/grader-v0.5.txt` | `grader-v0.5` | Role + shared contract; rubric/source/criterion in input | Configured evaluator ModelPort / GraderResponse, `grader-response-v0.2` | Yes; preserve exact composer, add checksum loader; existing grader hash unchanged |
| `evaluation/models.py::rubric_text` | Grader rubric + guidance; checkout-relative frozen `.md` sources | Rubric v0.1 + guidance v0.4/v0.5, current grader v0.5 | Remove example section 19, concatenate summary and guidance | Grader input field, same model/schema | Partial; package exact `evaluation/graders/rubric-guidance-v0.5.txt`; frozen originals unchanged, projection equivalence tested |
| `tools/public_research.py::catalog` | Search and inspection instructions in description literals | `public-research-v0.1`; resource identities `public_search`, `inspect_source` | Static catalog values with unchanged input schemas | Research model input / ResearchDecision | No; extract two `tools/prompts/*-v0.1.txt`; no final newline added |
| `bootstrap/research_execution.py` | Retrieve evidence, record finding, finish catalog guidance in literals | Existing research v0.5; resource identities `retrieve_evidence`, `record_finding`, `finish` | Static descriptions + runtime catalog/schema | Research model input / ResearchDecision | No; three `agents/research/prompts/*-v0.5.txt`; exact input catalog values preserved |

## Retained historical resources

Every existing historical text is unchanged and registered for exact raw-resource loading:

- Formation/fidelity: v0.1, v0.2, v0.3, v0.4, v0.5, v0.6, v0.12, two roles each.
- Knowledge learning: v0.1–v0.8; reflection: v0.1–v0.7; correction: v0.1.
- Graders: v0.1, v0.2.1, v0.2.2, v0.3, v0.3.1, v0.3.2, v0.4, v0.5.

There are **51 manifest-registered text resources in eight component packages**, including
historical revisions, the skill and rubric projection, plus the existing independently
validated shared semantic projection. **12 new text resources** extract embedded
instructions/catalog guidance or package the existing rubric projection. Historical
composition requires the original deployment's dependency pins; raw-resource availability
is not a promise that a current worker supports every historical semantic/Agent schema.

## Preserved fingerprints and regression evidence

The independent [pre-extraction snapshot](../../tests/fixtures/prompt-management-baseline.json)
was captured from Python constant values and existing assembled loaders at the pinned
base **before** replacing them. It contains full SHA256 values for all newly extracted
bodies, catalog strings and active composed instruction texts, including significant
whitespace. Component manifests cover all raw historical/current resources. Existing
semantic source/fragment hashes and grader prompt identity hashes are unchanged.

| Active assembled instructions | SHA256 (prefix; full value in frozen snapshot) |
| --- | --- |
| Research + methodology | `8496dd4948e038cd` |
| Research review | `a3d0646f2b8cf79a` |
| Presentation render | `2133f0ec0e9a779d` |
| Presentation review | `abe36b6e8647aca8` |
| Privacy | `9006e4790792fcfa` |
| Formation | `7131d40ad6b4f6ac` |
| Formation fidelity | `ae915abfe711ac29` |
| Grader | `20f5723e9d802676` |
| Rubric/guidance in input | `5f092b043ac674e9` |

Focused tests cover those golden hashes; exact unchanged knowledge request versions,
schema/token settings; research skill composition and untrusted-input separation;
every historical resource/manifest; missing/unsupported/tampered resource rejection;
unchanged ModelRequest serialization/schema; exact execution hash attribution; frozen
rubric projection; installed-wheel loading outside the checkout; sdist inclusion;
provider submission/metadata; and actual PostgreSQL replay from pre-migration attribution
through a new repository instance without another model call.

## Intentionally distinct / excluded material

- Natural-language user turns, evidence, source observations, canonical snapshots,
  narratives, privacy candidates, review findings and runtime JSON are invocation data.
  They retain their existing boundaries and are never saved as prompt files.
- UI labels/status/fallback copy, technical tool errors, consent text and the synthetic
  `role="system"` evidence label (`Learning event references only`) are product/control
  text, not model instruction roles. They remain unchanged.
- Pydantic action vocabularies, Field constraints and structured output JSON schemas
  stay coupled to their contract definitions; they are not prose prompt resources.
- `scripts` use the production loaders or supply fixtures/scenarios and model settings;
  no additional embedded model instruction bodies were found. Adversarial strings in
  smoke fixtures remain untrusted input, not trusted prompts. Historical frozen gate
  scripts and evaluation artifacts are unchanged.
- Full frozen rubric/source guidance documents remain human review sources; only the
  already-selected exact general projection enters the packaged grader input. Corpus,
  HOLDOUT, labels, frozen plans, result schemas and old evidence are unchanged. Evaluator
  commands that need corpus/results/repository provenance still require those explicit
  external artifacts; packaged prompt loading does not promise a self-contained corpus.
- `adapters/openai/model.py` transports caller instructions without adding prose. Other
  adapters/budget wrappers do not create semantic instructions. Their model/cost/retry
  configuration and existing request fingerprint calculations are unchanged.

No semantic behavior was intentionally changed, no semantic-quality improvement is
claimed, and **zero paid model/search calls** are authorized or performed for this work.
See [the convention](../architecture/prompt-management-v0.1.md) and the
[milestone progress register](first-briefing-delivery-plan-and-progress-v1.md) for final
test/CI evidence and the PR dependency. Research quality, Codex's subsequent real OTP/Gmail
normal-browser end-to-end testing, and the user's manual acceptance remain separate work.


## Research quality candidates ? 2026-10-09

The production default inventory above remains v0.5. Explicit experimental research
and reviewer revisions v0.6/v0.7 and methodology v0.2 are now packaged and registered
alongside every historical entry. Research-local retrieve/record/finish descriptions
are pinned per bundle. No new prompt-bearing component or unexternalized production
instruction was introduced. The semantic changes, exact assembled fingerprints,
model/schema attribution and failed promotion gate are in the
[quality increment](research-quality-increment-v0.1.md). These candidates are separate
from the byte-preserving migration; no original prompt or evaluation artifact changed.
