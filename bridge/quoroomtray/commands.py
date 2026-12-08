import argparse
from collections.abc import Callable, Mapping, Sequence
from enum import Enum
from types import MappingProxyType

from .shortcuts import (
    ShortcutInstall,
    ShortcutOutcome,
    ShortcutWriter,
    autostart_install,
    start_menu_install,
)
from .texts import TrayTexts

FAILURE_EXIT_CODE = 1


class TrayCommand(Enum):
    RUN = "run"
    INSTALL_AUTOSTART = "install_autostart"
    REMOVE_AUTOSTART = "remove_autostart"
    INSTALL_START_MENU = "install_start_menu"
    REMOVE_START_MENU = "remove_start_menu"


def parse_command(argv: Sequence[str] | None = None) -> TrayCommand:
    parser = argparse.ArgumentParser(prog="python -m quoroomtray")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument(
        "--install-start-menu",
        dest="command",
        action="store_const",
        const=TrayCommand.INSTALL_START_MENU,
        help="add Quoroom to the Start menu of the user",
    )
    choice.add_argument(
        "--remove-start-menu",
        dest="command",
        action="store_const",
        const=TrayCommand.REMOVE_START_MENU,
        help="remove Quoroom from the Start menu of the user",
    )
    choice.add_argument(
        "--install-autostart",
        dest="command",
        action="store_const",
        const=TrayCommand.INSTALL_AUTOSTART,
        help="start the tray when the user logs in to Windows",
    )
    choice.add_argument(
        "--remove-autostart",
        dest="command",
        action="store_const",
        const=TrayCommand.REMOVE_AUTOSTART,
        help="stop starting the tray when the user logs in to Windows",
    )
    return parser.parse_args(argv).command or TrayCommand.RUN


INSTALLING_COMMANDS = frozenset(
    {TrayCommand.INSTALL_AUTOSTART, TrayCommand.INSTALL_START_MENU}
)
MESSAGE_PREFIXES = MappingProxyType(
    {
        TrayCommand.INSTALL_AUTOSTART: "autostart",
        TrayCommand.REMOVE_AUTOSTART: "autostart",
        TrayCommand.INSTALL_START_MENU: "start_menu",
        TrayCommand.REMOVE_START_MENU: "start_menu",
    }
)
SHORTCUT_FACTORIES = MappingProxyType(
    {
        TrayCommand.INSTALL_AUTOSTART: autostart_install,
        TrayCommand.REMOVE_AUTOSTART: autostart_install,
        TrayCommand.INSTALL_START_MENU: start_menu_install,
        TrayCommand.REMOVE_START_MENU: start_menu_install,
    }
)
SUCCESSFUL_OUTCOMES = frozenset(
    {
        ShortcutOutcome.INSTALLED,
        ShortcutOutcome.REMOVED,
        ShortcutOutcome.NOT_INSTALLED,
    }
)


def outcome_key(command: TrayCommand, outcome: ShortcutOutcome) -> str:
    return f"{MESSAGE_PREFIXES[command]}.{outcome.value}"


def failure_key(command: TrayCommand) -> str:
    return f"{MESSAGE_PREFIXES[command]}.failed"


def shortcut_install_for(
    command: TrayCommand, environ: Mapping[str, str], write: ShortcutWriter
) -> ShortcutInstall:
    return SHORTCUT_FACTORIES[command](environ, write)


def run_shortcut_command(
    command: TrayCommand,
    shortcuts: ShortcutInstall,
    texts: TrayTexts,
    echo: Callable[[str], object],
) -> int:
    try:
        if command in INSTALLING_COMMANDS:
            outcome = shortcuts.install()
        else:
            outcome = shortcuts.remove()
    except OSError as failure:
        echo(texts.text(failure_key(command), detail=failure))
        return FAILURE_EXIT_CODE
    shortcut = shortcuts.shortcut
    echo(
        texts.text(
            outcome_key(command, outcome),
            shortcut=shortcut.path,
            target=shortcut.target,
        )
    )
    return 0 if outcome in SUCCESSFUL_OUTCOMES else FAILURE_EXIT_CODE
