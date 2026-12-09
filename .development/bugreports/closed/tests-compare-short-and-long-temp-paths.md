# Tests compare an 8.3 short TEMP path with the long path the product reports

**Detected:** 2026-12-09, commit cb851e8, diagnostic CI run 48377187612
(draft PR #4, job `suite (windows-latest)`).
**Status:** Fixed on branch `fix/windows-ci-suite` (2026-12-09): tests take their temporary roots through `tests/canonical_temp.py` (resolved, long form). Reproduced and verified locally with TEMP forced to a real 8.3 path.

## Symptoms

Eight tests fail only on the GitHub Windows runner:
`WindowsEntryPointTests` (`test_pythonpath_does_not_inherit_the_callers_value`,
`test_the_repository_path_with_spaces_and_cyrillic_works`,
`test_a_missing_shared_layer_is_explained_in_english_by_default`) and
`DshStepTests` / `DshRemovalTests` in `test_installer_participant`
(`test_reinstall_recovers_missing_profile_ownership_without_reinstalling_the_plugin`,
`test_the_dsh_step_records_what_it_laid`,
`test_the_plugin_falls_back_to_pnpm_when_dsh_is_missing`,
`test_removal_reports_a_failed_pnpm_prune_and_removes_the_manifest_entries`,
`test_removing_one_profile_keeps_the_other_profile_and_the_shared_skill`).

Expected `C:\Users\RUNNER~1\AppData\Local\Temp\tmp...\...`, actual
`C:\Users\runneradmin\AppData\Local\Temp\tmp...\...`: the same directory.
The English-refusal test removes its own root from the message before
looking for Cyrillic; the root is in the other form, so the Cyrillic of
`Quoroom с пробелами` stays and the test fails.

## Suspected current cause

`TEMP` on the runner is an 8.3 short path. `tempfile` returns it as is; the
product (and PowerShell) report the long form. The tests compare paths as
strings. On the owner's machine `TEMP` is a long path, so it never shows.

## Temporary decision

Fix the tests, not the product: the product's paths are correct. Tests take
their temporary roots in the long form (resolved) before building expected
values.

## Future considerations

- A test helper for "a temporary directory in its canonical form" would stop
  new tests from repeating the mistake.
