"""Tasks tray-04 and tray-07: the command line of the tray and the shortcut reports."""

import contextlib
import io
import itertools
import tempfile
import unittest
from pathlib import Path

from quoroomtray.commands import (
    MESSAGE_PREFIXES,
    TrayCommand,
    failure_key,
    outcome_key,
    parse_command,
    run_shortcut_command,
    shortcut_install_for,
)
from quoroomtray.shortcuts import Shortcut, ShortcutInstall, ShortcutOutcome
from quoroomtray.texts import TrayTexts

FLAGS = {
    "--install-autostart": TrayCommand.INSTALL_AUTOSTART,
    "--remove-autostart": TrayCommand.REMOVE_AUTOSTART,
    "--install-start-menu": TrayCommand.INSTALL_START_MENU,
    "--remove-start-menu": TrayCommand.REMOVE_START_MENU,
}
SHORTCUT_COMMANDS = tuple(FLAGS.values())


class ParseCommandTests(unittest.TestCase):
    def parse_quietly(self, argv):
        with contextlib.redirect_stderr(io.StringIO()):
            return parse_command(argv)

    def test_no_arguments_run_the_tray(self):
        self.assertEqual(TrayCommand.RUN, parse_command([]))

    def test_every_flag_gives_its_own_command(self):
        for flag, command in FLAGS.items():
            with self.subTest(flag=flag):
                self.assertEqual(command, parse_command([flag]))

    def test_no_two_flags_are_accepted_together(self):
        for first, second in itertools.permutations(FLAGS, 2):
            with self.subTest(first=first, second=second):
                with self.assertRaises(SystemExit) as refused:
                    self.parse_quietly([first, second])

                self.assertEqual(2, refused.exception.code)

    def test_an_unknown_flag_is_refused_rather_than_starting_the_tray(self):
        for flag in ("--install-autostrat", "--install-startmenu"):
            with self.subTest(flag=flag):
                with self.assertRaises(SystemExit) as refused:
                    self.parse_quietly([flag])

                self.assertEqual(2, refused.exception.code)


class FakeWriter:
    def __init__(self, failure: OSError | None = None):
        self.failure = failure

    def __call__(self, shortcut: Shortcut) -> None:
        if self.failure is not None:
            raise self.failure
        shortcut.path.write_bytes(b"shortcut")


INSTALL_AND_REMOVE = {
    "autostart": (
        TrayCommand.INSTALL_AUTOSTART,
        TrayCommand.REMOVE_AUTOSTART,
        {
            "installed": "Autostart installed: {path}",
            "removed": "Autostart removed: {path}",
            "failed": "Autostart failed: COM refused",
        },
    ),
    "start_menu": (
        TrayCommand.INSTALL_START_MENU,
        TrayCommand.REMOVE_START_MENU,
        {
            "installed": "Start menu entry installed: {path}",
            "removed": "Start menu entry removed: {path}",
            "failed": "Start menu entry failed: COM refused",
        },
    ),
}


class ShortcutCommandTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.target = root / "pythonw.exe"
        self.target.write_bytes(b"interpreter")
        self.shortcut = Shortcut(
            root / "Folder" / "Quoroom.lnk",
            self.target,
            "-m quoroomtray",
            root,
            "Quoroom tray launcher",
            root / "Quoroom.ico",
        )
        self.echoed: list[str] = []

    def run_command(self, command, language="en", writer=None):
        shortcuts = ShortcutInstall(self.shortcut, writer or FakeWriter())
        return run_shortcut_command(
            command, shortcuts, TrayTexts(language), self.echoed.append
        )

    def test_install_succeeds_and_names_the_shortcut(self):
        for name, (install, _, wording) in INSTALL_AND_REMOVE.items():
            with self.subTest(command=name):
                self.shortcut.path.unlink(missing_ok=True)
                self.echoed.clear()

                code = self.run_command(install)

                self.assertEqual(0, code)
                self.assertEqual(
                    [wording["installed"].format(path=self.shortcut.path)],
                    self.echoed,
                )

    def test_remove_succeeds_and_names_the_shortcut(self):
        for name, (install, remove, wording) in INSTALL_AND_REMOVE.items():
            with self.subTest(command=name):
                self.run_command(install)
                self.echoed.clear()

                code = self.run_command(remove)

                self.assertEqual(0, code)
                self.assertEqual(
                    [wording["removed"].format(path=self.shortcut.path)], self.echoed
                )
                self.assertFalse(self.shortcut.path.exists())

    def test_removing_what_was_never_installed_still_succeeds_and_says_so(self):
        for name, (_, remove, _) in INSTALL_AND_REMOVE.items():
            with self.subTest(command=name):
                self.echoed.clear()

                code = self.run_command(remove)

                self.assertEqual(0, code)
                self.assertIn("nothing to remove", self.echoed[0])

    def test_a_missing_interpreter_fails_and_names_it(self):
        self.target.unlink()
        for name, (install, _, _) in INSTALL_AND_REMOVE.items():
            with self.subTest(command=name):
                self.echoed.clear()

                code = self.run_command(install)

                self.assertEqual(1, code)
                self.assertIn(str(self.target), self.echoed[0])
                self.assertFalse(self.shortcut.path.exists())

    def test_a_writer_failure_fails_and_reports_its_detail(self):
        for name, (install, _, wording) in INSTALL_AND_REMOVE.items():
            with self.subTest(command=name):
                self.echoed.clear()

                code = self.run_command(
                    install, writer=FakeWriter(OSError("COM refused"))
                )

                self.assertEqual(1, code)
                self.assertEqual([wording["failed"]], self.echoed)

    def test_the_report_is_in_the_tray_language(self):
        for command in (
            TrayCommand.REMOVE_AUTOSTART,
            TrayCommand.REMOVE_START_MENU,
        ):
            with self.subTest(command=command):
                self.echoed.clear()
                key = outcome_key(command, ShortcutOutcome.NOT_INSTALLED)

                self.run_command(command, language="ru")

                russian = TrayTexts("ru").text(key, shortcut=self.shortcut.path)
                english = TrayTexts("en").text(key, shortcut=self.shortcut.path)
                self.assertEqual([russian], self.echoed)
                self.assertNotEqual(english, russian)

    def test_every_outcome_and_failure_of_every_command_has_a_message_in_both_languages(
        self,
    ):
        for command in SHORTCUT_COMMANDS:
            for language in ("en", "ru"):
                for key in (
                    *(outcome_key(command, outcome) for outcome in ShortcutOutcome),
                    failure_key(command),
                ):
                    with self.subTest(command=command, language=language, key=key):
                        text = TrayTexts(language).text(
                            key,
                            shortcut=self.shortcut.path,
                            target=self.target,
                            detail="detail",
                        )
                        self.assertTrue(text)

    def test_the_start_menu_messages_do_not_speak_of_autostart(self):
        for language in ("en", "ru"):
            for outcome in ShortcutOutcome:
                with self.subTest(language=language, outcome=outcome):
                    key = outcome_key(TrayCommand.INSTALL_START_MENU, outcome)
                    text = TrayTexts(language).text(
                        key, shortcut=self.shortcut.path, target=self.target
                    )

                    self.assertNotIn("utostart", text)
                    self.assertNotIn("втозапуск", text)

    def test_every_shortcut_command_has_a_message_prefix(self):
        self.assertEqual(set(SHORTCUT_COMMANDS), set(MESSAGE_PREFIXES))


class ShortcutInstallForTests(unittest.TestCase):
    ENVIRON = {"APPDATA": "C:\\Users\\someone\\AppData\\Roaming"}

    def shortcut_name(self, command):
        return shortcut_install_for(
            command, self.ENVIRON, FakeWriter()
        ).shortcut.path.name

    def test_the_autostart_commands_work_on_the_startup_shortcut(self):
        for command in (TrayCommand.INSTALL_AUTOSTART, TrayCommand.REMOVE_AUTOSTART):
            with self.subTest(command=command):
                self.assertEqual("Quoroom Tray.lnk", self.shortcut_name(command))

    def test_the_start_menu_commands_work_on_the_start_menu_shortcut(self):
        for command in (
            TrayCommand.INSTALL_START_MENU,
            TrayCommand.REMOVE_START_MENU,
        ):
            with self.subTest(command=command):
                self.assertEqual("Quoroom.lnk", self.shortcut_name(command))


if __name__ == "__main__":
    unittest.main()
