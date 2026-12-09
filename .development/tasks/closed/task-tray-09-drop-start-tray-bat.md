# Task: drop start_tray.bat, tell which Startup apps entry is Quoroom's

Status: Completed 2026-12-09. Implemented in `a4aa3ef`, reviewed by
opencode (accept, no findings; coverage checked by mutating the Start menu
target). No manual handoff.
Story: story-tray-start-menu.md

## Summary

- The Start menu entry "Quoroom" (task 07) passed its live check on
  2026-12-08, so the manual starter `bridge/start_tray.bat` goes (story Q3).
  Delete `bridge/start_tray.bat` and its test
  `bridge/tests/test_tray_launcher.py`. What that test pinned (interpreter,
  arguments, working directory shared with the autostart shortcut) is
  already pinned for both shortcuts in the task 07 tests; check that this
  is so before deleting, and say in the report which tests carry it.
- `README.md` and `README.ru.md`, the "Tray icon" section: remove the
  `start_tray.bat` sentences (double-click, "only starts the tray", the
  Desktop shortcut advice). Starting by hand is the Start menu entry,
  already described in the same section; say it in one sentence where the
  `start_tray.bat` text stood only if the paragraph reads wrong without it.
- Same section, moved from the dropped task 08: tell the owner which
  Startup apps entry is Quoroom's. Facts (`docs/VERIFICATION.md`,
  2026-12-08): Windows names the entry by the executable, so it is shown
  as `pythonw` with the Python icon, grouped as "pythonw (N)" with other
  pythonw programs (for example Jarvis); the group may carry the Quoroom
  icon, the entry does not. Quoroom's entry is the one whose "Open file
  location" leads to this checkout's `bridge\.venv\Scripts\`. This is
  where the owner switches autostart to Disabled. Keep it to two or three
  sentences, in both READMEs, in step.

## Boundary

- `docs/VERIFICATION.md` is a record: do not rewrite past handoffs (item 13
  of the task-tray-05 handoff stays as it was). Add one line after that
  item saying `start_tray.bat` was removed in task-tray-09 and the Start
  menu entry replaces it.
- Leave `.gitattributes` (`*.bat` rule), closed cards, story-tray-launcher
  and the task-tray-05 card as they are.
- No code change in `quoroomtray`.

## Acceptance criteria

- [x] `bridge/start_tray.bat` and `bridge/tests/test_tray_launcher.py` are
      gone; `rg start_tray` finds only history (`.development/`, past
      `docs/VERIFICATION.md` entries).
- [x] The shared interpreter, arguments and working directory of the
      shortcuts stay pinned by existing tests (named in the report).
- [x] Both READMEs: no `start_tray.bat`; the Startup apps hint as above;
      the two READMEs agree.
- [x] `unittest`, `node --test`, `ruff check`, `ruff format --check` green.

No manual handoff: nothing here changes what runs.
