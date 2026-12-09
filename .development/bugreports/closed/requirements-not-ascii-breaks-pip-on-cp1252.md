# requirements.txt with Cyrillic comments breaks pip on a cp1252 Windows

**Detected:** 2026-12-09, commit 504c5b9, first GitHub Actions run
(run 48369142221, job `suite (windows-latest)`).
**Status:** Fixed on branch `fix/requirements-ascii` (2026-12-09): the requirements files are ASCII and a test keeps them so. Reproduced with pip 24.0 under cp1252 by the reviewer: the old file fails at byte 0x81, the new one decodes.

## Symptoms

On `windows-latest` (system code page cp1252, Python 3.11.9, pip 24.0)
`python -m pip install -r requirements.txt -r requirements-dev.txt` fails
before any test runs:

    UnicodeDecodeError: 'charmap' codec can't decode byte 0x81 in position 68

The Ubuntu job passes. The owner's machine does not show it: there the code
page is cp1251, where byte 0x81 is a defined character, so pip decodes the
comment as garbage and goes on.

## Suspected current cause

`bridge/requirements.txt` holds four comment lines in Russian, UTF-8 without
a BOM. pip 24.0 decodes a requirements file without a BOM or coding line in
the locale's preferred encoding.

The server installer runs the same command (`installer/server.py`, the venv
step: `pip install -r bridge/requirements.txt`), so a person on an English
Windows is expected to hit the same failure while installing the stand.
Inferred from the code and the CI log; not reproduced on a real English
Windows.

## Temporary decision

Fix in the file, not in the environment: make every `requirements*.txt`
ASCII and add a test that keeps them ASCII. Setting `PYTHONUTF8=1` in CI was
rejected: it turns CI green and leaves the installer broken for users.

## Future considerations

- Any other file a tool reads in the locale encoding (not only pip) has the
  same exposure; the guard test covers the requirements files only.
