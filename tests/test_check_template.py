"""Deliberate-defect tests for scripts/check_template.py.

Each test breaks one required item in a copy of the template. The check must fail.
Run: python3 -m unittest discover -s tests
"""

import importlib.util
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def load_checker(root: Path):
    spec = importlib.util.spec_from_file_location(f"check_template_{id(root)}", ROOT / "scripts" / "check_template.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.ROOT = root
    return module


class DeliberateDefects(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = Path(self.tmp.name) / "template"
        shutil.copytree(ROOT, self.copy, ignore=shutil.ignore_patterns(".git", "*.pdf", "__pycache__"))
        self.checker = load_checker(self.copy)

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, relative, old, new=""):
        path = self.copy / relative
        text = path.read_text()
        self.assertIn(old, text, f"fixture drift: {old!r} not in {relative}")
        path.write_text(text.replace(old, new))

    def test_baseline_copy_passes(self):
        self.checker.check_skills()
        self.checker.check_roles()
        self.checker.check_required_text()
        self.checker.check_init_sources()

    def test_template_file_that_init_does_not_copy_fails(self):
        (self.copy / "docs/new-guide.md").write_text("# New guide\n")
        with self.assertRaisesRegex(ValueError, "does not copy these template files.*docs/new-guide.md"):
            self.checker.check_init_sources()

    def test_findings_log_without_entries_table_fails(self):
        self.edit("docs/findings.md", "## Entries")
        with self.assertRaisesRegex(ValueError, "docs/findings.md: missing '## Entries'"):
            self.checker.check_required_text()

    def test_missing_quality_section_fails(self):
        self.edit("docs/quality.md", "## Test-driven development")
        with self.assertRaisesRegex(ValueError, "Test-driven development"):
            self.checker.check_required_text()

    def test_pr_template_without_weakened_tests_line_fails(self):
        self.edit(".github/pull_request_template.md", "Tests removed, skipped or loosened")
        with self.assertRaisesRegex(ValueError, "Tests removed"):
            self.checker.check_required_text()

    def test_agent_rules_without_quality_link_fail(self):
        self.edit("AGENTS.md", "docs/quality.md", "docs/other.md")
        with self.assertRaisesRegex(ValueError, "docs/quality.md"):
            self.checker.check_required_text()

    def test_init_skill_without_header_fails(self):
        self.edit(".agents/skills/project-init/SKILL.md", "name: project-init", "name: other")
        with self.assertRaisesRegex(ValueError, "project-init"):
            self.checker.check_skills()

    def test_missing_file_listed_by_init_fails(self):
        (self.copy / "docs/release.md").unlink()
        with self.assertRaisesRegex(ValueError, "docs/release.md"):
            self.checker.check_init_sources()

    def test_missing_findings_scope_rule_fails(self):
        self.edit("docs/findings.md", "## Acceptance scope")
        with self.assertRaisesRegex(ValueError, "Acceptance scope"):
            self.checker.check_required_text()

    def test_missing_known_risks_report_section_fails(self):
        self.edit("docs/run.md", "## Known accepted risks")
        with self.assertRaisesRegex(ValueError, "Known accepted risks"):
            self.checker.check_required_text()

    def test_cli_failure_is_two_and_keeps_other_results(self):
        self.edit(".agents/skills/project-init/SKILL.md", "name: project-init", "name: wrong")
        with patch.object(self.checker, "check_trial_export"), contextlib.redirect_stdout(io.StringIO()) as output:
            code = self.checker.main(["--format", "json"])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertEqual(len(report["checks"]), 5)
        self.assertEqual(len({result["id"] for result in report["checks"]}), 5)

    def test_cli_tool_error_is_64_without_partial_results(self):
        with patch.object(self.checker, "check_trial_export", side_effect=FileNotFoundError("git missing")), contextlib.redirect_stdout(io.StringIO()) as output:
            code = self.checker.main(["--format", "json"])
        self.assertEqual(code, 64)
        self.assertEqual(json.loads(output.getvalue())["checks"], [])

    def test_cli_pass_is_zero(self):
        with patch.object(self.checker, "check_trial_export"), contextlib.redirect_stdout(io.StringIO()) as output:
            code = self.checker.main(["--format", "json"])
        self.assertEqual(code, 0)
        self.assertTrue(all(result["state"] == "pass" for result in json.loads(output.getvalue())["checks"]))

    def test_missing_required_skill_exits_two(self):
        (self.copy / ".agents/skills/project-init/SKILL.md").unlink()
        with patch.object(self.checker, "check_trial_export"), contextlib.redirect_stdout(io.StringIO()) as output:
            code = self.checker.main(["--format", "json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(output.getvalue())["checks"][0]["state"], "fail")

    def test_missing_council_skill_exits_two(self):
        (self.copy / ".agents/skills/council/SKILL.md").unlink()
        with patch.object(self.checker, "check_trial_export"), contextlib.redirect_stdout(io.StringIO()) as output:
            code = self.checker.main(["--format", "json"])
        self.assertEqual(code, 2)
        self.assertEqual(len(json.loads(output.getvalue())["checks"]), 5)

    def test_missing_committed_learner_file_exits_two(self):
        subprocess.run(["git", "init", "-q"], cwd=self.copy, check=True)
        subprocess.run(["git", "add", "AGENTS.md", "docs/evidence.md"], cwd=self.copy, check=True)
        subprocess.run(["git", "-c", "user.name=Example", "-c", "user.email=example@example.invalid", "commit", "-qm", "Synthetic learner export"], cwd=self.copy, check=True)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = self.checker.main(["--format", "json"])
        self.assertEqual(code, 2)
        result = json.loads(output.getvalue())["checks"][-1]
        self.assertEqual(result["id"], "template.trial-export")
        self.assertEqual(result["state"], "fail")

    def test_missing_roster_module_exits_64(self):
        (self.copy / "scripts/council_agents.py").unlink()
        process = subprocess.run([sys.executable, "scripts/check_template.py", "--format", "json"], cwd=self.copy, capture_output=True, text=True)
        self.assertEqual(process.returncode, 64)
        self.assertEqual(json.loads(process.stdout)["checks"], [])

    def test_missing_result_module_exits_64(self):
        (self.copy / "scripts/check_results.py").unlink()
        process = subprocess.run([sys.executable, "scripts/check_template.py", "--format", "json"], cwd=self.copy, capture_output=True, text=True)
        self.assertEqual(process.returncode, 64)
        self.assertEqual(json.loads(process.stdout)["checks"], [])


if __name__ == "__main__":
    unittest.main()
