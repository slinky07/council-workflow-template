"""Shared check output contract. Run with unittest discovery."""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_results import CheckResult, make_report, print_report


class ResultContract(unittest.TestCase):
    def test_exit_codes(self):
        approval = {"owner": "Example owner", "date": "2026-11-29", "reason": "Not needed in this trial"}
        cases = [
            ([], 1),
            ([CheckResult("one", "pass")], 0),
            ([CheckResult("one", "warn", "The guide needs review.")], 1),
            ([CheckResult("one", "inconclusive", "No evidence proves this result.")], 1),
            ([CheckResult("one", "fail", "The required file is missing.")], 2),
            ([CheckResult("one", "skipped", "The tool is unavailable.", approval=approval)], 1),
            ([CheckResult("one", "pass"), CheckResult("two", "skipped", "Not required.", required=False, approval=approval)], 0),
            ([CheckResult("one", "skipped", "Not required.", required=False, approval=approval)], 1),
            ([CheckResult("one", "fail", "Missing file."), CheckResult("two", "warn", "Review needed.")], 2),
        ]
        for results, expected in cases:
            with self.subTest(results=results):
                self.assertEqual(make_report(results)["exit_code"], expected)

    def test_unapproved_optional_skip_is_a_warning(self):
        report = make_report([CheckResult("one", "pass"), CheckResult("two", "skipped", "No device.", required=False)])
        self.assertEqual(report["checks"][1]["state"], "warn")
        self.assertEqual(report["exit_code"], 1)

    def test_partial_approval_does_not_approve_a_skip(self):
        report = make_report([CheckResult("one", "skipped", "No device.", approval={"owner": "Example owner"})])
        self.assertEqual(report["checks"][0]["state"], "warn")

    def test_tool_error_has_no_check_results(self):
        report = make_report([], error="The target cannot be read, so no check result is available.")
        self.assertEqual(report["exit_code"], 64)
        self.assertEqual(report["checks"], [])

    def test_rejects_invalid_results(self):
        for results in ([CheckResult("one", "unknown", "Unknown state.")], [CheckResult("one", "fail")], [CheckResult("one", "pass"), CheckResult("one", "pass")]):
            with self.subTest(results=results), self.assertRaises(ValueError):
                make_report(results)

    def test_json_and_human_output_use_the_same_report(self):
        report = make_report([CheckResult("core.file", "fail", "The required file is missing.")])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_report(report, "json")
        self.assertEqual(json.loads(output.getvalue()), report)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_report(report, "text")
        self.assertIn("FAIL core.file: The required file is missing.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
