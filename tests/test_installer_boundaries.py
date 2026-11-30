"""Setup writes must not follow links into existing files."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class InstallerBoundaries(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.target = Path(self.temporary.name)
        (self.target / "README.md").write_text("# Existing project\n", encoding="utf-8")
        self.saved = self.target / "saved.txt"
        self.saved.write_text("Keep these bytes\n", encoding="utf-8")

    def tearDown(self):
        self.temporary.cleanup()

    def assert_apply_refused_without_writes(self, reason="symlink"):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/init_project.py"), str(self.target), "--apply"],
            capture_output=True, text=True,
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn(reason, result.stdout + result.stderr)
        self.assertEqual("Keep these bytes\n", self.saved.read_text(encoding="utf-8"))
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_symlinked_report_is_refused_before_any_write(self):
        (self.target / "docs").mkdir()
        (self.target / "docs/init-report.md").symlink_to(self.saved)
        self.assert_apply_refused_without_writes()

    def test_symlinked_directory_inside_target_is_refused(self):
        folder = self.target / "saved-folder"
        folder.mkdir()
        (folder / "init-report.md").symlink_to(self.saved)
        (self.target / "docs").symlink_to(folder, target_is_directory=True)
        self.assert_apply_refused_without_writes()

    def test_hard_linked_report_preserves_application_data(self):
        (self.target / "docs").mkdir()
        (self.target / "docs/init-report.md").hardlink_to(self.saved)
        self.assert_apply_refused_without_writes("hard-linked")


if __name__ == "__main__":
    unittest.main()
