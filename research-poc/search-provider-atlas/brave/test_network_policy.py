"""Offline Node fetch-policy tests; fetch is replaced by a deterministic fixture."""

import json
import shutil
import subprocess
import unittest

from controls import ROOT
from mcp_session import WIRE_URL


@unittest.skipUnless(shutil.which("node"), "Node required for external fetch policy tests")
class Policy(unittest.TestCase):
    def probe(self, allowed, requests):
        script = """
let calls = 0;
let options;
globalThis.fetch = async (input, init) => {
  calls++; options = {redirect:init.redirect, timeout:!!init.signal};
  return {status:200, headers:new Map()};
};
process.env.POC_ALLOWED_URL = __ALLOWED__;
await import(POLICY);
const results=[];
for (const request of REQUESTS) {
  try { await fetch(request); results.push('allowed'); }
  catch { results.push('blocked'); }
}
process.stdout.write(JSON.stringify({calls,options,results}));
"""
        script = script.replace("__ALLOWED__", json.dumps(allowed))
        script = script.replace("POLICY", json.dumps((ROOT / "network-policy.mjs").as_uri()))
        script = script.replace("REQUESTS", json.dumps(requests))
        result = subprocess.run(
            ["node", "--input-type=module", "-e", script], capture_output=True, check=True
        )
        return json.loads(result.stdout)

    def test_catalog_cannot_fetch(self):
        self.assertEqual(self.probe("", [WIRE_URL])["calls"], 0)

    def test_one_call_no_redirect_or_retry(self):
        result = self.probe(WIRE_URL, [WIRE_URL, WIRE_URL])
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["results"], ["allowed", "blocked"])
        self.assertEqual(result["options"], {"redirect": "error", "timeout": True})

    def test_unreviewed_query_rejected(self):
        self.assertEqual(self.probe(WIRE_URL, [WIRE_URL + "&unknown=1"])["calls"], 0)

    def test_credential_destination_rejected(self):
        bad = "https://example.org/res/v1/web/search?q=fixture"
        self.assertEqual(self.probe(bad, [bad])["calls"], 0)

    def test_duplicate_fields_rejected(self):
        self.assertEqual(self.probe(WIRE_URL, [WIRE_URL + "&count=3"])["calls"], 0)


if __name__ == "__main__":
    unittest.main()
