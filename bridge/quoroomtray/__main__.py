import os
import webbrowser

from . import settings
from .app import run_tray
from .commands import (
    TrayCommand,
    parse_command,
    run_shortcut_command,
    shortcut_install_for,
)
from .errorlog import ErrorLog
from .guard import exit_code_after_reporting
from .language import tray_language
from .named_event import open_named_event, raise_named_event
from .named_mutex import claim_named_mutex
from .probes import StandProbes
from .second_copy import SecondCopyLine
from .shell_settings import ERROR_LOG, INSTANCE_EVENT_NAME, INSTANCE_MUTEX_NAME
from .shortcut_writer import write_shortcut_with_powershell
from .texts import TrayTexts


def run_stand_tray() -> int:
    from .shell.pystray_shell import PystrayShell

    return run_tray(
        lambda: claim_named_mutex(INSTANCE_MUTEX_NAME),
        stand_second_copy_line(),
        PystrayShell,
        StandProbes().observe,
        TrayTexts(tray_language(settings.CONFIG_FILE)),
        webbrowser.open,
        os.startfile,
        ErrorLog(ERROR_LOG),
    )


def stand_second_copy_line() -> SecondCopyLine:
    return SecondCopyLine(
        lambda: open_named_event(INSTANCE_EVENT_NAME),
        lambda: raise_named_event(INSTANCE_EVENT_NAME),
    )


def main(argv: list[str] | None = None) -> int:
    command = parse_command(argv)
    if command is TrayCommand.RUN:
        return exit_code_after_reporting(run_stand_tray, ErrorLog(ERROR_LOG))
    return run_shortcut_command(
        command,
        shortcut_install_for(command, os.environ, write_shortcut_with_powershell),
        TrayTexts(tray_language(settings.CONFIG_FILE)),
        print,
    )


if __name__ == "__main__":
    raise SystemExit(main())
