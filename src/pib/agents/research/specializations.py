"""Research domain content and compatibility adapter for the shared skill catalog."""

from pathlib import Path

from pib.specialization.catalog import (
    MAX_CATALOG_SIZE as MAX_CATALOG_SIZE,
)
from pib.specialization.catalog import (
    MAX_SPECIALIZATIONS as MAX_SPECIALIZATIONS,
)
from pib.specialization.catalog import (
    Responsibility,
    TaskScope,
)
from pib.specialization.catalog import (
    SkillApproval as SkillApproval,
)
from pib.specialization.catalog import (
    SkillCatalogSnapshot as SkillCatalogSnapshot,
)
from pib.specialization.catalog import (
    SkillControlState as SkillControlState,
)
from pib.specialization.catalog import (
    SkillRef as SkillRef,
)
from pib.specialization.catalog import (
    SpecializationCatalog as SharedSpecializationCatalog,
)
from pib.specialization.catalog import (
    TrustedSpecialization as TrustedSpecialization,
)
from pib.specialization.catalog import (
    selection_guidance as selection_guidance,
)
from pib.specialization.catalog import (
    validate_selection as validate_selection,
)


class SpecializationCatalog(SharedSpecializationCatalog):
    """Existing Research callers default only to the Research investigation scope."""

    def snapshot(
        self,
        authorized_skill_ids: tuple[str, ...],
        *,
        responsibility: Responsibility = "understand-world",
        task_scope: TaskScope = "investigation",
    ) -> SkillCatalogSnapshot:
        return super().snapshot(
            authorized_skill_ids, responsibility=responsibility, task_scope=task_scope
        )


AI_ML_RESEARCH = TrustedSpecialization(
    domain_id="ai-ml",
    responsibility="understand-world",
    task_scope=("investigation", "synthesis"),
    governance_status="approved",
    skill_id="ai-ml-research",
    version="v0.2",
    applicability=(
        "Research about AI/ML papers, models, datasets, benchmarks or experimental findings, "
        "including comparisons and disputed scientific conclusions."
    ),
    provenance_ref="repository:specialization-v0.2:ai-ml-research",
    compatible_with=("cricket-news",),
    instructions=(
        "Discover original papers, proceedings, official dataset/model documentation and "
        "authoritative correction notices within admitted sources. Inspect methods and results, "
        "not only abstracts or press summaries. Distinguish preprints from peer-reviewed versions; "
        "inspect publication dates, versions, retractions and corrections. Compare benchmark "
        "versions, dataset splits, contamination risks, metrics and units, experimental settings, "
        "compute budgets and evaluated populations before treating reported scores as comparable. "
        "Inspect baselines, uncertainty and reproducibility details such as released code, data "
        "and evaluation protocols; absence of available artifacts limits reproducibility claims. "
        "A benchmark advantage in one setting does not establish general superiority or causal "
        "claims. Investigate conflicting conclusions through original methods and follow-up "
        "evidence; scope differences can explain apparent disagreement. Prefer a correction or "
        "stronger applicable experiment only with inspected justification, retaining superseded "
        "claims and provenance. Preserve genuine unresolved disagreement and material limitations "
        "for sufficiency review. Syndicated paper summaries are one origin, "
        "not independent replication."
    ),
)

CRICKET_NEWS = TrustedSpecialization(
    domain_id="cricket",
    responsibility="understand-world",
    task_scope=("investigation", "synthesis"),
    governance_status="approved",
    skill_id="cricket-news",
    version="v0.2",
    applicability=(
        "Cricket match news, schedules, scores, results or player reporting, including temporal "
        "updates and reconciliation of conflicting match accounts."
    ),
    provenance_ref="repository:specialization-v0.2:cricket-news",
    compatible_with=("ai-ml-research",),
    instructions=(
        "Identify format, tournament, season, teams, venue and match date with timezone before "
        "joining reports; similar team names and repeated fixtures are not identical matches. "
        "Distinguish scheduled, live, interrupted, abandoned and completed states. Seek official "
        "scorecards and competition notices within authorized sources, inspecting innings, player "
        "identity, score units and match status. Secondary reporting may add context but does not "
        "replace an inspected scorecard for exact results. Check report/update times and "
        "revised targets, corrected scores and late results; a live innings score and final "
        "result can both be accurate at their respective times. Preserve prior accounts with "
        "timestamps when a later correction supersedes them. Do not infer a winner from a "
        "scheduled, interrupted or incomplete state. Inspect original notices to reconcile "
        "conflicting results; authority alone does not erase a material unexplained discrepancy. "
        "Group syndicated wire stories by common origin. Preserve unresolved identity, temporal "
        "or contextual disagreement and qualify output rather than manufacturing a final result."
    ),
)


def default_specialization_catalog(
    control_path: Path | None = None, *, initialize_controls: bool = False
) -> SpecializationCatalog:
    """Development trusted configuration with scripted independent-review evidence only."""
    catalog = SpecializationCatalog()
    for definition in (AI_ML_RESEARCH, CRICKET_NEWS):
        catalog.register(
            definition,
            SkillApproval(
                reference=definition.reference,
                approved_by="platform-code-review:development-only-specialization-v0.2",
                independent_evaluation_refs=(
                    "tests/unit/test_research_specializations.py",
                    "docs/implementation/cluster7-specialization-behaviors-v0.1.md",
                    "docs/architecture/specialization-v0.2.md",
                    "docs/implementation/cluster7-res-module-independent-review-v0.1.md",
                    "docs/implementation/cluster7-specialization-v0.2-independent-review.md",
                ),
            ),
        )
        catalog.activate(definition.reference)
    if control_path is not None:
        catalog.configure_control_path(control_path, initialize=initialize_controls)
    elif initialize_controls:
        raise ValueError("control path is required for initialization")
    return catalog
