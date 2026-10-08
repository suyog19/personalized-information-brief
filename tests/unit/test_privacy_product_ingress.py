"""Technical pattern guards reject known secrets before product admission."""

import pytest

from pib.application.models import ProductError
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.durable_runtime import deployed_versions
from pib.identity.models import Principal


def test_known_secret_is_not_admitted_as_a_product_command():
    orchestrator = ApplicationOrchestrator(None, deployed_versions("mock", "mock"))
    with pytest.raises(ProductError, match="INVALID_REQUEST"):
        orchestrator.create_record(
            Principal(user_id="synthetic"), "password=synthetic-secret-value"
        )
