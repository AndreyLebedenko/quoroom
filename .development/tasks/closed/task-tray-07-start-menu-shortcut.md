# Task: start the tray from the Start menu

Status: Completed 2026-12-08. Implemented in `c1624cc`, reviewed by
opencode in three rounds (accept, no blocking findings; one accepted
residual: a signal raised while one tray exits and the next starts within
the same 0.75 s may be lost, costing only the notice). Manual handoff run
and accepted by the owner on 2026-12-08, recorded in `VERIFICATION.md`.
Story: story-tray-start-menu.md

## Summary

- A per-user Start menu shortcut `Quoroom.lnk` in
  `%APPDATA%\Microsoft\Windows\Start Menu\Programs`: target
  `bridge/.venv/Scripts/pythonw.exe`, arguments `-m quoroomtray`, working
  directory `bridge/`, the Quoroom icon (`settings.AUTOSTART_ICON`), a
  description. Same target, arguments, working directory and icon as the
  autostart shortcut; only the folder, the file name and the description
  differ.
- Own commands, independent of autostart (story Q1):
  `python -m quoroomtray --install-start-menu` and `--remove-start-menu`,
  mutually exclusive with the autostart flags. Outcomes and messages as for
  autostart: installed, removed, nothing to remove, interpreter missing
  (refuses), failed - in `messages/en.json` and `messages/ru.json`.
- Reuse `Shortcut`, the shortcut writer and the install/remove logic of
  `autostart.py`; do not copy them. Today the install/remove class is named
  `Autostart`, but nothing in it is about autostart except the shortcut it is
  given - a generic name and two factories (Startup folder, Start menu) are
  the expected shape. The autostart behaviour and messages do not change.
- A second start while the tray runs tells the owner so (story Q2, scenario
  3). Today the second copy finds the named mutex taken and returns 0 in
  silence (`run_tray`). The tray's notifications go through the running
  pystray icon (`view.notify`), which the second copy does not have; Q5
  decides how.
- Docs: `README.md` and `README.ru.md`, the "Tray icon" section: the Start
  menu commands come before the autostart ones (starting by hand is the
  more common need); `start_tray.bat` stays documented until task 09.
- `docs/VERIFICATION.md`: the manual handoff, below.

## Decision

- **Q5: how the second copy delivers "Quoroom is already running" -
  option (a), decided by the owner on 2026-12-08.** The second copy signals
  the running tray and exits; the running tray shows the notification from
  its own icon. The kind of signal (named event or another) is the
  developer's choice within this; it must be testable behind a seam, and a
  missed or failed signal must not disturb the running tray. The options
  that were weighed:
  a) The second copy signals the running tray (for example a named event
     the running tray waits on) and exits; the running tray shows the
     notification from its own icon. The balloon comes from the icon itself,
     so it also answers "where is it" when the icon sits in the tray
     overflow. Costs: a small cross-process signal and a waiting thread in
     the tray, both testable behind seams.
  b) The second copy shows the notification itself through a short-lived
     pystray icon of its own: a second Quoroom icon flashes in the tray and
     disappears; the notification comes from an icon that is gone.
  c) The second copy shows a small dialog (as the Jarvis launcher does with
     "Launcher is already running"): certain to be seen, but a window to
     close instead of a notification.

## Boundary

- `autostart.py` (or its generic successor), `commands.py`, `settings.py`,
  `__main__.py`, `app.py` and the shell only as far as Q5 needs,
  `messages/*.json`, their tests.
- `README.md`, `README.ru.md`, `docs/VERIFICATION.md`.
- Not here: the process icon (task 08), removing `start_tray.bat` (task 09),
  any executable of our own (story Q4).

## Acceptance criteria

- The Start menu shortcut and the autostart shortcut share interpreter,
  arguments, working directory and icon - pinned by a test that fails if
  one changes without the other.
- The autostart shortcut keeps the file name `Quoroom Tray.lnk` - pinned by
  a test (Windows keys the Startup apps Disabled switch by that name; a
  rename silently re-enables autostart).
- Install writes into the Start menu folder (tested against a temporary
  folder); install refuses when the interpreter is missing; remove deletes
  the shortcut and reports when there was none; each outcome has its exit
  code and message in both languages.
- The flags are mutually exclusive with each other and with the autostart
  flags.
- A second start while the tray runs makes the running tray show "Quoroom
  is already running" (both languages) from its own icon, and the second
  copy exits; the running tray keeps its state and polling. Tested behind
  seams, no test starts a real tray.
- `unittest`, `node --test`, `ruff check`, `ruff format --check` green; the
  handoff is prepared.

## Manual handoff (to prepare in `docs/VERIFICATION.md`)

1. `--install-start-menu`, then Win, type "Quoroom": an entry "Quoroom" with
   the Quoroom icon; Enter starts the tray (story scenario 1). Screenshot of
   the search result.
2. With autostart removed: the same (scenario 2).
3. Tray running, start "Quoroom" from the Start menu again: the running
   tray shows "Quoroom is already running", including when its icon sits in
   the tray overflow; one tray icon remains (scenario 3).
4. Pin "Quoroom" to Start and to the taskbar; each starts the tray
   (scenario 4).
5. Switch autostart to Disabled in Startup apps; run `--install-autostart`
   again; reopen Startup apps: record whether the entry stayed Disabled.
   If Windows re-enabled it, stop and report - the story requires the
   command not to re-enable autostart behind the owner's back (scenario 6).
6. `--remove-start-menu`: the entry is gone from the Start menu; a second
   run says there was nothing to remove.
