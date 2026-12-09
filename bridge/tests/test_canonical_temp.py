from __future__ import annotations

import ctypes
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.canonical_temp import canonical, temporary_root


def short_form(path: Path) -> Path | None:
    buffer = ctypes.create_unicode_buffer(1024)
    length = ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, 1024)
    return Path(buffer.value) if length else None


class CanonicalTempTests(unittest.TestCase):
    def test_a_temporary_root_exists_until_the_test_ends(self):
        root = temporary_root(self)

        self.assertTrue(root.is_dir())

    def test_a_temporary_root_is_removed_after_the_test(self):
        class Inner(unittest.TestCase):
            root: Path

            def runTest(self):
                Inner.root = temporary_root(self)

        Inner().run()

        self.assertFalse(Inner.root.exists())

    @unittest.skipUnless(os.name == "nt", "8.3 short names exist only on Windows")
    def test_a_windows_short_name_is_expanded_to_the_long_name(self):
        with tempfile.TemporaryDirectory(prefix="a-long-directory-name-") as name:
            long_form = Path(name).resolve()
            short = short_form(long_form)
            if short is None or short == long_form:
                self.skipTest("8.3 short names are not enabled on this volume")

            self.assertEqual(canonical(short), long_form)

    @unittest.skipUnless(os.name == "nt", "8.3 short names exist only on Windows")
    def test_a_root_made_under_a_short_temp_comes_back_in_the_long_form(self):
        with tempfile.TemporaryDirectory(prefix="a-long-directory-name-") as name:
            long_parent = Path(name).resolve()
            short_parent = short_form(long_parent)
            if short_parent is None or short_parent == long_parent:
                self.skipTest("8.3 short names are not enabled on this volume")

            with mock.patch.object(tempfile, "tempdir", str(short_parent)):
                root = temporary_root(self)

            self.assertEqual(root.parent, long_parent)
