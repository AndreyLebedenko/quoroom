"""Bug requirements-not-ascii-breaks-pip-on-cp1252: pip reads requirements in the locale encoding."""

import unittest
from pathlib import Path

BRIDGE = Path(__file__).resolve().parent.parent


def non_ascii_lines(path: Path) -> list[str]:
    problems = []
    for number, raw in enumerate(path.read_bytes().splitlines(), start=1):
        try:
            raw.decode("ascii")
        except UnicodeDecodeError:
            shown = raw.decode("utf-8", "replace")
            problems.append(f"{path.name}:{number}: {shown}")
    return problems


class RequirementsFilesAreAsciiTests(unittest.TestCase):
    def test_there_are_requirements_files_to_check(self):
        self.assertIn(
            "requirements.txt", [path.name for path in BRIDGE.glob("requirements*.txt")]
        )

    def test_every_requirements_file_pip_reads_is_ascii(self):
        problems = []
        for path in sorted(BRIDGE.glob("requirements*.txt")):
            problems.extend(non_ascii_lines(path))
        self.assertEqual([], problems)


if __name__ == "__main__":
    unittest.main()
