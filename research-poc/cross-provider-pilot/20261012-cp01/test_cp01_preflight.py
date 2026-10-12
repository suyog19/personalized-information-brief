"""No-cost controls around CP-01 admission state."""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from preflight import require_admission, ADMISSION
import json


class CP01PreflightTest(unittest.TestCase):
    def setUp(self):
        self.a=json.loads(ADMISSION.read_text(encoding="utf-8"))

    def test_initial_state_fails_closed(self):
        self.assertEqual(self.a["status"],"PREPARED_NOT_ADMITTED")
        with self.assertRaisesRegex(ValueError,"not been admitted"):
            require_admission(self.a)

    def test_admitted_word_alone_not_sufficient(self):
        a=copy.deepcopy(self.a)
        a["status"]="ADMITTED"
        with self.assertRaisesRegex(ValueError,"incomplete"):
            require_admission(a)

    def test_boolean_approval_without_file_pins_not_sufficient(self):
        a=copy.deepcopy(self.a)
        a["status"]="ADMITTED"
        for k in ("source_rights_verified","current_model_tariff_verified",
                  "provider_account_tariffs_verified","old_ledgers_reconciled_no_holds",
                  "authorization_and_source_host_allowlist_ready"):
            a[k]=True
        with self.assertRaisesRegex(ValueError,"pins missing"):
            require_admission(a)

    def test_spend_ceiling_and_no_retry_immutable(self):
        a=copy.deepcopy(self.a)
        self.assertEqual(a["approved_shared_usd"],"5.00")
        self.assertEqual(a["predecessor_ledger_conservative_usd"],"0.0785380")
        self.assertEqual(a["max_incremental_conservative_usd"],"1.00")
        self.assertTrue(a["no_automatic_retry"])
        self.assertTrue(a["no_managed_research"])


if __name__=="__main__":
    unittest.main()
