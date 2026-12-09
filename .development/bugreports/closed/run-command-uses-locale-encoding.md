# run_command reads and writes child pipes in the locale encoding

**Detected:** 2026-12-09, commit cb851e8, diagnostic CI run 48377187612.
**Status:** Fixed on branch `fix/windows-ci-suite` (2026-12-09): `run_command` uses `encoding="utf-8", errors="replace"`; the direction tests simulate a cp1252 machine through `locale.getencoding`.

## Symptoms

On the GitHub Windows runner (cp1252) three `RunCommandTests` in
`test_installer_boundaries` error with
`UnicodeEncodeError: 'charmap' codec can't encode characters`
(`test_a_call_with_text_pipes_exactly_that_text`,
`test_the_output_file_lands_where_the_caller_asked`) and, after the worker
thread dies, `IndexError: list index out of range`
(`test_a_child_receives_what_the_caller_typed`).

## Suspected current cause

`installer/boundaries.py` `run_command`, the installer's only way to run a
child (docker, docker compose, pip, uv, pipx, pnpm, mkcert, python, powershell.exe), calls `subprocess.run(text=True)`
without `encoding`, so stdin and the captured stdout/stderr use the locale
code page. The owner's machine runs with a UTF-8 code page, which hides it.

What the product sends on stdin today is ASCII (`json.dumps(...,
ensure_ascii=True)` in `installer/server.py`), so stdin does not fail for
users. Captured output is the exposure: UTF-8 output of a child containing a
byte undefined in cp1252 (0x81, 0x8D, 0x8F, 0x90, 0x9D) raises while the
installer reads it. Inferred from the code; not seen on a user machine.

## Temporary decision

`run_command` uses `encoding="utf-8", errors="replace"` for its pipes, the
same rule it already uses for the output file. A child that writes in the
locale code page then shows replacement characters for non-ASCII text
instead of stopping the installer; the tools it runs (docker, pip, uv,
Python with UTF-8 mode) write UTF-8.

## Future considerations

- If a child turns out to write in the OEM or ANSI code page and its
  non-ASCII output matters, decode that child's output separately.
