import json
import subprocess
import sys
import unittest
from pathlib import Path

from checker import check
from examples import ANSWERS, POLICY


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        expected = {
            "Supported": ["supported", "supported"],
            "Unsupported": ["unsupported"],
            "Mixed": ["supported", "unsupported"],
            "Contradiction": ["contradicted", "contradicted"],
            "Off topic": ["unsupported"],
        }
        self.assertEqual(ANSWERS.keys(), expected.keys())
        for name, answer in ANSWERS.items():
            with self.subTest(name=name):
                results = check(POLICY, answer).claims
                self.assertEqual([item.verdict for item in results], expected[name])

    def test_quote_preserves_the_original_wording(self):
        result = check(POLICY, "You can borrow hand tools for up to seven days.")
        self.assertEqual(result.claims[0].evidence, POLICY.splitlines()[0])

    def test_a_contradiction_does_not_cover_a_required_fact(self):
        answer = "You can renew hand tools once. You can renew power tools."
        report = check(POLICY, answer, required=[2, 3])
        self.assertEqual(report.missing, ["You cannot renew power tools."])

    def test_invalid_requirement(self):
        with self.assertRaises(ValueError):
            check(POLICY, "", required=[0])

    def test_equal_prices_and_changed_prices(self):
        report = check("Delivery costs $5.00.", "Delivery costs $5. Delivery costs $5.01.")
        verdicts = [item.verdict for item in report.claims]
        self.assertEqual(verdicts, ["supported", "contradicted"])

    def test_similar_wording_is_not_enough(self):
        pairs = [
            ("Orders > $50 ship free.", "Orders < $50 ship free."),
            ("Refunds take 7 business days.", "Refunds take 7 days."),
            ("Returns are free if unopened.", "Returns are free."),
            ("The customer pays the seller.", "The seller pays the customer."),
            ("Shipping is free.", "Shipping is always free."),
        ]
        for policy, answer in pairs:
            with self.subTest(answer=answer):
                self.assertEqual(check(policy, answer).claims[0].verdict, "unsupported")

    def test_condition_applies_to_both_clauses(self):
        policy = "If you are a member, delivery is free and pickup is free."
        self.assertEqual(check(policy, "Pickup is free.").claims[0].verdict, "unsupported")

    def test_list_and_independent_clause(self):
        answer = "Bring a drill and a bit and we will replace both."
        results = check("Bring a drill and a bit.", answer).claims
        self.assertEqual(
            [item.claim for item in results],
            ["Bring a drill and a bit", "we will replace both."],
        )

    def test_compound_subject_is_one_claim(self):
        policy = "A receipt and photo ID are required."
        self.assertEqual(len(check(policy, policy).claims), 1)

    def test_negation_and_later_exact_match(self):
        policy = "Pickup is not free. Pickup is free."
        self.assertEqual(check(policy, "Pickup is free.").claims[0].verdict, "supported")
        report = check("Pickup is free.", "Pickup isn’t free.")
        self.assertEqual(report.claims[0].verdict, "contradicted")

    def test_cli_keeps_the_dropped_condition_visible(self):
        script = Path(__file__).with_name("checker.py")
        policy = "Shipping is free if the order exceeds $50."
        output = subprocess.check_output(
            [sys.executable, script, policy, "Shipping is free.", "--json", "--require", "1"],
            text=True,
        )
        report = json.loads(output)
        self.assertEqual(report["claims"][0]["verdict"], "unsupported")
        self.assertEqual(report["claims"][0]["evidence"], policy)
        self.assertEqual(report["missing"], [policy])

    def test_empty_inputs(self):
        self.assertEqual(check("", "Delivery is free.").claims[0].verdict, "unsupported")
        report = check("ID is required.", "   ", required=[1])
        self.assertEqual(report.claims, [])
        self.assertEqual(report.missing, ["ID is required."])


if __name__ == "__main__":
    unittest.main()
