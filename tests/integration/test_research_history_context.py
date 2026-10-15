"""Historical context remains authorized context across edits, rights and evidence boundaries."""

import pytest

from pib.application.models import ProductError
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.runtime.policy import fail
from tests.integration.test_final_briefs import prepared
from tests.integration.test_integrated_research_storage import program
from tests.integration.test_research_storage import DSN, RetentionPolicy, run

pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")


class Rights:
    denied = False

    def ready(self):
        return not self.denied

    async def revalidate_brief(self, brief):
        if self.denied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_RIGHTS_REVOKED")

    async def revalidate_evidence(self, principal, run_ref):
        if self.denied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SOURCE_RIGHTS_REVOKED")


def test_historical_brief_context_retains_owner_time_attribution_and_revocation():
    async def exercise():
        values, sessions, intent, completion, composition, final = await prepared()
        db, owner, tracking, orchestrator, record, admission, _, source, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        rights, policy = Rights(), RetentionPolicy()
        briefs = BriefApplicationService(tracking, final, policy, rights)
        research = ResearchApplicationService(
            tracking=tracking,
            canonical=None,
            sessions=sessions,
            orchestrator=orchestrator,
            authorization=policy,
            rights=rights,
            program=program(),
            versions=record.start.versions,
            briefs=briefs,
        )
        history = ResearchHistory(research, sessions)
        refs = await history.select(owner, record.id, "current-run")
        context = await history.assemble(owner, record.id, refs)
        assert len(context) == 1 and context[0].authority == "HISTORICAL_CONTEXT_ONLY"
        assert context[0].source_attribution[0].source_url == source.source_url
        assert context[0].observation_times == (source.retrieved_at,)
        assert context[0].brief_refs and context[0].findings
        # Edit admission revokes current research use, while immutable owner-scoped
        # final briefs remain available as attributed history under Cluster 1 policy.
        from pib.application.models import ChangeCommand

        await tracking.change(
            owner,
            ChangeCommand(
                tracking_id=record.id,
                expected_token=record.edit_token,
                message_fingerprint="synthetic-history-edit",
                record=orchestrator.change_record(record, "Edited need"),
            ),
        )
        assert len(await history.assemble(owner, record.id, refs)) == 1
        foreign = Principal(user_id=owner.user_id, tenant_id="foreign")
        assert await history.select(foreign, record.id, "current-run") == ()
        with pytest.raises(ProductError):
            await history.assemble(foreign, record.id, refs)
        rights.denied = True
        assert await history.assemble(owner, record.id, refs) == ()

    run(exercise())
