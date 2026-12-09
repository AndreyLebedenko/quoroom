# Task ci-01: GitHub Actions for the automated suite

**Status:** Completed (2026-12-09). Green on GitHub on both runners: CI run
48391246552 (PR #5), Windows 2239 tests in 148 s, Ubuntu 2239 tests in 44 s.
The first Windows runs failed on defects the runner exposed (a non-ASCII
`requirements.txt`, locale-encoded child pipes, 8.3 TEMP paths in tests,
PowerShell tests reaching real ports); each has a closed bug report.
**Story:** none; a single card (owner decision, 2026-12-09: CI on Windows and
Ubuntu).

## Summary

The repository is public and has no CI. Every check so far ran on one
Windows machine. Add one GitHub Actions workflow that runs the automated
suite on `windows-latest` and `ubuntu-latest` for every push to `master` and
every pull request.

## Boundary

- New file `.github/workflows/ci.yml`. Nothing else, except the README line
  below, a test that assumes Windows and is fixed with the lead's approval,
  and a product change the owner approves after this card reports a Linux
  defect.
- Only what AGENTS.md, Testing protocol 5, allows: install
  `bridge/requirements.txt` plus `bridge/requirements-dev.txt`, then run
  - `python -m unittest discover -s tests -t .` from `bridge/`,
  - `node --test tests/plugin/agentschat.test.mjs` from `bridge/`,
  - `ruff check`, then `ruff format --check` (sequentially, same step or
    consecutive steps).
- Nothing that needs Docker, Element, a Matrix homeserver, the tray
  (`requirements-tray.txt`) or a real CLI session.
- No secrets, no deployment, no publishing, `permissions: contents: read`.

## Requirements

- Python 3.11 (Tooling notes 1). Node: the LTS line the plugin tests pass on
  locally (v24); state the choice.
- Install into `bridge/.venv` and run with it, so the commands match the
  Testing protocol and the tests that look for `.venv` see the same layout as
  on a developer machine. Use the platform's venv path (`Scripts` on Windows,
  `bin` on Linux).
- Pin third-party actions to a full release tag at least; a pinned version
  may carry its "why this version" comment (AGENTS.md, principle 7a).
- `fail-fast: false`, so one platform's failure does not hide the other's
  result. A job timeout well above the local run (about 140 s on Windows).
- `README.md` and `README.ru.md`: one line each in the tests section saying
  CI runs the automated suite on Windows and Ubuntu.

## Linux is unproven

The suite has only ever run on Windows. Before reporting, run the same steps
in a disposable Linux container (`python:3.11` image plus Node 24, a copy of
the repository without `bridge/.venv`, nothing mounted read-write from the
project). If tests fail there: do not fix product code or tests inside this
card. Report each failure (test, expected, actual, likely cause: test
assumes Windows, or a real Linux defect) and stop; the owner decides.

## Acceptance criteria

- [x] `.github/workflows/ci.yml` exists and is valid YAML with the matrix,
      steps and permissions above.
- [x] The suite passes locally on Windows and in the Linux container with
      the workflow's exact commands, or the Linux failures are reported.
- [x] The README lines are in both READMEs.
- [x] Green on GitHub after the owner allows a push (manual handoff: the
      lead pushes only with the owner's word).
