# PowerShell launch tests wait out real timeouts on a machine without the stand

**Detected:** 2026-12-09, commit cb851e8, diagnostic CI run 48377187612.
**Status:** Fixed (2026-12-09), verified on CI run 48391246552 (PR #5): Windows suite 2239 tests in 148 s, the slowest test 11.6 s (was 998 s, 121 s).

## Symptoms

On the GitHub Windows runner the suite takes 998 s (about 136 s on the
owner's machine). The slowest tests all pass, slowly:
- `StartPowerShellTests`: three tests 121 s each
  (`test_without_the_docker_desktop_cli_the_exe_is_launched_and_the_daemon_is_polled_every_two_seconds`,
  `test_a_daemon_that_is_down_is_started_through_the_docker_desktop_cli_and_the_stack_follows`,
  `test_a_running_broker_is_not_started_twice_and_the_progress_is_told`),
  two 75 s (`test_every_refusal_is_printed_in_*`), one 61 s;
- `WindowsEntryPointTests.test_an_unrecognised_language_request_keeps_the_messages_english` 104 s,
  `test_a_missing_python_is_explained_in_russian_on_request` 53 s.
The first CI run hit the 20-minute job timeout because of this.

## Suspected current cause

Not established. Hypothesis: `start.ps1` waits with real timeouts (for
example "443 is not answering after 60 s"). On the owner's machine the live
stand answers on 443 and the wait ends at once; on the runner nothing
listens, so each test waits the full timeout. If so, these tests depend on
the machine they run on.

## Temporary decision

Find the actual waits (per test, which script line waits and for what), then
make the tests hermetic: what they wait for is either stubbed or the timeout
is a parameter the test sets small. Product timeouts for real users do not
change.

## Future considerations

- `unittest -v` in CI keeps per-test names and timestamps in the log.

## Established cause (2026-12-09)

Two mechanisms, both test isolation, no product defect:

1. `start.ps1` `Test-Port` makes a real `TcpClient.Connect('127.0.0.1', port)`;
   the tests stubbed `Start-Sleep` but not the probe. On the owner's machine
   443 and 8770 are the live stand and answer in ~2 ms; with nothing
   listening a refused loopback connect takes ~2 s, and the 443 loop runs 30
   times: ~61 s per pass. Reproduced on a copy of `start.ps1` with a closed
   port: 61.4 s / 122.6 s / 122.6 s / 63.4 s, matching the runner's 61 / 121
   / 121 / 75 s.
2. The entry-point and `docker_missing` tests run PowerShell with an empty
   `PATH`; each `Get-Command` miss then scans every module on
   `PSModulePath`. Mechanism reproduced locally with 400 fake modules (one run
   0.3 s -> 1.8 s); the runner's per-miss cost (~7 s) is inferred from the
   counts, not measured.

Fix: the test caller shadows `New-Object` for `TcpClient` with a fake whose
open ports the test sets (`FAKE_OPEN_PORTS`), the `port_busy` case no longer
binds the real 8770, and the stripped environments set `PSModulePath` to an
empty directory. Product timeouts are unchanged.
