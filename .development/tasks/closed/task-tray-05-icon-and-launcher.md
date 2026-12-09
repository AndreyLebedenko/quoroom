# Task: icon of the Startup shortcut and a one-click tray launcher

Status: Completed (closed by the owner, 2026-12-09). The icon and the
launcher were merged in 6cc5994. `start_tray.bat` was removed later in
task-tray-09, so handoff item 13 no longer applies. Handoff item 12 (the
icon Windows shows for the Startup shortcut) has no recorded result in
`docs/VERIFICATION.md`; the owner closed the card without it.
Story: story-tray-launcher.md

## Summary

- The Startup shortcut `Quoroom Tray.lnk` gets the Quoroom icon
  (`IconLocation`), passed to PowerShell through the environment like every
  other field of the shortcut.
- The image sources live in the project: `bridge/quoroomtray/art/` holds the
  PNG files of the logo (19 sizes) and `Quoroom.ico`, assembled from them
  (16, 24, 32, 48, 64, 256). Later tasks use the same sources for the tray
  icon; the tray icon itself does not change in this task.
- `bridge/start_tray.bat` starts the tray by a double-click without a console
  window. It starts the tray and does not restart it: a second copy does not
  open while the tray runs (named mutex). A real restart needs a way to stop
  the running copy and is a separate card if the owner asks for it.
- The Cyrillic scan skips image files (`.ico`, `.png`): it reads text, and
  an image is not text.

## Boundary

- `settings.py`, `autostart.py`, `shortcut_writer.py`, their tests,
  `tests/cyrillic_scan.py`, `start_tray.bat`, `.gitattributes`.
- `README.md` and `README.ru.md` (the tray section); a manual handoff in
  `docs/VERIFICATION.md` (items 12 and 13).
- No change to the tray icon, the tray shell or its dependencies.

## Acceptance criteria

- The icon path travels to PowerShell through the environment, and no path
  is pasted into the script.
- A real `.lnk` written on Windows keeps `IconLocation`.
- The icon the shortcut names is a file of the package.
- The launcher is bound by a hermetic test to the interpreter and the
  arguments of the autostart shortcut; no test starts the real tray.
- `unittest`, `ruff check`, `ruff format --check` green; the handoff is
  prepared.
