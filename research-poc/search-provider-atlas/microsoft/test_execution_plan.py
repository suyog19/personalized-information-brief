"""Network-denied proposal integrity and paid fallback rejection."""

from __future__ import annotations

import copy
import json
import unittest

from contracts import check_references
from controls import digest, encode
from execution_plan import ROOT, blockers, load_plan, validate_plan
from jsonschema import Draft7Validator
from test_offline import denied_network


class ExecutionPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.guard = denied_network()
        self.guard.__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)
        self.plan = copy.deepcopy(load_plan())

    def test_frozen_plan_is_blocked_with_exact_request_count(self) -> None:
        self.assertEqual(self.plan["maxHttpRequests"], 34)
        self.assertIn("subscriptionId not bound", blockers(self.plan))
        self.assertIn("liveExecutionApproved", blockers(self.plan))

    def test_setup_and_retrieval_match_captured_stable_contract_structure(self) -> None:
        source = json.loads((ROOT / "contracts/execution-search-2026-04-01.json").read_text())
        self.assertEqual(
            digest(encode(source)), (ROOT / "execution-contract.sha256").read_text().strip()
        )
        check_references(source, source["definitions"])
        # Swagger's extensible x-ms-enum lists scalar values, while official
        # collection fields use Collection(Edm.Single). Adapt only that reviewed
        # spelling in the validation copy; never alter captured source bytes.
        source = copy.deepcopy(source)
        data_type = next(
            definition
            for definition in source["definitions"].values()
            if "Edm.Single" in definition.get("enum", [])
        )
        self.assertTrue(data_type["x-ms-enum"]["modelAsString"])
        data_type["enum"].append("Collection(Edm.Single)")
        definitions = {
            "create-index": "SearchIndex",
            "upload-six": "IndexBatch",
            "create-source": "SearchIndexKnowledgeSource",
            "create-kb": "KnowledgeBase",
            "retrieve-one": "KnowledgeBaseRetrievalRequest",
            "retrieve-two": "KnowledgeBaseRetrievalRequest",
        }
        for operation in self.plan["operations"]:
            if operation["id"] in definitions:
                schema = {
                    "$ref": "#/definitions/" + definitions[operation["id"]],
                    "definitions": source["definitions"],
                }
                Draft7Validator(schema).validate(operation["body"])

    def test_claimed_readiness_cannot_enable_dispatch(self) -> None:
        self.plan["readiness"] = dict.fromkeys(self.plan["readiness"], True)
        self.plan["subscriptionId"] = "11111111-1111-1111-1111-111111111111"
        self.plan["tenantId"] = "22222222-2222-2222-2222-222222222222"
        self.assertEqual(len(blockers(self.plan)), 1)

    def test_paid_tier_or_plan_is_rejected_even_with_updated_body_hash(self) -> None:
        for change in ("sku", "premium"):
            plan = copy.deepcopy(self.plan)
            operation = next(o for o in plan["operations"] if o["id"] == "create-service")
            if change == "sku":
                operation["body"]["sku"]["name"] = "basic"
            else:
                operation["body"]["properties"]["knowledgeRetrieval"] = "standard"
            operation["bodySha256"] = digest(encode(operation["body"]))
            with self.assertRaises(ValueError):
                validate_plan(plan)

    def test_scope_retry_fingerprint_and_guarantee_changes_fail_closed(self) -> None:
        for change in ("scope", "retry", "hash", "guarantee", "model"):
            plan = copy.deepcopy(self.plan)
            if change == "scope":
                plan["operations"][0]["urlTemplate"] = "https://graph.microsoft.com/v1.0/me"
            elif change == "retry":
                plan["operations"][0]["maxAttempts"] = 2
                plan["maxHttpRequests"] += 1
            elif change == "hash":
                plan["operations"][0]["body"]["location"] = "eastus2"
            elif change == "guarantee":
                plan["guaranteedDeletionSeconds"] = 60
            else:
                plan["modelCalls"] = 1
            with self.assertRaises(ValueError):
                validate_plan(plan)


if __name__ == "__main__":
    unittest.main()
