"""Keep the template notice with installed files without changing project terms."""

from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
NOTICE = Path("docs/template-license.txt")


def apply_template(target):
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/init_project.py"), str(target), "--apply"],
        check=True,
        capture_output=True,
        text=True,
    )


class TemplateNotice(unittest.TestCase):
    def assert_notice_check_fails(self, target):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/init_project.py"), str(target), "--check", "--format", "json"],
            capture_output=True, text=True,
        )
        checks = {check["id"]: check for check in json.loads(result.stdout)["checks"]}
        self.assertIn("core.license", checks)
        self.assertEqual("fail", checks["core.license"]["state"])

    def test_new_project_receives_the_full_notice(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            apply_template(target)
            self.assertEqual((ROOT / "LICENSE").read_bytes(), (target / NOTICE).read_bytes())

    def test_existing_project_license_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target / "README.md").write_text("# Existing project\n", encoding="utf-8")
            license_file = target / "LICENSE"
            license_file.write_text("Existing project terms\n", encoding="utf-8")
            apply_template(target)
            self.assertEqual("Existing project terms\n", license_file.read_text(encoding="utf-8"))
            self.assertEqual((ROOT / "LICENSE").read_bytes(), (target / NOTICE).read_bytes())

    def test_bundled_notice_matches_the_public_license(self):
        self.assertEqual((ROOT / "LICENSE").read_bytes(), (ROOT / NOTICE).read_bytes())

    def test_missing_installed_notice_fails_check(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            apply_template(target)
            (target / NOTICE).unlink()
            self.assert_notice_check_fails(target)

    def test_altered_installed_notice_fails_check(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            apply_template(target)
            (target / NOTICE).write_text("Different terms\n", encoding="utf-8")
            self.assert_notice_check_fails(target)

    def test_linked_installed_notice_fails_check(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            target = base / "project"
            target.mkdir()
            apply_template(target)
            shared = base / "shared-notice.txt"
            shared.write_bytes((ROOT / "LICENSE").read_bytes())
            (target / NOTICE).unlink()
            (target / NOTICE).symlink_to(shared)
            self.assert_notice_check_fails(target)

    def test_apply_refuses_matching_linked_notice(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            target = base / "project"
            (target / "docs").mkdir(parents=True)
            shared = base / "shared-notice.txt"
            shared.write_bytes((ROOT / "LICENSE").read_bytes())
            (target / NOTICE).symlink_to(shared)
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/init_project.py"), str(target), "--apply"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(0, result.returncode)
            self.assertIn("symlink", result.stdout + result.stderr)
            self.assertFalse((target / "AGENTS.md").exists())


if __name__ == "__main__":
    unittest.main()
