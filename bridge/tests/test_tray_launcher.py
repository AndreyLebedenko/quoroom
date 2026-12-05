"""Task tray-05: the one-click launcher starts the same tray as the Startup shortcut."""

import re
import unittest

from quoroomtray import settings

LAUNCHER = settings.BRIDGE_DIR / "start_tray.bat"


class TrayLauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.source = LAUNCHER.read_text(encoding="ascii")
        except (OSError, UnicodeDecodeError):
            cls.source = ""

    def test_the_launcher_lives_next_to_the_environment_it_starts(self):
        self.assertEqual(settings.BRIDGE_DIR, LAUNCHER.parent)
        self.assertIn("@echo off", self.source)

    def test_the_launcher_starts_the_interpreter_the_autostart_shortcut_starts(self):
        relative = re.search(r'%~dp0(\\[^"]*pythonw\.exe)', self.source)

        self.assertIsNotNone(relative, self.source)
        self.assertEqual(
            settings.PYTHONW, LAUNCHER.parent / relative.group(1).lstrip("\\")
        )

    def test_the_launcher_runs_the_tray_module_with_the_shortcut_arguments(self):
        self.assertIn(settings.AUTOSTART_ARGUMENTS, self.source)

    def test_the_launcher_does_not_wait_for_the_tray(self):
        self.assertIn('start "" "%PYTHONW%"', self.source)

    def test_the_launcher_does_not_depend_on_the_current_directory(self):
        self.assertIn('set "PYTHONPATH=%~dp0"', self.source)


if __name__ == "__main__":
    unittest.main()
