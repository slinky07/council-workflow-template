"""Tests for scripts/init_project.py. Run: python3 -m unittest discover -s tests"""

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
SPEC = importlib.util.spec_from_file_location("init_project", ROOT / "scripts" / "init_project.py")
init = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = init
SPEC.loader.exec_module(init)

DATE = "2026-01-01"


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = init.main([str(a) for a in args])
    return code, out.getvalue()


def snapshot(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class NewProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_plan_writes_nothing(self):
        code, out = run(self.target, "--date", DATE)
        self.assertEqual(code, 0)
        self.assertIn("Mode: new project", out)
        self.assertEqual(snapshot(self.target), {})

    def test_apply_creates_core_files_and_a_red_gate_without_commands(self):
        run(self.target, "--apply", "--date", DATE)
        for relative in init.CORE_FILES:
            self.assertTrue((self.target / relative).is_file(), relative)
        workflow = (self.target / init.WORKFLOW_PATH).read_text()
        self.assertIn("pull_request:", workflow)
        # A missing command must fail CI, not pass in silence.
        self.assertIn("Set commands.test", workflow)
        self.assertIn("exit 1", workflow)

    def test_check_fails_until_the_brief_is_filled(self):
        run(self.target, "--apply", "--date", DATE)
        code, out = run(self.target, "--check")
        self.assertEqual(code, 2)
        self.assertIn("fill the Regression corpus row", out)
        brief = self.target / "docs/project-brief.md"
        brief.write_text(brief.read_text().replace(init.UNFILLED_CORPUS_ROW, "| Regression corpus | Tests/Regression. Fast: swift test."))
        code, out = run(self.target, "--check")
        self.assertEqual(code, 2)
        self.assertIn("record the owner's testing level", out)
        brief.write_text(brief.read_text().replace(init.UNFILLED_LEVEL_ROW, "| Testing level | standard / required, 2026-01-01, owner choice."))
        code, out = run(self.target, "--check")
        self.assertEqual(code, 0, out)

    def test_asks_for_the_testing_level_and_forces_none(self):
        _, out = run(self.target, "--date", DATE)
        self.assertIn("quality.tdd", out)
        self.assertIn("quality.regression", out)
        self.assertIn("Not set by the owner", out)

    def test_records_the_owner_testing_level(self):
        answers = self.target / "answers.toml"
        answers.write_text('[quality]\ntdd = "advisory"\nregression = "recommended"\nreason = "prototype"\n')
        run(self.target, "--apply", "--answers", answers, "--date", DATE)
        report = (self.target / init.REPORT_PATH).read_text()
        self.assertIn("TDD level: advisory", report)
        self.assertIn("Regression level: recommended", report)
        self.assertIn("Reason: prototype", report)
        self.assertNotIn("quality.tdd", report)

    def test_rejects_an_unknown_testing_level(self):
        answers = self.target / "answers.toml"
        answers.write_text('[quality]\ntdd = "extreme"\n')
        with self.assertRaises(ValueError):
            run(self.target, "--answers", answers)

    def test_second_apply_changes_only_the_report(self):
        answers = self.target / "answers.toml"
        answers.write_text('modules = ["council", "learning"]\n[commands]\ntest = "make test"\ncorpus_fast = "make test"\nnightly = "make device"\n')
        run(self.target, "--apply", "--answers", answers, "--date", DATE)
        before = snapshot(self.target)
        run(self.target, "--apply", "--answers", answers, "--date", "2026-02-02")
        after = snapshot(self.target)
        changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
        self.assertEqual(changed, {init.REPORT_PATH})

    def test_commands_with_yaml_characters_stay_inside_a_block(self):
        answers = self.target / "answers.toml"
        answers.write_text('[commands]\ntest = "echo a: b # not a comment"\n')
        run(self.target, "--apply", "--answers", answers, "--date", DATE)
        workflow = (self.target / init.WORKFLOW_PATH).read_text()
        self.assertIn("        run: |\n          echo a: b # not a comment\n", workflow)

    def test_unselected_modules_are_not_copied_and_links_are_reported(self):
        answers = self.target / "answers.toml"
        answers.write_text("modules = []\n")
        run(self.target, "--apply", "--answers", answers, "--date", DATE)
        self.assertFalse((self.target / ".agents/skills/council/SKILL.md").exists())
        report = (self.target / init.REPORT_PATH).read_text()
        self.assertIn("## Links to unselected or missing files", report)
        self.assertIn("council/SKILL.md", report)


class CouncilFiles(unittest.TestCase):
    """The council module brings its reviewer agents, names guide and findings log. The guard is the owner's choice."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name)
        self.answers = self.target / "answers.toml"

    def tearDown(self):
        self.tmp.cleanup()

    def apply(self, text=""):
        self.answers.write_text(text)
        run(self.target, "--apply", "--answers", self.answers, "--date", DATE)
        return (self.target / init.REPORT_PATH).read_text()

    def test_council_files_arrive_and_the_roster_check_passes(self):
        self.apply('modules = ["council"]\n')
        for relative in init.MODULE_FILES["council"]:
            self.assertTrue((self.target / relative).is_file(), relative)
        result = subprocess.run([sys.executable, "scripts/council_agents.py", "check"], cwd=self.target, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_guard_is_asked_and_not_added_until_the_owner_answers(self):
        report = self.apply('modules = ["council"]\n')
        self.assertIn("council.guard:", report)
        self.assertIn("Not set by the owner. The hook files were not added.", report)
        for relative in init.GUARD_FILES:
            self.assertFalse((self.target / relative).exists(), relative)

    def test_guard_on_adds_both_hook_files(self):
        report = self.apply('modules = ["council"]\n[council]\nguard = "on"\n')
        self.assertNotIn("council.guard:", report)
        for relative in init.GUARD_FILES:
            self.assertTrue((self.target / relative).is_file(), relative)

    def test_guard_off_is_recorded_and_adds_nothing(self):
        report = self.apply('modules = ["council"]\n[council]\nguard = "off"\n')
        self.assertIn("- Off. The hook files were not added.", report)
        self.assertFalse((self.target / ".codex/hooks.json").exists())

    def test_existing_settings_get_a_proposal(self):
        (self.target / "README.md").write_text("# Existing\n")
        settings = self.target / ".claude/settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text('{"permissions": {}}\n')
        report = self.apply('modules = ["council"]\n[council]\nguard = "on"\n')
        self.assertEqual(settings.read_text(), '{"permissions": {}}\n')
        self.assertTrue((self.target / init.PROPOSALS_DIR / ".claude/settings.json").is_file())
        self.assertIn("Merge the hook entry from", report)

    def test_no_guard_question_without_the_council(self):
        report = self.apply("modules = []\n")
        self.assertNotIn("council.guard", report)
        self.assertNotIn("## Council spawn guard", report)

    def test_rejects_an_unknown_guard_answer(self):
        self.answers.write_text('[council]\nguard = "maybe"\n')
        with self.assertRaises(ValueError):
            run(self.target, "--answers", self.answers)


class ExistingProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name)
        (self.target / "Package.swift").write_text("// swift-tools-version:5.10\n")
        (self.target / "AGENTS.md").write_text("# Owner rules\n\nUse tabs.\n")
        (self.target / ".github/workflows").mkdir(parents=True)
        (self.target / ".github/workflows/ci.yml").write_text("on: [pull_request]\njobs: {}\n")
        (self.target / "Tests/AppTests").mkdir(parents=True)
        (self.target / "Tests/AppTests/AppTests.swift").write_text("import XCTest\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_detects_existing_mode_and_stack(self):
        _, out = run(self.target, "--date", DATE)
        self.assertIn("Mode: existing project", out)
        self.assertIn("swift-package", out)

    def test_never_overwrites_and_writes_a_proposal(self):
        original = (self.target / "AGENTS.md").read_bytes()
        ci = (self.target / ".github/workflows/ci.yml").read_bytes()
        run(self.target, "--apply", "--date", DATE)
        self.assertEqual((self.target / "AGENTS.md").read_bytes(), original)
        self.assertEqual((self.target / ".github/workflows/ci.yml").read_bytes(), ci)
        self.assertTrue((self.target / init.PROPOSALS_DIR / "AGENTS.md").is_file())

    def test_ci_kept_until_the_owner_answers(self):
        run(self.target, "--apply", "--date", DATE)
        self.assertFalse((self.target / init.WORKFLOW_PATH).exists())
        self.assertTrue((self.target / init.PROPOSALS_DIR / init.WORKFLOW_PATH).is_file())

    def test_ci_added_when_the_owner_says_add(self):
        answers = self.target / "answers.toml"
        answers.write_text('[precedence]\nci = "add"\n')
        run(self.target, "--apply", "--answers", answers, "--date", DATE)
        self.assertTrue((self.target / init.WORKFLOW_PATH).is_file())
        self.assertTrue((self.target / ".github/workflows/ci.yml").is_file())

    def test_asks_only_questions_that_apply(self):
        _, out = run(self.target, "--date", DATE)
        for key in ("rules", "instruction_file", "ci", "legacy_tests", "failing_tests"):
            self.assertIn(f"precedence.{key}", out)
        self.assertNotIn("precedence.pr_template", out)  # no PR template in this repository
        (self.target / ".github/pull_request_template.md").write_text("## Summary\n")
        _, out = run(self.target, "--date", DATE)
        self.assertIn("precedence.pr_template", out)

    def test_rejects_an_unknown_precedence_answer(self):
        answers = self.target / "answers.toml"
        answers.write_text('[precedence]\nrules = "whatever"\n')
        with self.assertRaises(ValueError):
            run(self.target, "--answers", answers)

    def test_check_fails_while_agent_rules_lack_the_quality_link(self):
        run(self.target, "--apply", "--date", DATE)
        _, out = run(self.target, "--check")
        self.assertIn("AGENTS.md: no link to docs/quality.md, so agents can miss required checks.", out)

    def test_warns_about_a_same_name_skill(self):
        other = self.target / ".claude/skills/review/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("---\nname: council\ndescription: another council\n---\n")
        run(self.target, "--apply", "--date", DATE)
        report = (self.target / init.REPORT_PATH).read_text()
        self.assertIn("`council`: template `.agents/skills/council/SKILL.md`, also at `.claude/skills/review/SKILL.md`", report)


class OtherRuleFile(unittest.TestCase):
    """A repository whose canonical agent rules live in CLAUDE.md, not AGENTS.md."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name)
        (self.target / "CLAUDE.md").write_text("# Owner rules\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_does_not_add_a_second_rule_file(self):
        run(self.target, "--apply", "--date", DATE)
        self.assertFalse((self.target / "AGENTS.md").exists())
        self.assertTrue((self.target / init.PROPOSALS_DIR / "AGENTS.md").is_file())
        self.assertIn("Canonical rules stay in `CLAUDE.md`", (self.target / init.REPORT_PATH).read_text())

    def test_owner_can_choose_agents_md(self):
        answers = self.target / "answers.toml"
        answers.write_text('[precedence]\ninstruction_file = "AGENTS.md"\n')
        run(self.target, "--apply", "--answers", answers, "--date", DATE)
        self.assertTrue((self.target / "AGENTS.md").is_file())

    def test_check_accepts_the_quality_link_in_the_canonical_file(self):
        run(self.target, "--apply", "--date", DATE)
        _, out = run(self.target, "--check")
        self.assertIn("CLAUDE.md: no link to docs/quality.md, so agents can miss required checks.", out)
        (self.target / "CLAUDE.md").write_text("# Owner rules\n\nFollow docs/quality.md.\n")
        _, out = run(self.target, "--check")
        self.assertNotIn("no link to docs/quality.md", out)


class Guards(unittest.TestCase):
    def test_refuses_the_template_itself(self):
        code, _ = run(ROOT)
        self.assertEqual(code, 64)


class CheckOutput(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def prepare(self):
        run(self.target, "--apply", "--date", DATE)
        brief = self.target / "docs/project-brief.md"
        brief.write_text(brief.read_text().replace(init.UNFILLED_CORPUS_ROW, "| Regression corpus | python3 -m unittest discover -s tests").replace(init.UNFILLED_LEVEL_ROW, "| Testing level | standard / required"))

    def test_json_lists_each_check_once_and_writes_nothing(self):
        self.prepare()
        before = snapshot(self.target)
        code, out = run(self.target, "--check", "--format", "json")
        report = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(report["exit_code"], code)
        ids = [result["id"] for result in report["checks"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 10)
        self.assertTrue(all(result["state"] == "pass" for result in report["checks"]))
        self.assertEqual(snapshot(self.target), before)

    def test_missing_required_file_exits_two(self):
        self.prepare()
        (self.target / "docs/quality.md").unlink()
        code, out = run(self.target, "--check", "--format", "json")
        self.assertEqual(code, 2)
        self.assertTrue(any(result["id"] == "core.quality" and result["state"] == "fail" for result in json.loads(out)["checks"]))

    def test_bad_target_returns_json_tool_error(self):
        code, out = run(self.target / "missing", "--check", "--format", "json")
        self.assertEqual(code, 64)
        self.assertEqual(json.loads(out)["checks"], [])

    def test_required_skip_exits_one(self):
        from check_results import CheckResult

        skipped = CheckResult("synthetic.required", "skipped", "The device is unavailable.", approval={"owner": "Example owner", "date": DATE, "reason": "Device unavailable"})
        with patch.object(init, "check", return_value=[skipped]):
            code, out = run(self.target, "--check", "--format", "json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["checks"][0]["state"], "skipped")

    def test_missing_brief_keeps_all_check_ids(self):
        self.prepare()
        (self.target / "docs/project-brief.md").unlink()
        code, out = run(self.target, "--check", "--format", "json")
        report = json.loads(out)
        self.assertEqual(code, 2)
        self.assertEqual(len(report["checks"]), 10)
        self.assertTrue(all(result["state"] == "warn" for result in report["checks"][-2:]))

    def test_unreadable_check_returns_no_results(self):
        with patch.object(init, "check", side_effect=PermissionError("synthetic denied read")):
            code, out = run(self.target, "--check", "--format", "json")
        self.assertEqual(code, 64)
        self.assertIn("synthetic denied read", json.loads(out)["error"])

    def test_installed_checker_works_without_the_template(self):
        self.prepare()
        with tempfile.TemporaryDirectory() as other:
            run(other, "--apply", "--date", DATE)
            process = subprocess.run([sys.executable, str(self.target / "scripts/init_project.py"), other, "--check", "--format", "json"], cwd=other, capture_output=True, text=True)
        self.assertEqual(process.returncode, 2, process.stderr)
        self.assertEqual(json.loads(process.stdout)["exit_code"], 2)

    def test_bad_cli_usage_returns_64(self):
        process = subprocess.run([sys.executable, str(ROOT / "scripts/init_project.py"), str(self.target), "--check", "--format", "json", "--unknown"], capture_output=True, text=True)
        self.assertEqual(process.returncode, 64)
        self.assertEqual(json.loads(process.stdout)["checks"], [])

    def test_non_utf8_brief_exits_64(self):
        self.prepare()
        (self.target / "docs/project-brief.md").write_bytes(b"\xff")
        process = subprocess.run([sys.executable, str(ROOT / "scripts/init_project.py"), str(self.target), "--check", "--format", "json"], capture_output=True, text=True)
        self.assertEqual(process.returncode, 64)
        self.assertEqual(json.loads(process.stdout)["checks"], [])

    def test_missing_installed_result_module_exits_64(self):
        self.prepare()
        (self.target / "scripts/check_results.py").unlink()
        with tempfile.TemporaryDirectory() as other:
            process = subprocess.run([sys.executable, str(self.target / "scripts/init_project.py"), other, "--check", "--format", "json"], cwd=other, capture_output=True, text=True)
        self.assertEqual(process.returncode, 64)
        self.assertEqual(json.loads(process.stdout)["checks"], [])


if __name__ == "__main__":
    unittest.main()
