from __future__ import annotations

import tempfile
import unittest
from pathlib import Path


def canonical(path: str | Path) -> Path:
    return Path(path).resolve()


def temporary_root(case: unittest.TestCase) -> Path:
    temporary = tempfile.TemporaryDirectory()
    case.addCleanup(temporary.cleanup)
    return canonical(temporary.name)
