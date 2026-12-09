# Story: start the tray from the Start menu

**Status:** Completed 2026-12-09, merged to `master`. Tasks 07 and 09 done; task 08
not needed (the Processes tab already shows "Quoroom"). The live check of
task 07 was accepted by the owner as a whole, without notes per item.

## User-facing goal

The owner closed the tray with Exit (or never enabled autostart) and wants it
back. By analogy with every other Windows program, they press Win, type
"Quoroom" and press Enter. Today nothing is found: the only shortcut the
project writes is `Quoroom Tray.lnk` in the Startup folder, and the Start
menu does not list the Startup folder (`Get-StartApps` knows no Quoroom,
checked 2026-12-08). The owner's next move, also by analogy ("it started by
itself, so it lives in autostart"), is Task Manager -> Startup apps. There the
tray is an anonymous `pythonw` grouped with any other venv `pythonw` (Jarvis
on the owner's machine), it cannot be started from that window, and "Open
file location" opens `bridge\.venv\Scripts\` with `pythonw.exe` in it. The
owner never learns how to start Quoroom.

After this story: "Quoroom" with the Quoroom icon is in the Start menu,
found by search, can be pinned to Start or the taskbar, and starts the tray.

## Questions the owner asks while using it

The design and the acceptance criteria answer these, not "is the shortcut
written":

- How do I start Quoroom again? - Start menu search finds "Quoroom".
- Did it start? - The tray icon appears; if a tray is already running, the
  owner must not be left guessing (Q2).
- Which entry is Quoroom? - name "Quoroom" and the Quoroom icon, not
  `pythonw` / Python.
- How do I get rid of it? - one command removes it, as for autostart.

## Scenarios, simple to complex

1. Tray closed with Exit. Win, "Quoroom", Enter: the icon appears and shows
   the stand's state as usual.
2. Autostart never installed. The same as 1: the Start menu shortcut does
   not depend on autostart.
3. Tray already running, the owner starts it from the Start menu. Today the
   second copy exits silently (named mutex, `run_tray` returns 0) - see Q2.
4. The owner pins "Quoroom" to Start or to the taskbar and starts it from
   there: same as 1.
5. The repository moved or `bridge/.venv` is gone. Installing refuses
   (`TARGET_MISSING`, as autostart does); an already written shortcut points
   at nothing and the remove command deletes it.
6. The owner switched autostart to Disabled in Startup apps. After the next
   login the tray does not start by itself; the Start menu still starts it.
   Running `--install-autostart` again must not turn autostart back on
   behind the owner's back (Q1, to verify).

## Depends on

`feat/tray-icon-and-launcher` (task-tray-05, In Progress, not merged into
master on 2026-12-08): the icon sources `bridge/quoroomtray/art/Quoroom.ico`
and `IconLocation` passed through the shortcut writer. This story reuses that
writer and that icon; it starts after task-tray-05 is merged.

The icon is drawn by the owner to allow several colours later: one flat
colour on transparency, built from separate shapes (a "Q" and four bars
around it), so each shape can take its own colour - for example the tray's
state colours - without redrawing the logo. This story uses it as is.

## Decisions (owner, 2026-12-08)

- **Q1: how the shortcut is installed - own commands.**
  `--install-start-menu` / `--remove-start-menu`, independent of autostart
  (scenario 2). The README's tray section lists them before the autostart
  commands, because starting by hand is the more common need.
  Owner's note: to stop autostart, a person usually does not remove it but
  switches it to Disabled in Startup apps (Task Manager or Settings). Facts
  checked 2026-12-08: Windows keeps that switch outside the shortcut, in
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder`,
  one value per shortcut file name (`Quoroom Tray.lnk` = `02 ...` enabled;
  a disabled entry reads `03` followed by a timestamp). Consequences for
  this story:
  - the autostart shortcut keeps its file name `Quoroom Tray.lnk`: a renamed
    shortcut is a new entry, and an owner's Disabled is silently lost, so
    autostart comes back on;
  - not verified yet, belongs to the manual handoff: whether rewriting the
    shortcut under the same name (`--install-autostart` again) keeps a
    Disabled entry disabled;
  - the Start menu shortcut does not live in the Startup folder and is not
    affected by the switch: a disabled autostart still leaves Quoroom
    startable from the Start menu.
- **Q2: a second start while the tray runs - a notification.** The second
  copy shows a system notification "Quoroom is already running" and exits;
  today it exits silently and the owner, whose icon may sit in the tray
  overflow, cannot tell whether anything happened.
- **Q3: `bridge/start_tray.bat` - removed, but only after the Start menu
  shortcut is verified live.** Removal is the last task of this story,
  together with the README lines and handoff items that mention the `.bat`;
  until then there must be no moment with no way to start the tray by hand.

- **Q4: telling Quoroom apart in Task Manager - the Quoroom icon on the
  running process, no executable of our own.** Background: Task Manager
  names a process and a Startup entry by the executable's version info, so
  the tray is "Python" / `pythonw` everywhere. On the Processes tab it draws
  an app group with the icon of the app's window: Jarvis does this with
  `iconbitmap(...)` on its tkinter window and shows its own icon, still
  under the name "Python (2)". The owner
  accepts the same: the name stays Python, the Quoroom icon makes the
  process recognisable by eye.
  - Mechanism: give the tray's window the Quoroom icon (`WM_SETICON`, big
    and small). pystray's win32 backend creates a hidden window
    (`Icon._hwnd`, a private attribute) whose window class has no icon.
    Evidence that a hidden window is enough: on 2026-12-08 only the Jarvis
    launcher was running, sitting in the tray, and Task Manager showed its
    icon. That launcher's only window is a withdrawn (hidden) tkinter root
    with `iconbitmap` (`D:\AI\Jarvis\src\jarvis\launcher\__main__.py`,
    `root.withdraw()` then `set_window_icon(root, ...)`). pystray's window is
    also a hidden top-level window (`WS_POPUP`, not message-only), but it has
    no title, unlike the tkinter root; so this is likely, not verified. The
    task checks it live first and stops if it does not work. Reaching into pystray's private attribute
    versus a window of our own is decided in the task.
  - Known limitation, kept: the Startup apps entry stays an anonymous
    `pythonw` with the Python icon, and "Open file location" leads to
    `pythonw.exe`. No process exists while that list is shown, so no window
    icon can help; only an executable of our own could, and the owner did
    not choose one. This is the place where the owner switches autostart to
    Disabled (Q1), so the limitation is recorded in `docs/VERIFICATION.md`
    and the README says which entry is Quoroom's (the one whose "Open file
    location" ends in this repository's `bridge\.venv\Scripts\`).
  - story-tray-launcher's "no exe" stands; it may be revisited if the
    Startup apps limitation proves a real problem.

## Boundaries

- A shortcut in the per-user Start menu
  (`%APPDATA%\Microsoft\Windows\Start Menu\Programs`), pointing at
  `bridge/.venv/Scripts/pythonw.exe -m quoroomtray`, working directory
  `bridge/`, the Quoroom icon - the same target as the autostart shortcut.
- No change to what the tray does once started, except the Q2
  notification and the Q4 window icon.
- No installer, no executable of our own, no code signing (Q4).
- The automated suite writes shortcuts only into temporary folders.

## Task sequence

1. `task-tray-07-start-menu-shortcut.md` - the shortcut, its install and
   remove commands (Q1), the "already running" notification (Q2), READMEs,
   manual handoff.
2. `task-tray-08-process-icon.md` - not needed, no card written (owner,
   2026-12-08: "do not fix what is not broken"). With task 07 in place the
   Processes tab already shows the running tray as its own row "Quoroom"
   with the Quoroom icon, apart from the Jarvis and other Python rows
   (`docs/VERIFICATION.md`, 2026-12-08). Why Windows shows it so was not
   investigated. The README hint on which Startup apps entry is Quoroom's,
   planned here, moves to task 09.
3. `task-tray-09-drop-start-tray-bat.md` - after task 07 passes its live
   check: remove `bridge/start_tray.bat`, its test, and the README and
   handoff lines that mention it (Q3); the READMEs tell which Startup apps
   entry is Quoroom's (moved from task 08).

## Acceptance criteria

- [x] After the install command, Start menu search for "Quoroom" finds an
      entry named "Quoroom" with the Quoroom icon, and Enter starts the tray
      (scenarios 1, 2).
- [x] The entry can be pinned to Start and to the taskbar and starts the
      tray from there (scenario 4).
- [x] Starting it while the tray runs shows "Quoroom is already running"
      and leaves the running tray alone (scenario 3).
- [x] With autostart Disabled in Startup apps, the Start menu still starts
      the tray, and `--install-autostart` again leaves the entry Disabled -
      or, if Windows resets it, the command says so (scenario 6).
- [x] The autostart shortcut keeps the file name `Quoroom Tray.lnk`, pinned
      by a test.
- [x] `bridge/start_tray.bat` is gone only after the criteria above passed
      live (task 09).
- [x] On Task Manager's Processes tab the running tray shows the Quoroom
      icon, distinct from another venv Python process such as Jarvis
      (observed without task 08 on 2026-12-08, owner's screenshot; task 08
      dropped).
- [x] The Startup apps limitation is recorded in `docs/VERIFICATION.md`,
      and the READMEs tell which Startup entry is Quoroom's (task 09).
- [x] The Start menu and autostart shortcuts point at the same interpreter,
      arguments and working directory - pinned by a test, so one cannot drift
      from the other.
- [x] Install refuses when the interpreter is missing; remove deletes the
      shortcut and reports when there was none (scenario 5).
- [x] READMEs stay in step.
- [x] `unittest`, `ruff check`, `ruff format --check` green; the manual
      handoff covers each scenario with a screenshot of the Start menu entry
      and is recorded in `docs/VERIFICATION.md` once the owner runs it.
