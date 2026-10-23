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
from pib.specialization.domains import (
    AI_ML_RESEARCH as AI_ML_RESEARCH,
)
from pib.specialization.domains import (
    CRICKET_NEWS as CRICKET_NEWS,
)
from pib.specialization.domains import (
    register_domain_skills,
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


def default_specialization_catalog(
    control_path: Path | None = None, *, initialize_controls: bool = False
) -> SpecializationCatalog:
    """Research compatibility factory over the single shared trusted domain registry."""
    catalog = SpecializationCatalog()
    register_domain_skills(catalog)
    if control_path is not None:
        catalog.configure_control_path(control_path, initialize=initialize_controls)
    elif initialize_controls:
        raise ValueError("control path is required for initialization")
    return catalog
