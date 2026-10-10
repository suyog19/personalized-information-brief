"""Deterministic client tests; mocked responses establish no Exa capabilities."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import hosted_mcp as h
import hosted_session as s
import workbench as w


def response(body, status=200, **extra):
    return {
        "http_status": status,
        "body": w.encode(body),
        "headers": {},
        "started_at": "2026-10-10T00:00:00Z",
        "finished_at": "2026-10-10T00:00:01Z",
        "elapsed_ms": 1000,
        **extra,
    }


class HostedSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patch = patch.object(h, "ROOT", self.root)
        self.patch.start()
        self.book = h.TrancheLedger(self.root / "authority.jsonl")
        self.book.record(kind="reserve", operation="old", fingerprint="old", reserve_usd="0.232")
        self.book.record(kind="seal")
        self.book.authorize()
        self.reservation = self.book.reserve("EXA-HMCP-session", "basket", h.CEILING)
        self.transport = Mock(return_value=response({"jsonrpc": "2.0", "id": 1, "result": {}}))
        self.session = s.Session(self.book, self.reservation, self.transport)
        self.export = patch.object(self.book, "export", return_value={})
        self.export.start()

    def tearDown(self):
        self.export.stop()
        self.patch.stop()
        self.temp.cleanup()

    def rpc(self, body=None, operation="EXA-HMCP-auth-default-initialize", **kwargs):
        return self.session.rpc(
            operation,
            h.ENDPOINT,
            body or {"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            {"Accept": "application/json, text/event-stream"},
            **kwargs,
        )

    def test_durable_intent_exists_before_dispatch(self):
        def dispatch(*args):
            self.assertEqual(self.book.events()[-1]["kind"], "dispatch-intent")
            return response({"jsonrpc": "2.0", "id": 1, "result": {}})

        self.session.transport = dispatch
        with contextlib.redirect_stdout(io.StringIO()):
            self.rpc()

    def test_duplicate_and_timeout_never_retry(self):
        self.transport.return_value = response({}, status=None, transport_error="TimeoutError")
        with contextlib.redirect_stdout(io.StringIO()):
            self.rpc()
        with self.assertRaises(ValueError):
            self.rpc(operation="EXA-HMCP-second")
        self.assertEqual(self.transport.call_count, 1)
        self.assertEqual(self.book.tranche_exposure(self.book.events()), h.CEILING)

    def test_mismatched_rpc_id_fences_calls(self):
        self.transport.return_value = response({"id": 999, "result": {}})
        with contextlib.redirect_stdout(io.StringIO()):
            self.rpc()
        self.assertTrue(self.session.ambiguous)

    def test_external_endpoint_and_agent_execution_forbidden(self):
        with self.assertRaises(ValueError):
            self.session.rpc("bad", "https://example.com/mcp", {}, {})
        with self.assertRaises(ValueError):
            self.rpc({"method": "tools/call", "params": {"name": "agent_run", "arguments": {}}})
        self.transport.assert_not_called()

    def test_paid_call_requires_live_schema(self):
        tool, args = h.CASES["A"]
        with self.assertRaises(ValueError):
            self.rpc(
                {"method": "tools/call", "params": {"name": tool, "arguments": args}},
                operation="EXA-HMCP-test-A",
            )
        self.transport.assert_not_called()

    def test_actual_catalog_schema_validation_and_projection(self):
        catalog = json.loads(
            (w.ROOT / "schemas/EXA-MCP-keyless-advanced-tools.json").read_text(encoding="utf-8")
        )
        for tool in catalog["tools"]:
            arguments = next(args for name, args in h.CASES.values() if name == tool["name"])
            s.validate(arguments, tool["inputSchema"])
        text = "Copyrighted page body https://docs.python.org/3/library/itertools.html"
        projected = s.project({"result": {"content": [{"type": "text", "text": text}]}})
        self.assertNotIn("Copyrighted page body", json.dumps(projected))
        self.assertEqual(projected["content"][0]["source_references"][0]["host"], "docs.python.org")

    def test_schema_field_names_retained_and_secret_redacted(self):
        self.assertEqual(
            s.metadata({"properties": {"maxTokens": {"description": "SECRET"}}}, "SECRET")[
                "properties"
            ]["maxTokens"]["description"],
            "[REDACTED]",
        )

    def test_headers_and_echoed_credentials_never_persist(self):
        self.transport.return_value = response({"id": 1, "result": {"note": "SECRET"}})
        with (
            patch.dict(os.environ, {"EXA_API_KEY": "SECRET"}),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.session.rpc(
                "safe",
                h.ENDPOINT,
                {"id": 1, "method": "initialize"},
                {"Mcp-Session-Id": "SESSION", "x-api-key": "SECRET"},
            )
        artifacts = b"".join(p.read_bytes() for p in (self.root / "evidence").rglob("*.json"))
        self.assertNotIn(b"SECRET", artifacts)
        self.assertNotIn(b"SESSION", artifacts)

    def test_invalid_schema_values_fail_closed(self):
        for value, schema in (
            (True, {"type": "number"}),
            ("", {"type": "string", "minLength": 1}),
            ({}, {"type": "object", "required": ["query"]}),
            ("a", {"type": "string", "oneOf": []}),
            ("deep", {"type": "string", "enum": ["auto"]}),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                s.validate(value, schema)

    def test_cost_exceeding_hold_stops_further_dispatch(self):
        self.transport.return_value = response(
            {"id": 1, "result": {"structuredContent": {"costDollars": {"total": 0.151}}}}
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.rpc()
        with self.assertRaises(ValueError):
            self.rpc(operation="EXA-HMCP-next")

    def test_mcp_usage_and_search_time_are_retained(self):
        fixture = {
            "result": {
                "_meta": {"ai.exa/usage": {"costDollars": 0.007}},
                "content": [
                    {"type": "text", "text": "fixture only", "_meta": {"searchTime": 125.5}}
                ],
            }
        }
        self.assertEqual(s.observed_cost(fixture), h.Decimal("0.007"))
        projection = s.project(fixture)
        self.assertEqual(projection["mcp_usage"]["costDollars"], 0.007)
        self.assertEqual(projection["content"][0]["search_time"], 125.5)
        self.assertNotIn("fixture only", json.dumps(projection))


if __name__ == "__main__":
    unittest.main()
