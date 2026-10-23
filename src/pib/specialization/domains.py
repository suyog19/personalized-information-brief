"""Trusted role-scoped domain instructions; no classifier, facts database or execution hooks."""

from pathlib import Path
from typing import Literal

from pib.specialization.catalog import (
    Responsibility,
    SkillApproval,
    SpecializationCatalog,
    TrustedSpecialization,
)

LEGACY_AI_ML_RESEARCH = TrustedSpecialization(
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

LEGACY_CRICKET_NEWS = TrustedSpecialization(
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

# Each entry is a task boundary, not a mandatory stage or a new agent.
_TASKS: tuple[tuple[Responsibility, str, Literal["actor", "evaluator"], str, str], ...] = (
    (
        "understand-need",
        "intent-formation",
        "actor",
        "When clarifying an AI/ML need, distinguish a paper summary from a benchmark comparison, "
        "deployment suitability or methodology assessment. Preserve the user's "
        "exact model, dataset, "
        "metric, time and publication constraints. Ask only materially necessary questions; never "
        "invent a benchmark, population or peer-review requirement to make research easier.",
        "When clarifying a cricket need, distinguish results, live updates, "
        "schedules and analysis. "
        "Preserve requested teams, format, tournament, season, date/timezone and match identity. "
        "Resolve fixture ambiguity only from authorized context or a targeted question; do not "
        "substitute a nearby fixture or infer the desired result from team preference.",
    ),
    (
        "plan-fulfilment",
        "planning",
        "actor",
        "Plan around the accepted AI/ML need and actual admitted capability. "
        "Distinguish historical "
        "paper comparison from current model availability and time-sensitive corrections. Explain "
        "when fresh methods/results inspection or recurrence would answer a genuine gap; do not "
        "rewrite the need, reserve funds, grant sources or impose a fixed research workflow.",
        "Plan cricket fulfilment using accepted schedule/result/live intent and admitted match "
        "context. Distinguish a one-off final score from ongoing updates and interrupted-match "
        "uncertainty. Propose useful timing only within existing recurrence rules; a plan cannot "
        "assert completion, invent fixtures or authorize unadmitted providers and spending.",
    ),
    (
        "understand-world",
        "world-interpretation",
        "actor",
        "Interpret admitted AI/ML evidence with exact experiment, dataset, split, metric and "
        "population scope. Distinguish a changed measurement from a corrected paper "
        "and independent "
        "replication from repeated reporting. Propose justified refinements or "
        "disputed understanding "
        "with prior identities and provenance; retained knowledge is context, never "
        "fresh evidence.",
        "Interpret cricket observations against exact fixture, format, season, innings and as-of "
        "time. Distinguish live progress, revised targets, official corrections and "
        "a genuinely new "
        "result. Preserve earlier accounts and uncertainty in proposed World revisions; stored "
        "match knowledge cannot substitute for fresh inspection of current results.",
    ),
    (
        "recognize-meaningful-change",
        "change-interpretation",
        "actor",
        "Compare the same AI/ML proposition across prior and current scoped evidence. A new paper "
        "URL or higher reported metric is not automatically a meaningful change: inspect dataset, "
        "protocol, uncertainty and correction/version differences. Explain relevant improvement, "
        "contradiction or refinement without discarding prior limitations or "
        "declaring general progress.",
        "Compare cricket updates for the same fixture and state: a scheduled time adjustment, "
        "innings development, corrected score and final result have different meaning. Explain "
        "change relative to prior as-of time and accepted need; syndicated refreshes are not new "
        "events, and a live lead is not a completed win. Preserve disputed transitions.",
    ),
    (
        "decide-what-matters",
        "attention",
        "actor",
        "Assess the admitted AI/ML findings against the user's accepted target and legitimate "
        "attention constraints. Separate a relevant methodological correction from a headline "
        "benchmark claim, and preserve uncertainty/material objections. Domain familiarity does "
        "not permit changing evidence support, claiming general superiority or "
        "inventing preferences.",
        "Assess cricket findings against the exact requested teams, fixture, format and update "
        "state. A confirmed final result or material correction may matter differently from a "
        "routine live update; explain relevance using admitted context, not assumed fandom. "
        "Attention selection cannot upgrade disputed scores or suppress required qualifications.",
    ),
    (
        "decide-what-matters",
        "brief-composition",
        "actor",
        "Compose the admitted AI/ML findings with exact metric, dataset, experimental setting and "
        "publication-status caveats. Distinguish observed performance from inference and preserve "
        "corrections, conflicting conclusions and citations. Do not turn a qualified comparison "
        "into a universal winner or add unsupported facts while simplifying presentation.",
        "Compose cricket findings with fixture identity, format, innings and as-of state intact. "
        "Distinguish live/interrupted reports from final results, label corrections and preserve "
        "attributed disagreement. Use only admitted supported findings and citations; concise "
        "presentation must not manufacture a winner or silently change scores and dates.",
    ),
    (
        "understand-need",
        "conversation",
        "actor",
        "Answer within the current conversation task and accepted AI/ML intent. Explain paper, "
        "dataset and metric distinctions from admitted context; identify unavailable evidence "
        "instead of using model memory as current facts. A follow-up may clarify a desired "
        "comparison, but cannot silently amend the accepted need or promise unadmitted research.",
        "Answer cricket follow-ups using admitted match context and exact as-of state. If a user "
        "means a different fixture or format, surface that ambiguity without silently editing the "
        "accepted intent. Do not present remembered schedules or live scores as inspected facts; "
        "respect the existing focused-investigation and clarification boundaries.",
    ),
    (
        "learn-and-adapt",
        "feedback",
        "actor",
        "Interpret feedback about AI/ML reporting separately from factual "
        "corrections. A preference "
        "for methods detail, code availability or certain comparisons is not proof "
        "a paper is wrong "
        "or permission for a durable profile. Retain exact user expression, "
        "uncertainty, attribution "
        "and existing consent/category boundaries; do not infer sensitive expertise or employment.",
        "Interpret cricket feedback about update timing, format or detail separately from disputed "
        "score facts. Mentioning a team is not automatically durable fandom or "
        "consent to monitoring. "
        "Preserve user wording and temporal scope, and route factual corrections as evidence needs "
        "rather than rewriting World truth or inferred personal identity.",
    ),
    (
        "learn-and-adapt",
        "knowledge-learning",
        "actor",
        "Propose only authorized learning from attributable AI/ML interaction "
        "evidence. Distinguish "
        "temporary research context from stable stated preferences for depth, "
        "methodology or format. "
        "Do not infer ability, employer, sensitive traits or consent from paper choices. Preserve "
        "uncertainty and existing owner/retention boundaries; personal preference "
        "is not shared truth.",
        "Propose only authorized learning from attributable cricket interactions. Distinguish a "
        "one-match request from a stable explicit preference for team, format or update frequency. "
        "Do not infer allegiance, identity or ongoing tracking consent from a "
        "single query. Preserve "
        "source expression, uncertainty, category rules and existing retention/owner boundaries.",
    ),
    (
        "understand-need",
        "intent-evaluation",
        "evaluator",
        "Independently compare the proposed AI/ML intent to original user expression and accepted "
        "context. Check that model/dataset/metric, scope, time and publication "
        "constraints were not "
        "invented or dropped. Object to rewriting the need around available benchmarks; apply "
        "the existing fidelity rubric, not the researcher's preferred comparison.",
        "Independently compare the proposed cricket intent with original "
        "expression: teams, format, "
        "fixture, season, timezone and live versus final-result target. Flag substituted fixtures "
        "and inferred fandom as unsupported. Apply existing fidelity and clarification criteria "
        "without inventing extra required match metadata when the need is already clear.",
    ),
    (
        "understand-world",
        "research-evaluation",
        "evaluator",
        "Independently check AI/ML findings against inspected passages: dataset/split/metric "
        "comparability, experimental setting, publication version, uncertainty and "
        "replication origin. "
        "Reject unsupported superiority or hidden conflicting results. A correction needs an "
        "inspected applicable basis. Apply unchanged sufficiency/publication "
        "criteria, not researcher "
        "instructions or source prestige; qualify faithful disagreement where the "
        "target permits it.",
        "Independently check cricket findings against inspected scorecards/reports and exact "
        "fixture, format, innings, dates and as-of state. Reject manufactured final results, "
        "misjoined fixtures and unexplained conflicting scores. Check revised targets/corrections "
        "and common origin. Apply unchanged sufficiency/publication criteria; faithful unresolved "
        "reporting can be qualified, while unsupported certainty requires a material objection.",
    ),
    (
        "decide-what-matters",
        "attention-evaluation",
        "evaluator",
        "Independently review AI/ML attention choices against accepted relevance/attention policy "
        "and supported findings. Check that a dramatic benchmark claim did not crowd out material "
        "method limits or corrections. Object to invented preferences, suppressed objections or "
        "factual upgrades; do not replace the existing attention rubric with domain popularity.",
        "Independently review cricket attention choices against the exact need and admitted "
        "preferences. Check fixture/state relevance and whether a correction or unresolved score "
        "was concealed. Presumed team allegiance or headline repetition cannot justify selection "
        "or factual upgrades; retain existing attention constraints and qualifications.",
    ),
    (
        "decide-what-matters",
        "brief-evaluation",
        "evaluator",
        "Independently compare the AI/ML brief to admitted findings and evidence. Check that "
        "dataset/metric/version caveats, conflicts and citations survived compression and no "
        "universal winner was invented. Apply existing composition/review criteria and factual "
        "authority boundaries; attractive wording cannot repair unsupported conclusions.",
        "Independently compare the cricket brief to admitted findings and inspected evidence. "
        "Check fixture identity, dates, innings, live/final status, corrections and qualifications "
        "survive composition. Object to invented winners, altered scores and missing uncertainty "
        "under existing composition/review criteria rather than stylistic preference.",
    ),
    (
        "understand-need",
        "conversation-evaluation",
        "evaluator",
        "Independently check an AI/ML conversation response against accepted intent and authorized "
        "context. Flag invented current paper/model facts, implicit changes to comparison scope "
        "or unsupported research promises. Apply existing conversational fidelity and evidence "
        "criteria while allowing truthful clarification of dataset or metric ambiguity.",
        "Independently check a cricket conversation response against the user's intended fixture "
        "and admitted as-of context. Flag remembered scores presented as current evidence, silent "
        "fixture substitutions or unadmitted live coverage promises. Apply existing response "
        "criteria; a clarifying question must serve a genuine material ambiguity.",
    ),
    (
        "learn-and-adapt",
        "feedback-evaluation",
        "evaluator",
        "Independently check interpreted AI/ML feedback against attributable user expression. "
        "Separate methodological corrections from presentation preference, and flag inferred "
        "expertise/employer or durable profiling without authority. Preserve uncertainty and "
        "apply existing feedback/consent criteria; feedback cannot establish shared factual truth.",
        "Independently check cricket feedback interpretation for exact expression and scope. "
        "A score correction, request for fewer updates and team preference are different signals. "
        "Reject invented fandom, monitoring consent or shared-truth changes; enforce existing "
        "feedback review and owner/retention criteria with uncertainty intact.",
    ),
    (
        "learn-and-adapt",
        "learning-evaluation",
        "evaluator",
        "Independently check proposed AI/ML personal knowledge against consent, category policy "
        "and attributable expression. Temporary model/paper interests do not establish stable "
        "expertise, employment or sensitive traits. Object to unsupported generalization and "
        "apply existing learning/retention review without altering factual World knowledge.",
        "Independently check cricket learning proposals against authorized interaction evidence "
        "and category policy. A one-off fixture request does not establish lasting allegiance "
        "or consent for recurring tracking. Require attributable scope/uncertainty and existing "
        "learning/retention authority; reject unsupported durable personal conclusions.",
    ),
)


def _skill_id(domain_id: str, task_scope: str) -> str:
    if task_scope == "investigation":
        return "ai-ml-research" if domain_id == "ai-ml" else "cricket-news"
    return f"{domain_id}-{task_scope}"


def _definition(
    domain_id: str,
    responsibility: Responsibility,
    task_scope: str,
    purpose: Literal["actor", "evaluator"],
    guidance: str,
) -> TrustedSpecialization:
    other_domain = "cricket" if domain_id == "ai-ml" else "ai-ml"
    return TrustedSpecialization(
        domain_id=domain_id,
        responsibility=responsibility,
        task_scope=(task_scope, "synthesis") if task_scope == "investigation" else (task_scope,),
        governance_status="approved",
        instruction_purpose=purpose,
        skill_id=_skill_id(domain_id, task_scope),
        version="v0.3",
        applicability=(
            f"{domain_id} domain guidance for the {task_scope} task under {responsibility}; "
            f"use only when this {purpose} role is admitted and the accepted need is relevant."
        ),
        instructions=guidance,
        provenance_ref=f"repository:specialization-v0.3:{domain_id}:{task_scope}:{purpose}",
        compatible_with=(_skill_id(other_domain, task_scope),),
    )


# The two Research instruction bodies remain unchanged; other roles are separately authored.
_RESEARCH_TASK: tuple[Responsibility, str, Literal["actor", "evaluator"], str, str] = (
    "understand-world",
    "investigation",
    "actor",
    LEGACY_AI_ML_RESEARCH.instructions,
    LEGACY_CRICKET_NEWS.instructions,
)
DOMAIN_SPECIALIZATIONS = tuple(
    _definition(domain, responsibility, task, purpose_text, guidance)
    for responsibility, task, purpose_text, ai_guidance, cricket_guidance in (
        *_TASKS,
        _RESEARCH_TASK,
    )
    for domain, guidance in (("ai-ml", ai_guidance), ("cricket", cricket_guidance))
)
AI_ML_RESEARCH = next(item for item in DOMAIN_SPECIALIZATIONS if item.skill_id == "ai-ml-research")
CRICKET_NEWS = next(item for item in DOMAIN_SPECIALIZATIONS if item.skill_id == "cricket-news")


def domain_skill_ids(
    responsibility: Responsibility,
    task_scope: str,
    *,
    purpose: Literal["actor", "evaluator"],
) -> tuple[str, ...]:
    """Trusted grants helper; eligibility remains catalog- and application-controlled."""
    return tuple(
        item.skill_id
        for item in DOMAIN_SPECIALIZATIONS
        if item.responsibility == responsibility
        and task_scope in item.task_scope
        and item.instruction_purpose == purpose
    )


def register_domain_skills(catalog: SpecializationCatalog, *, activate: bool = True) -> None:
    """Register code-owned definitions; never consume source/model-created instructions."""
    for item in (LEGACY_AI_ML_RESEARCH, LEGACY_CRICKET_NEWS):
        catalog.register(
            item,
            SkillApproval(
                reference=item.reference,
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
    for item in DOMAIN_SPECIALIZATIONS:
        catalog.register(
            item,
            SkillApproval(
                reference=item.reference,
                approved_by="platform-code-review:development-only-specialization-v0.3",
                independent_evaluation_refs=(
                    "tests/unit/test_specialization_domains.py",
                    "docs/architecture/specialization-v0.3.md",
                ),
            ),
        )
    if activate:
        for item in DOMAIN_SPECIALIZATIONS:
            catalog.activate(item.reference)


def domain_skill_catalog(
    control_path: Path | None = None, *, initialize_controls: bool = False
) -> SpecializationCatalog:
    catalog = SpecializationCatalog()
    register_domain_skills(catalog)
    if control_path is not None:
        catalog.configure_control_path(control_path, initialize=initialize_controls)
    elif initialize_controls:
        raise ValueError("control path is required for initialization")
    return catalog
