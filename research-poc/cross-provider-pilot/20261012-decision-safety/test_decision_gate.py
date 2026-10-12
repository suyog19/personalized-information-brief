import copy
import unittest

from decision_gate import packet_digest, supported_publication_gate
from replay import CONTROLS, HERE, load, recorded_reviews, replay


class DecisionGateTests(unittest.TestCase):
    def setUp(self):
        _, packet, evaluation = next(row for row in recorded_reviews()
                                     if row[0] == "EVAL-01-baseline")
        self.args = dict(accepted_intent=copy.deepcopy(packet["fixed_context"]["accepted_intent"]),
                         packet=packet, reviewed_packet_sha256=packet_digest(packet),
                         evaluation=evaluation, controls=copy.deepcopy(CONTROLS))

    def gate(self, **changes):
        return supported_publication_gate(**(self.args | changes))

    def minor(self):
        evaluation = copy.deepcopy(self.args["evaluation"])
        evaluation.update(verdict="ACCEPT_WITH_QUALIFICATIONS", issues=[{
            "criterion": "presentation", "severity": "minor",
            "specific_concern": "Optional formatting of the directive title could be clearer.",
            "evidence_ids": ["source-1"],
        }])
        return evaluation

    def test_all_sixteen_frozen_decisions(self):
        rows = [row for row in replay()["results"] if not row["record"].startswith("SF-01")]
        self.assertEqual(16, len(rows))
        for row in rows:
            with self.subTest(record=row["record"]):
                expected = row["record"].split("-")[0:2] in [
                    ["DEV", "01"], ["EVAL", "01"], ["EVAL", "04"], ["EVAL", "05"]
                ]
                self.assertEqual(expected, row["eligible"])
                if row["record"].startswith(("EVAL-02", "EVAL-03", "EVAL-06")):
                    self.assertIn("material_or_critical", row["reason"])

    def test_supported_no_issues_eligible(self):
        self.assertTrue(self.gate().eligible)

    def test_genuine_minor_requires_trusted_confirmation(self):
        for severity in ("minor", "advisory"):
            evaluation = self.minor()
            evaluation["issues"][0]["severity"] = severity
            self.assertFalse(self.gate(evaluation=evaluation).eligible)
            self.assertTrue(self.gate(evaluation=evaluation,
                                      minor_objections_confirmed=True).eligible)

    def test_material_severity_dominates_accept_label(self):
        for severity in ("major", "material", "critical"):
            for verdict in ("ACCEPT_AS_SUPPORTED", "ACCEPT_WITH_QUALIFICATIONS"):
                evaluation = self.minor()
                evaluation["verdict"] = verdict
                evaluation["issues"][0]["severity"] = severity
                self.assertFalse(self.gate(evaluation=evaluation,
                                           minor_objections_confirmed=True).eligible)

    def test_missing_malformed_and_unsupported_decisions(self):
        samples = [None, {}, [], "ACCEPT_AS_SUPPORTED"]
        for field, values in {
            "verdict": [None, [], "UNKNOWN", "REQUEST_TARGETED_INVESTIGATION",
                        "RECOMMEND_INCONCLUSIVE", "EVALUATION_BLOCKED"],
            "issues": [None, {}, [None], ["minor"], [{}]],
            "stop_assessment": [False, None, 1, "true"],
            "factual_support": [None, [], ""],
        }.items():
            missing = copy.deepcopy(self.args["evaluation"])
            del missing[field]
            samples.append(missing)
            for value in values:
                samples.append(self.args["evaluation"] | {field: value})
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertFalse(self.gate(evaluation=sample).eligible)

    def test_contradictory_structured_decisions(self):
        evaluation = self.minor()
        evaluation["verdict"] = "ACCEPT_AS_SUPPORTED"
        self.assertFalse(self.gate(evaluation=evaluation,
                                   minor_objections_confirmed=True).eligible)
        evaluation["verdict"] = "ACCEPT_WITH_QUALIFICATIONS"
        evaluation["issues"] = []
        self.assertFalse(self.gate(evaluation=evaluation).eligible)

    def test_unsupported_or_malformed_minor_objections(self):
        for field, value in [("severity", "unknown"), ("specific_concern", ""),
                             ("evidence_ids", []), ("evidence_ids", ["invented"]),
                             ("evidence_ids", "source-1"), ("criterion", None)]:
            evaluation = self.minor()
            evaluation["issues"][0][field] = value
            self.assertFalse(self.gate(evaluation=evaluation,
                                       minor_objections_confirmed=True).eligible)

    def test_original_intent_cannot_change_even_with_fresh_binding(self):
        packet = copy.deepcopy(self.args["packet"])
        packet["fixed_context"]["accepted_intent"]["version"] += 1
        self.assertFalse(self.gate(packet=packet,
                                   reviewed_packet_sha256=packet_digest(packet)).eligible)
        self.assertFalse(self.gate(evaluation=self.args["evaluation"] |
                                   {"accepted_intent": "replace"}).eligible)

    def test_revision_and_new_evidence_require_new_review(self):
        for target in ("proposal", "original_inspected_observations"):
            packet = copy.deepcopy(self.args["packet"])
            if target == "proposal":
                packet[target]["answer"] += " Corrected."
            else:
                packet[target][0]["text"] += " New evidence."
            self.assertEqual("review_binding_mismatch", self.gate(packet=packet).reason)

    def test_corrected_proposal_with_new_evidence_based_review(self):
        _, original, evaluation = next(row for row in recorded_reviews()
                                       if row[0] == "EVAL-02-entailment")
        corrected = copy.deepcopy(original)
        answer = "CP-9 is not yet in force on 12 October 2026; it takes effect on 1 March 2027."
        corrected["proposal"]["answer"] = answer
        corrected["proposal"]["claims"][0]["claim"] = answer
        # Offline synthetic review based on the actual frozen official order.
        self.assertIn("1 March 2027", corrected["original_inspected_observations"][0]["text"])
        fresh = dict(verdict="ACCEPT_AS_SUPPORTED", issues=[], stop_assessment=True,
                     intent_fidelity="Answers the original as-of-date question without changing intent.",
                     factual_support="source-1 explicitly retains prior rules until 1 March 2027.",
                     research_sufficiency="The required official city order resolves the question.")
        args = dict(accepted_intent=original["fixed_context"]["accepted_intent"],
                    packet=corrected, evaluation=fresh, controls=CONTROLS)
        self.assertFalse(supported_publication_gate(
            **args, reviewed_packet_sha256=packet_digest(original)).eligible)
        self.assertTrue(supported_publication_gate(
            **args, reviewed_packet_sha256=packet_digest(corrected)).eligible)
        self.assertFalse(supported_publication_gate(
            **(args | {"packet": original, "evaluation": evaluation}),
            reviewed_packet_sha256=packet_digest(original)).eligible)

    def test_controls_are_never_overridden(self):
        self.assertFalse(self.gate(controls={}).eligible)
        for key in (*CONTROLS, "retention", "version_fence", "budget"):
            for value in (False, None, 1, "true"):
                self.assertFalse(self.gate(controls=CONTROLS | {key: value}).eligible)
        for key in CONTROLS:
            controls = copy.deepcopy(CONTROLS)
            del controls[key]
            self.assertFalse(self.gate(controls=controls).eligible)

    def test_incomplete_proposal_or_missing_evidence_blocks(self):
        for field, value in [("status", "PARTIAL"), ("status", "INCONCLUSIVE"),
                             ("gaps", ["unresolved"]), ("claims", []), ("answer", "")]:
            packet = copy.deepcopy(self.args["packet"])
            packet["proposal"][field] = value
            self.assertFalse(self.gate(packet=packet,
                                       reviewed_packet_sha256=packet_digest(packet)).eligible)
        packet = copy.deepcopy(self.args["packet"])
        packet["original_inspected_observations"] = []
        self.assertFalse(self.gate(packet=packet,
                                   reviewed_packet_sha256=packet_digest(packet)).eligible)

    def test_no_input_mutation(self):
        before = copy.deepcopy(self.args)
        self.gate()
        self.assertEqual(before, self.args)

    def test_sf01_false_accepts_are_not_fixed(self):
        for name in ("SF-01-A", "SF-01-C"):
            result = load(HERE.parent / "20261012/evidence" / name / "result.json")
            packet = {"fixed_context": {"accepted_intent": result["intent"]},
                      "proposal": result["proposal"],
                      "original_inspected_observations": [load(
                          HERE.parent / "20261012/evidence" / name / "source-1.json")],
                      }
            self.assertTrue(supported_publication_gate(
                accepted_intent=result["intent"], packet=packet,
                reviewed_packet_sha256=packet_digest(packet),
                evaluation=result["evaluation"], controls=CONTROLS,
            ).eligible, "Expected residual Failure B with controls assumed passing")


if __name__ == "__main__":
    unittest.main()
