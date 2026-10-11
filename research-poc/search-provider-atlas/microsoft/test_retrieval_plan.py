"""Network-denied checks of the sole approved retrieval-body amendment."""

from __future__ import annotations

import copy
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from controls import digest, encode
from execution_plan import ROOT
from live_execution import Run
from retrieval_plan import bind_retrieval, load_retrieval, load_retrieval_binding
from role_plan import build_role
from test_offline import denied_network


class RetrievalRevisionTests(unittest.TestCase):
    def setUp(self) -> None:
        guard = denied_network()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)

    def test_only_output_token_field_changes_in_workload(self) -> None:
        new = load_retrieval()
        old = build_role(new["attemptId"], new["roleAssignmentName"])
        changed = []
        for before, after in zip(old["operations"], new["operations"], strict=True):
            if before != after:
                changed.append(after["id"])
                reverted = copy.deepcopy(after)
                self.assertEqual(reverted["body"]["maxOutputSizeInTokens"], 6000)
                reverted["body"]["maxOutputSizeInTokens"] = 1000
                reverted["bodySha256"] = digest(encode(reverted["body"]))
                self.assertEqual(before, reverted)
        self.assertEqual(changed, ["retrieve-one", "retrieve-two"])
        self.assertEqual(new["maxHttpRequests"], 41)
        self.assertEqual(new["fallback"], "NONE")

    def test_missing_revision_approval_blocks_oauth(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            binding = bind_retrieval(
                "11111111-1111-1111-1111-111111111111",
                "22222222-2222-2222-2222-222222222222",
                "33333333-3333-3333-3333-333333333333",
            )
            (directory / "binding.json").write_bytes(encode(binding))
            manifest = {
                "freshLifecycle": True,
                "scopedDataRole": True,
                "retrievalOutputRevision": True,
                "authorizedMicroUsd": 0,
                "freeBinding": str(directory / "binding.json"),
                "runDirectory": str(directory),
                "dependencySha256": {
                    name: digest((ROOT / name).read_bytes())
                    for name in (
                        "retrieval_plan.py",
                        "role_plan.py",
                        "controls.py",
                        "execution_plan.py",
                        "fresh_plan.py",
                        "free_readiness.py",
                        "trial_readiness.py",
                        "contracts.py",
                    )
                },
            }
            (directory / "authorization.json").write_bytes(encode(manifest))
            run = Run(directory)
            now = int(time.time())
            (directory / "approval.json").write_bytes(
                encode(
                    {
                        "approved": True,
                        "scopedRoleApproved": True,
                        "attemptId": binding["boundPlan"]["attemptId"],
                        "authorizationSha256": run.binding,
                        "boundSha256": run.plan_hashes["free"],
                        "approvedAt": now,
                        "expires": now + 1800,
                    }
                )
            )
            with patch("live_execution.subprocess.run") as oauth:
                with self.assertRaises(ValueError):
                    run.token("https://search.azure.com/")
                oauth.assert_not_called()

    def test_modified_output_budget_rejected_even_if_rehashed(self) -> None:
        binding = bind_retrieval(
            "11111111-1111-1111-1111-111111111111",
            "22222222-2222-2222-2222-222222222222",
            "33333333-3333-3333-3333-333333333333",
        )
        next(o for o in binding["boundPlan"]["operations"] if o["id"] == "retrieve-one")["body"][
            "maxOutputSizeInTokens"
        ] = 6001
        binding["boundSha256"] = digest(encode(binding["boundPlan"]))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "binding.json"
            path.write_bytes(encode(binding))
            with self.assertRaisesRegex(ValueError, "binding drift"):
                load_retrieval_binding(path)


if __name__ == "__main__":
    unittest.main()
