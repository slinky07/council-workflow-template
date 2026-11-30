"""Exercise the public check commands with disposable inputs and real processes."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
APPROVAL = {"owner": "Example owner", "date": "2026-11-29", "reason": "Synthetic trial only"}
BOUNDARY_COMMAND = """
import json, sys
sys.path.insert(0, sys.argv[1])
from check_results import CheckResult, make_report, print_report
payload = json.loads(sys.argv[2])
report = make_report([CheckResult(**check) for check in payload['checks']], error=payload.get('error'))
print_report(report, 'json')
sys.exit(report['exit_code'])
"""


class CLIContract(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.target = self.directory / "project"
        self.target.mkdir()
        process = self.execute([sys.executable, str(ROOT / "scripts/init_project.py"), str(self.target), "--apply"])
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        brief = self.target / "docs/project-brief.md"
        brief.write_text(brief.read_text().replace(
            "| Regression corpus | Give the corpus location.",
            "| Regression corpus | python3 -m unittest discover -s tests."
        ).replace("| Testing level | The TDD level", "| Testing level | standard / required."))

    def execute(self, command, *, cwd=ROOT, env=None):
        process = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)
        receipt = os.environ.get("COUNCIL_CONTRACT_RECEIPTS")
        if receipt:
            with open(receipt, "a") as output:
                output.write(json.dumps({"test": self.id(), "cwd": str(cwd), "argv": command,
                                         "exit_code": process.returncode, "stdout": process.stdout,
                                         "stderr": process.stderr}) + "\n")
        return process

    def assert_report(self, process, expected_exit):
        self.assertEqual(process.returncode, expected_exit, process.stdout + process.stderr)
        self.assertEqual(process.stderr, "")
        report = json.loads(process.stdout)
        self.assertEqual(set(report), {"checks", "exit_code", "error"})
        self.assertEqual(report["exit_code"], expected_exit)
        ids = [check["id"] for check in report["checks"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(ids))
        for check in report["checks"]:
            self.assertEqual(set(check), {"id", "state", "reason", "required", "approval"})
            if check["state"] != "pass":
                self.assertTrue(check["reason"].strip())
        if expected_exit == 64:
            self.assertEqual(report["checks"], [])
            self.assertTrue(report["error"])
        else:
            self.assertIsNone(report["error"])
        return report

    def init_command(self, *arguments, installed=False):
        source = self.target if installed else ROOT
        return [sys.executable, str(source / "scripts/init_project.py"), *map(str, arguments), "--check", "--format", "json"]

    def template_copy(self):
        template = self.directory / "template"
        shutil.copytree(ROOT, template, ignore=shutil.ignore_patterns(".git", "*.pdf", "__pycache__"))
        self.execute(["git", "init", "-q", str(template)])
        self.execute(["git", "add", "AGENTS.md", "docs/evidence.md", ".codex/agents/chief_auditor.toml"], cwd=template)
        process = self.execute(["git", "-c", "user.name=Example", "-c", "user.email=example@example.invalid", "commit", "-qm", "Synthetic export"], cwd=template)
        self.assertEqual(process.returncode, 0, process.stderr)
        return template

    def test_valid_project_and_copied_module(self):
        self.assertEqual((ROOT / "scripts/check_results.py").read_bytes(), (self.target / "scripts/check_results.py").read_bytes())
        report = self.assert_report(self.execute(self.init_command(self.target)), 0)
        self.assertEqual(len(report["checks"]), 10)
        other = self.directory / "other"
        shutil.copytree(self.target, other)
        self.assert_report(self.execute(self.init_command(other, installed=True), cwd=other), 0)
        (other / "docs/quality.md").unlink()
        self.assert_report(self.execute(self.init_command(other, installed=True), cwd=other), 2)
        self.assert_report(self.execute(self.init_command(other / "absent", installed=True), cwd=other), 64)

    def test_missing_required_file_is_a_failed_check(self):
        (self.target / "docs/quality.md").unlink()
        report = self.assert_report(self.execute(self.init_command(self.target)), 2)
        self.assertEqual(report["checks"][0]["state"], "fail")

    def test_run_error_overrides_an_actual_failed_check(self):
        (self.target / "docs/quality.md").unlink()
        (self.target / "docs/project-brief.md").write_bytes(b"\xff")
        self.assert_report(self.execute(self.init_command(self.target)), 64)
        template = self.template_copy()
        (template / ".agents/skills/project-init/SKILL.md").unlink()
        (template / "docs/quality.md").write_bytes(b"\xff")
        self.assert_report(self.execute([sys.executable, str(template / "scripts/check_template.py"), "--format=json"]), 64)

    def test_missing_brief_warns_without_inferred_approval(self):
        (self.target / "docs/project-brief.md").unlink()
        report = self.assert_report(self.execute(self.init_command(self.target)), 2)
        self.assertEqual(len(report["checks"]), 10)
        self.assertEqual([check["state"] for check in report["checks"][-3:]], ["fail", "warn", "warn"])
        self.assertTrue(all(check["approval"] is None for check in report["checks"][-2:]))

    def test_invalid_targets_produce_no_results(self):
        for target in (self.target / "absent", self.target / "AGENTS.md", ROOT):
            with self.subTest(target=target):
                self.assert_report(self.execute(self.init_command(target)), 64)

    def test_invalid_text_in_pr_template_produces_no_results(self):
        self.assert_invalid_text(".github/pull_request_template.md")

    def test_invalid_text_in_rules_produces_no_results(self):
        self.assert_invalid_text("AGENTS.md")

    def test_unreadable_later_rule_file_produces_no_results(self):
        (self.target / "CLAUDE.md").write_bytes(b"\xff")
        self.assert_report(self.execute(self.init_command(self.target)), 64)

    def test_invalid_text_in_workflow_produces_no_results(self):
        self.assert_invalid_text(".github/workflows/quality.yml")

    def test_unreadable_later_workflow_produces_no_results(self):
        (self.target / ".github/workflows/z-last.yml").write_bytes(b"\xff")
        self.assert_report(self.execute(self.init_command(self.target)), 64)

    def assert_invalid_text(self, relative):
        path = self.target / relative
        path.write_bytes(path.read_bytes() + b"\xff")
        self.assert_report(self.execute(self.init_command(self.target)), 64)

    def test_denied_read_produces_no_results(self):
        injection = self.directory / "injection"
        injection.mkdir()
        (injection / "sitecustomize.py").write_text(
            "import pathlib\n"
            "original = pathlib.Path.read_text\n"
            "def read_text(path, *args, **kwargs):\n"
            "    if path.name == 'project-brief.md':\n"
            "        raise PermissionError('synthetic denied read')\n"
            "    return original(path, *args, **kwargs)\n"
            "pathlib.Path.read_text = read_text\n"
        )
        environment = dict(os.environ, PYTHONPATH=str(injection))
        report = self.assert_report(self.execute(self.init_command(self.target), env=environment), 64)
        self.assertIn("synthetic denied read", report["error"])

    def test_invalid_utf8_is_rejected_with_a_non_utf8_default(self):
        injection = self.directory / "encoding-injection"
        injection.mkdir()
        (injection / "sitecustomize.py").write_text(
            "import pathlib\n"
            "original = pathlib.Path.read_text\n"
            "def read_text(path, encoding=None, errors=None):\n"
            "    return original(path, encoding=encoding or 'latin-1', errors=errors)\n"
            "pathlib.Path.read_text = read_text\n"
        )
        environment = dict(os.environ, PYTHONPATH=str(injection))
        template = self.template_copy()
        for root, relative, command in (
            (self.target, "AGENTS.md", self.init_command(self.target)),
            (template, "docs/quality.md", [sys.executable, str(template / "scripts/check_template.py"), "--format=json"]),
            (template, ".codex/agents/cto.toml", [sys.executable, str(template / "scripts/check_template.py"), "--format=json"]),
        ):
            path = root / relative
            original = path.read_bytes()
            path.write_bytes(original + b"\xff")
            with self.subTest(relative=relative):
                self.assert_report(self.execute(command, env=environment), 64)
            path.write_bytes(original)

    def test_template_pass_and_missing_inspected_file(self):
        template = self.template_copy()
        command = [sys.executable, str(template / "scripts/check_template.py"), "--format=json"]
        report = self.assert_report(self.execute(command), 0)
        self.assertEqual(len(report["checks"]), 5)
        (template / ".agents/skills/council/SKILL.md").unlink()
        report = self.assert_report(self.execute(command), 2)
        self.assertEqual(report["checks"][0]["state"], "fail")

    def test_missing_git_produces_no_partial_results(self):
        template = self.template_copy()
        empty_path = self.directory / "empty-path"
        empty_path.mkdir()
        environment = dict(os.environ, PATH=str(empty_path))
        report = self.assert_report(self.execute([sys.executable, str(template / "scripts/check_template.py"), "--format", "json"], env=environment), 64)
        self.assertIn("git", report["error"])

    def test_unreadable_template_sources_produce_no_results(self):
        template = self.template_copy()
        for relative in (".agents/skills/project-init/SKILL.md", "docs/quality.md", ".codex/agents/cto.toml"):
            path = template / relative
            original = path.read_bytes()
            path.write_bytes(original + b"\xff")
            with self.subTest(relative=relative):
                self.assert_report(self.execute([sys.executable, str(template / "scripts/check_template.py"), "--format=json"]), 64)
            path.write_bytes(original)

    def test_missing_copied_execution_dependency(self):
        (self.target / "scripts/check_results.py").unlink()
        self.assert_report(self.execute(self.init_command(self.directory, installed=True)), 64)

    def test_malformed_arguments_keep_json_output(self):
        for command in ([sys.executable, str(ROOT / "scripts/check_template.py")],
                        [sys.executable, str(ROOT / "scripts/init_project.py"), str(self.target), "--check"]):
            for arguments in (["--format", "json", "--unknown"], ["--unknown", "--format=json"], ["--format=json", "--format"]):
                with self.subTest(command=command, arguments=arguments):
                    self.assert_report(self.execute(command + arguments), 64)

    def test_abbreviated_json_request_survives_argument_errors(self):
        for command in ([sys.executable, str(ROOT / "scripts/check_template.py")],
                        [sys.executable, str(ROOT / "scripts/init_project.py"), str(self.target), "--check"]):
            for arguments in (["--form", "json", "--unknown"], ["--f=json", "--unknown"]):
                with self.subTest(command=command, arguments=arguments):
                    self.assert_report(self.execute(command + arguments), 64)

    def test_abbreviated_json_request_survives_missing_helper(self):
        template = self.template_copy()
        (template / "scripts/check_results.py").unlink()
        (self.target / "scripts/check_results.py").unlink()
        for command in ([sys.executable, str(template / "scripts/check_template.py")],
                        self.init_command(self.directory, installed=True)[:-2]):
            with self.subTest(command=command):
                self.assert_report(self.execute(command + ["--form=json"]), 64)

    def test_format_recovery_matches_when_helper_is_missing(self):
        template = self.template_copy()
        (template / "scripts/check_results.py").unlink()
        for source in (ROOT, template):
            for script, arguments in (("check_template.py", []), ("init_project.py", [str(self.target), "--check"])):
                with self.subTest(source=source, script=script):
                    process = self.execute([sys.executable, str(source / "scripts" / script), *arguments, "--format=x=json"])
                    self.assertEqual(process.returncode, 64)
                    self.assertEqual(process.stderr, "")
                    self.assertTrue(process.stdout.startswith("COULD NOT RUN:"), process.stdout)

    def test_failure_reasons_explain_the_user_consequence(self):
        (self.target / "docs/quality.md").unlink()
        (self.target / "AGENTS.md").write_text("# No quality link\n")
        (self.target / ".github/workflows/quality.yml").unlink()
        (self.target / "docs/project-brief.md").unlink()
        report = self.assert_report(self.execute(self.init_command(self.target)), 2)
        reasons = {check["id"]: check["reason"] for check in report["checks"]}
        for identifier, consequence in {
            "core.quality": "Workflow setup is incomplete",
            "rules.quality-link": "so agents can miss required checks",
            "ci.pull-request": "so proposed changes have no automatic quality gate",
            "brief.exists": "so project checks and authority are not defined",
        }.items():
            with self.subTest(identifier=identifier):
                self.assertIn(consequence, reasons[identifier])
        template = self.template_copy()
        (template / ".agents/skills/council/SKILL.md").unlink()
        report = self.assert_report(self.execute([sys.executable, str(template / "scripts/check_template.py"), "--format=json"]), 2)
        self.assertTrue(all("needs repair before it can be used" in check["reason"] for check in report["checks"] if check["state"] == "fail"))

    def test_roster_validation_failure_keeps_its_context(self):
        template = self.template_copy()
        role = template / ".codex/agents/cto.toml"
        role.write_text(role.read_text().replace('name = "cto"', 'name = "wrong"'))
        report = self.assert_report(self.execute([sys.executable, str(template / "scripts/check_template.py"), "--format=json"]), 2)
        result = next(check for check in report["checks"] if check["id"] == "template.roles")
        self.assertIn("council roster:", result["reason"])

    def test_human_summary_uses_json_results(self):
        (self.target / "docs/quality.md").unlink()
        report = self.assert_report(self.execute(self.init_command(self.target)), 2)
        command = self.init_command(self.target)[:-2]
        process = self.execute(command)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stderr, "")
        expected = [f"{check['state'].upper()} {check['id']}" + (f": {check['reason']}" if check['reason'] else "") for check in report["checks"]]
        expected.append(f"{len(report['checks'])} check(s). Exit 2.")
        self.assertEqual(process.stdout.splitlines(), expected)

    def test_ci_shell_preserves_actual_cli_exits(self):
        template = self.template_copy()
        command = [sys.executable, str(template / "scripts/check_template.py"), "--format=json"]
        for expected in (0, 2, 64):
            if expected == 2:
                (template / ".agents/skills/project-init/SKILL.md").unlink()
            if expected == 64:
                (template / "scripts/check_results.py").unlink()
            shell = ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", '"$@"\ntrue', "ci-caller", *command]
            self.assert_report(self.execute(shell), expected)

    def test_shared_boundary_states_and_shell_caller(self):
        # These states have no natural CLI producer. Exercise the shared state and exit model.
        passed = {"id": "one", "state": "pass"}
        skipped = {"id": "two", "state": "skipped", "reason": "No device, so the device check did not run.", "approval": APPROVAL}
        optional = dict(skipped, required=False)
        cases = [
            ([passed], None, 0),
            ([dict(passed, state="inconclusive", reason="Evidence is incomplete, so readiness is unknown.")], None, 1),
            ([passed, skipped], None, 1),
            ([passed, optional], None, 0),
            ([optional], None, 1),
            ([], None, 1),
            ([passed, dict(passed, id="two", state="warn", reason="A guide needs review before use.")], None, 1),
            ([passed, skipped, dict(passed, id="three", state="fail", reason="A required file is missing, so setup is incomplete.")], None, 2),
            ([dict(passed, state="fail", reason="Setup is incomplete.")], "The input is unreadable, so no result is available.", 64),
        ]
        for key in APPROVAL:
            cases.append(([passed, dict(optional, approval={name: value for name, value in APPROVAL.items() if name != key})], None, 1))
        cases.append(([passed, dict(optional, approval=None)], None, 1))
        for source in (ROOT, self.target):
            for checks, error, expected in cases:
                with self.subTest(source=source, checks=checks, error=error):
                    command = [sys.executable, "-c", BOUNDARY_COMMAND, str(source / "scripts"), json.dumps({"checks": checks, "error": error})]
                    # A fail-fast shell must not let a later command hide the check's exit.
                    shell = ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", '"$@"\nprintf "CALLER_CONTINUED\\n" >&2', "contract-caller", *command]
                    process = self.execute(shell)
                    self.assertEqual(process.stderr, "CALLER_CONTINUED\n" if expected == 0 else "")
                    process.stderr = ""
                    report = self.assert_report(process, expected)
                    if checks and checks[-1].get("approval", APPROVAL) != APPROVAL and error is None:
                        self.assertEqual(report["checks"][-1]["state"], "warn")


if __name__ == "__main__":
    unittest.main()
