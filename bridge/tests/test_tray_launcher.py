"""Task tray-05: the one-click launcher starts the same tray as the Startup shortcut."""

import re
import unittest

from quoroomtray import settings, shortcuts

LAUNCHER = settings.BRIDGE_DIR / "start_tray.bat"
COMMENT_LINE = re.compile(r"^@?(rem(\s|$)|::)", re.IGNORECASE)
CHANGE_TO_OWN_FOLDER = 'cd /d "%~dp0"'
INTERPRETER_ASSIGNMENT = re.compile(r'^set "PYTHONW=%~dp0([^"]*pythonw\.exe)"$')


def executable_lines(source):
    stripped = (line.strip() for line in source.splitlines())
    return [line for line in stripped if line and not COMMENT_LINE.match(line)]


def line_index(lines, wanted):
    folded = [line.casefold() for line in lines]
    return folded.index(wanted.casefold()) if wanted.casefold() in folded else None


class TrayLauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            source = LAUNCHER.read_text(encoding="ascii")
        except (OSError, UnicodeDecodeError):
            source = ""
        cls.lines = executable_lines(source)

    def start_indexes(self):
        return [
            i for i, x in enumerate(self.lines) if x.casefold().startswith("start ")
        ]

    def start_index(self):
        indexes = self.start_indexes()
        return indexes[0] if len(indexes) == 1 else None

    def start_tokens(self):
        index = self.start_index()
        return [] if index is None else self.lines[index].split()

    def test_the_launcher_lives_next_to_the_environment_it_starts(self):
        self.assertTrue(LAUNCHER.is_file())
        self.assertEqual(["@echo off"], self.lines[:1])

    def test_the_launcher_starts_the_interpreter_the_autostart_shortcut_starts(self):
        assignments = [m for x in self.lines if (m := INTERPRETER_ASSIGNMENT.match(x))]

        self.assertEqual(1, len(assignments), self.lines)
        self.assertEqual(
            settings.PYTHONW, LAUNCHER.parent / assignments[0].group(1).lstrip("\\")
        )

    def test_the_launcher_runs_the_tray_module_with_the_shortcut_arguments(self):
        self.assertEqual(settings.AUTOSTART_ARGUMENTS.split(), self.start_tokens()[3:])

    def test_the_launcher_starts_exactly_one_program(self):
        self.assertEqual(1, len(self.start_indexes()), self.lines)

    def test_the_launcher_starts_the_interpreter_it_resolved_without_waiting(self):
        self.assertEqual(["start", '""', '"%PYTHONW%"'], self.start_tokens()[:3])

    def test_the_launcher_changes_to_its_own_folder_before_starting_the_tray(self):
        change = line_index(self.lines, CHANGE_TO_OWN_FOLDER)
        start = self.start_index()

        self.assertIsNotNone(change, self.lines)
        self.assertIsNotNone(start, self.lines)
        self.assertLess(change, start)

    def test_the_launcher_folder_is_the_working_directory_of_the_autostart_shortcut(
        self,
    ):
        shortcut = shortcuts.autostart_shortcut({"APPDATA": "unused"})

        self.assertEqual(shortcut.working_directory, LAUNCHER.parent)

    def test_the_launcher_sets_no_pythonpath_for_the_tray_and_its_children(self):
        self.assertEqual([], [x for x in self.lines if "PYTHONPATH" in x.upper()])


class ExecutableLinesTests(unittest.TestCase):
    def test_comment_and_blank_lines_are_not_executable(self):
        source = "@echo off\r\n\r\n  REM note\r\n@rem note\r\n:: note\r\n  cd /d x\r\n"

        self.assertEqual(["@echo off", "cd /d x"], executable_lines(source))

    def test_a_command_that_only_starts_with_the_letters_rem_is_executable(self):
        self.assertEqual(["remove x"], executable_lines("remove x\r\n"))


if __name__ == "__main__":
    unittest.main()
