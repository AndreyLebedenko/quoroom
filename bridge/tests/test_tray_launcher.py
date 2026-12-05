"""Task tray-05: the one-click launcher starts the same tray as the Startup shortcut."""

import re
import unittest

from quoroomtray import autostart, settings

LAUNCHER = settings.BRIDGE_DIR / "start_tray.bat"


class TrayLauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.source = LAUNCHER.read_text(encoding="ascii")
        except (OSError, UnicodeDecodeError):
            cls.source = ""

    def test_the_launcher_lives_next_to_the_environment_it_starts(self):
        self.assertTrue(LAUNCHER.is_file())
        self.assertIn("@echo off", self.source)

    def test_the_launcher_starts_the_interpreter_the_autostart_shortcut_starts(self):
        relative = re.search(r'%~dp0([^"]*pythonw\.exe)', self.source)

        self.assertIsNotNone(relative, self.source)
        self.assertEqual(
            settings.PYTHONW, LAUNCHER.parent / relative.group(1).lstrip("\\")
        )

    def test_the_launcher_runs_the_tray_module_with_the_shortcut_arguments(self):
        self.assertIn(settings.AUTOSTART_ARGUMENTS, self.source)

    def test_the_launcher_does_not_wait_for_the_tray(self):
        self.assertIn('start "" "%PYTHONW%"', self.source)

    def test_the_launcher_changes_to_its_own_folder_before_starting_the_tray(self):
        change_directory = 'cd /d "%~dp0"'
        start_tray = 'start "" "%PYTHONW%"'

        self.assertIn(change_directory, self.source)
        self.assertLess(
            self.source.index(change_directory), self.source.index(start_tray)
        )

    def test_the_launcher_folder_is_the_working_directory_of_the_autostart_shortcut(
        self,
    ):
        shortcut = autostart.stand_shortcut({"APPDATA": "unused"})

        self.assertEqual(shortcut.working_directory, LAUNCHER.parent)

    def test_the_launcher_sets_no_pythonpath_for_the_tray_and_its_children(self):
        self.assertNotIn("PYTHONPATH", self.source.upper())


if __name__ == "__main__":
    unittest.main()
