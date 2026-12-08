from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from . import settings


class ShortcutOutcome(Enum):
    INSTALLED = "installed"
    REMOVED = "removed"
    NOT_INSTALLED = "not_installed"
    TARGET_MISSING = "target_missing"


@dataclass(frozen=True)
class Shortcut:
    path: Path
    target: Path
    arguments: str
    working_directory: Path
    description: str
    icon: Path


ShortcutWriter = Callable[[Shortcut], None]


def startup_folder(environ: Mapping[str, str]) -> Path:
    return Path(environ["APPDATA"]) / settings.STARTUP_FOLDER_UNDER_APPDATA


def start_menu_folder(environ: Mapping[str, str]) -> Path:
    return Path(environ["APPDATA"]) / settings.START_MENU_FOLDER_UNDER_APPDATA


def tray_shortcut(folder: Path, file_name: str, description: str) -> Shortcut:
    return Shortcut(
        folder / file_name,
        settings.PYTHONW,
        settings.AUTOSTART_ARGUMENTS,
        settings.BRIDGE_DIR,
        description,
        settings.AUTOSTART_ICON,
    )


def autostart_shortcut(environ: Mapping[str, str]) -> Shortcut:
    return tray_shortcut(
        startup_folder(environ),
        settings.AUTOSTART_SHORTCUT_NAME,
        settings.AUTOSTART_DESCRIPTION,
    )


def start_menu_shortcut(environ: Mapping[str, str]) -> Shortcut:
    return tray_shortcut(
        start_menu_folder(environ),
        settings.START_MENU_SHORTCUT_NAME,
        settings.START_MENU_DESCRIPTION,
    )


class ShortcutInstall:
    def __init__(self, shortcut: Shortcut, write: ShortcutWriter):
        self._shortcut = shortcut
        self._write = write

    @property
    def shortcut(self) -> Shortcut:
        return self._shortcut

    def install(self) -> ShortcutOutcome:
        if not self._shortcut.target.is_file():
            return ShortcutOutcome.TARGET_MISSING
        self._shortcut.path.parent.mkdir(parents=True, exist_ok=True)
        self._write(self._shortcut)
        return ShortcutOutcome.INSTALLED

    def remove(self) -> ShortcutOutcome:
        try:
            self._shortcut.path.unlink()
        except FileNotFoundError:
            return ShortcutOutcome.NOT_INSTALLED
        return ShortcutOutcome.REMOVED


def autostart_install(
    environ: Mapping[str, str], write: ShortcutWriter
) -> ShortcutInstall:
    return ShortcutInstall(autostart_shortcut(environ), write)


def start_menu_install(
    environ: Mapping[str, str], write: ShortcutWriter
) -> ShortcutInstall:
    return ShortcutInstall(start_menu_shortcut(environ), write)
