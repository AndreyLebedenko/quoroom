"""Task tray-07: the entry point wires each shortcut flag to its own shortcut."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from quoroomtray import __main__ as entry_point
from quoroomtray import settings, shell_settings

PROGRAMS = Path("Microsoft/Windows/Start Menu/Programs")


class MainShortcutCommandTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        environment = mock.patch.dict(os.environ, {"APPDATA": directory.name})
        environment.start()
        self.addCleanup(environment.stop)
        programs = Path(directory.name) / PROGRAMS
        self.start_menu_entry = programs / "Quoroom.lnk"
        self.autostart_entry = programs / "Startup" / "Quoroom Tray.lnk"
        self.autostart_entry.parent.mkdir(parents=True)
        self.start_menu_entry.write_bytes(b"start menu")
        self.autostart_entry.write_bytes(b"autostart")

    def main(self, flag):
        with contextlib.redirect_stdout(io.StringIO()):
            return entry_point.main([flag])

    def test_remove_start_menu_removes_only_the_start_menu_entry(self):
        code = self.main("--remove-start-menu")

        self.assertEqual(0, code)
        self.assertFalse(self.start_menu_entry.exists())
        self.assertTrue(self.autostart_entry.is_file())

    def test_remove_autostart_removes_only_the_startup_entry(self):
        code = self.main("--remove-autostart")

        self.assertEqual(0, code)
        self.assertFalse(self.autostart_entry.exists())
        self.assertTrue(self.start_menu_entry.is_file())

    def test_install_start_menu_writes_the_start_menu_entry_with_the_writer(self):
        self.start_menu_entry.unlink()
        interpreter = Path(self.autostart_entry.parent, "pythonw.exe")
        interpreter.write_bytes(b"interpreter")
        patched = mock.patch.object(settings, "PYTHONW", interpreter)
        patched.start()
        self.addCleanup(patched.stop)
        written = []

        def write(shortcut):
            written.append(shortcut)
            shortcut.path.write_bytes(b"written")

        with mock.patch.object(entry_point, "write_shortcut_with_powershell", write):
            code = self.main("--install-start-menu")

        self.assertEqual(0, code)
        self.assertEqual([self.start_menu_entry], [s.path for s in written])


class StandSecondCopyLineTests(unittest.TestCase):
    def setUp(self):
        self.opened = []
        self.raised = []
        listener = object()

        def open_event(name):
            self.opened.append(name)
            return listener

        for target, replacement in (
            ("open_named_event", open_event),
            ("raise_named_event", self.raised.append),
        ):
            patched = mock.patch.object(entry_point, target, replacement)
            patched.start()
            self.addCleanup(patched.stop)
        self.listener = listener
        self.line = entry_point.stand_second_copy_line()

    def test_the_listening_side_opens_the_instance_event(self):
        listened = self.line.listen()

        self.assertIs(self.listener, listened)
        self.assertEqual([shell_settings.INSTANCE_EVENT_NAME], self.opened)

    def test_the_announcing_side_raises_the_same_instance_event(self):
        self.line.announce()

        self.assertEqual([shell_settings.INSTANCE_EVENT_NAME], self.raised)

    def test_the_two_sides_name_the_same_event(self):
        self.line.listen()
        self.line.announce()

        self.assertEqual(self.opened, self.raised)


if __name__ == "__main__":
    unittest.main()
