"""Tasks tray-04 and tray-07: the Startup and Start menu shortcuts."""

import tempfile
import unittest
from pathlib import Path

from quoroomtray import settings
from quoroomtray.shortcuts import (
    Shortcut,
    ShortcutInstall,
    ShortcutOutcome,
    autostart_install,
    autostart_shortcut,
    start_menu_folder,
    start_menu_install,
    start_menu_shortcut,
    startup_folder,
)

APPDATA = "C:\\Users\\someone\\AppData\\Roaming"
ENVIRON = {"APPDATA": APPDATA}


class RecordingWriter:
    def __init__(self, failure: OSError | None = None):
        self.failure = failure
        self.written: list[Shortcut] = []

    def __call__(self, shortcut: Shortcut) -> None:
        if self.failure is not None:
            raise self.failure
        self.written.append(shortcut)
        shortcut.path.write_bytes(b"shortcut")


class ShortcutInstallTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name) / "Programs"
        self.target = Path(directory.name) / "pythonw.exe"
        self.target.write_bytes(b"interpreter")
        self.writer = RecordingWriter()
        self.shortcut = Shortcut(
            self.folder / "Quoroom.lnk",
            self.target,
            "-m quoroomtray",
            Path(directory.name) / "bridge",
            "Start the Quoroom tray",
            Path(directory.name) / "Quoroom.ico",
        )
        self.install = ShortcutInstall(self.shortcut, self.writer)

    def test_install_hands_the_whole_shortcut_to_the_writer(self):
        outcome = self.install.install()

        self.assertEqual(ShortcutOutcome.INSTALLED, outcome)
        self.assertEqual([self.shortcut], self.writer.written)

    def test_install_creates_the_folder_when_it_is_missing(self):
        self.install.install()

        self.assertTrue(self.shortcut.path.is_file())

    def test_install_over_an_existing_shortcut_writes_it_again(self):
        self.install.install()

        outcome = self.install.install()

        self.assertEqual(ShortcutOutcome.INSTALLED, outcome)
        self.assertEqual(2, len(self.writer.written))

    def test_install_without_the_interpreter_writes_nothing(self):
        self.target.unlink()

        outcome = self.install.install()

        self.assertEqual(ShortcutOutcome.TARGET_MISSING, outcome)
        self.assertEqual([], self.writer.written)
        self.assertFalse(self.folder.exists())

    def test_a_writer_failure_reaches_the_caller(self):
        failing = ShortcutInstall(self.shortcut, RecordingWriter(OSError("no COM")))

        with self.assertRaises(OSError):
            failing.install()

    def test_remove_deletes_the_shortcut(self):
        self.install.install()

        outcome = self.install.remove()

        self.assertEqual(ShortcutOutcome.REMOVED, outcome)
        self.assertFalse(self.shortcut.path.exists())

    def test_remove_leaves_every_other_file_of_the_folder(self):
        self.install.install()
        neighbour = self.folder / "Another program.lnk"
        neighbour.write_bytes(b"not ours")

        self.install.remove()

        self.assertTrue(neighbour.is_file())

    def test_remove_without_a_shortcut_is_not_an_error(self):
        outcome = self.install.remove()

        self.assertEqual(ShortcutOutcome.NOT_INSTALLED, outcome)

    def test_remove_does_not_need_the_interpreter(self):
        self.install.install()
        self.target.unlink()

        self.assertEqual(ShortcutOutcome.REMOVED, self.install.remove())

    def test_the_shortcut_is_exposed_for_the_report(self):
        self.assertEqual(self.shortcut, self.install.shortcut)


class AutostartShortcutTests(unittest.TestCase):
    def setUp(self):
        self.shortcut = autostart_shortcut(ENVIRON)

    def test_it_lives_in_the_startup_folder_of_the_user_profile(self):
        self.assertEqual(
            Path(APPDATA) / "Microsoft/Windows/Start Menu/Programs/Startup",
            startup_folder(ENVIRON),
        )
        self.assertEqual(startup_folder(ENVIRON), self.shortcut.path.parent)

    def test_it_runs_the_tray_module_under_pythonw_of_the_project_environment(self):
        self.assertEqual(
            settings.BRIDGE_DIR / ".venv" / "Scripts" / "pythonw.exe",
            self.shortcut.target,
        )
        self.assertEqual("-m quoroomtray", self.shortcut.arguments)

    def test_it_starts_in_bridge_so_the_module_and_its_config_resolve(self):
        self.assertEqual(settings.BRIDGE_DIR, self.shortcut.working_directory)
        self.assertTrue((settings.BRIDGE_DIR / "quoroomtray").is_dir())

    def test_the_module_named_in_the_arguments_is_the_package_that_exists(self):
        module = self.shortcut.arguments.split()[-1]

        self.assertTrue((settings.BRIDGE_DIR / module / "__main__.py").is_file())

    def test_the_file_name_is_the_key_of_the_startup_apps_disabled_switch(self):
        self.assertEqual("Quoroom Tray.lnk", self.shortcut.path.name)

    def test_its_icon_is_a_file_of_the_package(self):
        self.assertEqual(
            settings.BRIDGE_DIR / "quoroomtray" / "art" / "Quoroom.ico",
            self.shortcut.icon,
        )
        self.assertTrue(self.shortcut.icon.is_file())


class StartMenuShortcutTests(unittest.TestCase):
    def setUp(self):
        self.shortcut = start_menu_shortcut(ENVIRON)

    def test_it_lives_in_the_programs_folder_of_the_user_start_menu(self):
        self.assertEqual(
            Path(APPDATA) / "Microsoft/Windows/Start Menu/Programs",
            start_menu_folder(ENVIRON),
        )
        self.assertEqual(start_menu_folder(ENVIRON), self.shortcut.path.parent)

    def test_it_is_not_in_the_startup_folder_so_disabling_autostart_leaves_it(self):
        self.assertNotEqual(startup_folder(ENVIRON), self.shortcut.path.parent)
        self.assertEqual(startup_folder(ENVIRON).parent, self.shortcut.path.parent)

    def test_the_entry_is_named_quoroom(self):
        self.assertEqual("Quoroom.lnk", self.shortcut.path.name)

    def test_it_has_its_own_description(self):
        self.assertTrue(self.shortcut.description)
        self.assertNotEqual(
            autostart_shortcut(ENVIRON).description, self.shortcut.description
        )


class SharedTargetTests(unittest.TestCase):
    def setUp(self):
        self.autostart = autostart_shortcut(ENVIRON)
        self.start_menu = start_menu_shortcut(ENVIRON)

    def test_both_shortcuts_start_the_same_interpreter(self):
        self.assertEqual(self.autostart.target, self.start_menu.target)

    def test_both_shortcuts_pass_the_same_arguments(self):
        self.assertEqual(self.autostart.arguments, self.start_menu.arguments)

    def test_both_shortcuts_start_in_the_same_working_directory(self):
        self.assertEqual(
            self.autostart.working_directory, self.start_menu.working_directory
        )

    def test_both_shortcuts_carry_the_same_icon(self):
        self.assertEqual(self.autostart.icon, self.start_menu.icon)

    def test_only_the_folder_name_and_description_differ(self):
        differing = {
            field
            for field in Shortcut.__dataclass_fields__
            if getattr(self.autostart, field) != getattr(self.start_menu, field)
        }

        self.assertEqual({"path", "description"}, differing)


class FactoryTests(unittest.TestCase):
    def test_the_autostart_install_holds_the_startup_shortcut(self):
        install = autostart_install(ENVIRON, RecordingWriter())

        self.assertEqual(autostart_shortcut(ENVIRON), install.shortcut)

    def test_the_start_menu_install_holds_the_start_menu_shortcut(self):
        install = start_menu_install(ENVIRON, RecordingWriter())

        self.assertEqual(start_menu_shortcut(ENVIRON), install.shortcut)


if __name__ == "__main__":
    unittest.main()
