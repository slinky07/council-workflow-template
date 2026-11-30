"""Keep the public template free of internal publication artifacts."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_REPOSITORY = "https://github.com/slinky07/council-workflow-template"


def publication_files():
    return [
        path for path in ROOT.rglob("*")
        if path.is_file() and not {".git", "__pycache__"}.intersection(path.parts)
    ]


def publication_texts():
    for path in publication_files():
        if path.suffix != ".pdf":
            yield path, path.read_text(encoding="utf-8")


class PublicSnapshot(unittest.TestCase):
    def test_internal_receipts_are_excluded(self):
        self.assertFalse((ROOT / "tests" / "receipts").exists())

    def test_historical_binary_reports_are_excluded(self):
        self.assertEqual([], [str(path.relative_to(ROOT)) for path in publication_files() if path.suffix == ".pdf"])

    def test_owner_repository_links_point_to_the_public_template(self):
        links = set()
        for path, text in publication_texts():
            links.update(re.findall(r"https://github\.com/slinky07/[A-Za-z0-9_.-]+", text))
        self.assertEqual(set(), links - {PUBLIC_REPOSITORY})

    def test_machine_specific_paths_are_excluded(self):
        matches = []
        for path, text in publication_texts():
            if re.search(r"/(?:Users|var/folders)/", text):
                matches.append(str(path.relative_to(ROOT)))
        self.assertEqual([], matches)

    def test_mit_license_is_present(self):
        license_file = ROOT / "LICENSE"
        self.assertTrue(license_file.is_file())
        self.assertTrue(license_file.read_text(encoding="utf-8").startswith("MIT License\n"))


if __name__ == "__main__":
    unittest.main()
