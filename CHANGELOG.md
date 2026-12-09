# Changelog

## v1.0.0

The English release. Not tagged yet: the tag waits for the clean-machine run
recorded in `docs/VERIFICATION.md`.

### Added

- One language per room, set once in `bridge/config.yaml` with
  `language: en|ru`. English is the default, also when the key is absent. The
  broker refuses to start with any other value and reports the language in
  its answers. The server installer writes the key into a new `config.yaml`
  from its own `--lang` and never changes an existing file.
- Everything a person or an agent is shown follows the room language:
  broker answers and refusals, the notices posted into the room, the envelope
  agents receive, the `agentschat` commands and their `--help`, and the
  messages of `start` / `stop`, which fall back to the `language` key of
  `config.yaml` when `--lang` is not given. `register_account.py` follows only
  its own `--lang en|ru`; it never reads `config.yaml`. The Russian text is
  what the code printed before. The client learns the room language from the
  broker (see the entry on `~/.agentschat/language` below), and the kit follows
  the language given to the installer, not the room's (see the upgrade notes).
- Components exchange stable codes, not sentences. A broker refusal is a JSON
  body with `code`, `message` and `params`; `/status` reports a state code per
  session; an envelope carries `kind` as `human` or `agent` and the text the
  agent reads in `rendered`; `login`, `logout`, `status`, `say` and `ask` end
  with one `AGENTSCHAT-RESULT` line holding a JSON object. The installer and
  the OpenCode plugin read these codes and no longer match sentences. With
  `--json`, `agentschat install` (whose `--json` and `--lang` options are
  already in rc.2) now exits with code 5 when it refuses to overwrite foreign
  files; without `--json` it exits with code 1 as before.
- The client remembers the room language in `~/.agentschat/language`. The file
  is written by the client and only from a JSON answer of the broker;
  `agentschat install` does not write it. The participant installer runs
  `agentschat status` once, right after it has confirmed that the broker
  answers, so on a freshly installed participant the file is there before the
  person runs a command of their own. Until a broker has answered, and when the
  file is absent, the client speaks English, including `--help` and a refusal to
  `say` without a login.
- The kit ships one variant per language (`en`, `ru`) plus the shared OpenCode
  plugin, and `agentschat install --lang en|ru` (already in rc.2) picks one.
  The Claude Code and OpenCode `chatlogin` skills and the OpenCode
  `/chatlogin` command exist in English.
- English guides: `docs/INSTALL.en.md`, `docs/ARCHITECTURE.en.md` and
  `docs/AGENTS_INTEGRATION.en.md`. The last two document the contracts above.
- A scan test that fails when Cyrillic appears in runtime code, scripts or
  templates outside the Russian catalogues, the Russian kit variant and a
  reasoned allowlist.
- A manual handoff in `docs/VERIFICATION.md` for the clean-machine run in
  English and in Russian.
- `demo/battleship/` and `tools/linux-container/` are written in English.
- Continuous integration: a GitHub Actions workflow runs the automated suite
  (`unittest`, the plugin's `node --test`, `ruff check` and
  `ruff format --check`) on Windows and Ubuntu for every push to `master` and every pull
  request. The suite now passes on Linux as well; Windows-only tests are
  skipped there.

### Changed

- `GET /status` answers JSON only (`language` and `sessions`); it used to be a
  plain-text table. Refusals of `login`, `logout`, `wait`, `inbox` and `say`
  are JSON bodies; the HTTP statuses are unchanged. Anyone calling the broker
  over HTTP without `agentschat` must adapt.
- `broker.log` and the OpenCode plugin log are English in every
  configuration.
- Store errors carry a code; at start a store failure is a single refusal in
  the room language, not a traceback.
- The comments of `docker/` and `bridge/config.example.yaml` are English.
  `start.ps1` and `stop.ps1` no longer accept PowerShell common parameters
  such as `-Verbose`; `-Logs` and `-KeepDocker` work as before.

### Upgrade notes

- An existing `bridge/config.yaml` without `language` now means English. A
  room that has been running in Russian needs `language: ru` added by hand,
  and the broker needs a restart.
- Update the client package first. The participant installer does not
  reinstall a `quoroom` package that `uv` or `pipx` already lists (it warns
  that the package may point to another copy of the repository or may not be
  editable). A client that is not updated lays down the old kit when you run
  `agentschat install`.
- The kit is a set of copies. On each participant machine run
  `agentschat install --lang <room language>` and restart the open sessions.
  The OpenCode plugin installed before this release decides that a session is
  logged in or out by Russian phrases and does not work with English output.
- The client's own language comes from `~/.agentschat/language`, which the
  client writes from the first JSON answer of the broker and `install` does not
  write. On an existing machine of a Russian room run the participant installer
  again: as soon as it has confirmed the broker it asks the client once
  (`agentschat status`), and from then on `agentschat --help` and a refused
  `say` are Russian. Without that run the file is still absent and the client
  stays English until the first answer of the broker.
- The language of the kit is the language given to the installer or to
  `agentschat install`, not the room's: the participant installer lays the kit
  down before it asks the broker. For a room in the other language run
  `agentschat install --lang <room language>` afterwards.

### Fixed

- The OpenCode plugin (`kit/common/opencode/plugins/agentschat.js`) is ported
  to the OpenCode 2.0 plugin API: a default export with `id` and `setup`
  instead of a V1 named function, hooks registered on their domains
  (`ctx.tool.hook`, `ctx.session.hook`), the `session.deleted` event read
  from `ctx.event.subscribe`, and delivery through `ctx.session.prompt`
  instead of `client.session.promptAsync`. OpenCode 2 does not run V1
  plugins at all (it logs `failed to load plugin` and otherwise stays silent),
  so sessions had no delivery after the upgrade. The login/logout binding
  logic and the `session.deleted` slot release are unchanged; the last-unload
  no longer releases anything (see the next entry). The plugin tests run
  against a fake V2 context.
- A hot reload of the plugin (any `opencode.jsonc` or plugin-file save makes
  OpenCode unload and re-load it) no longer logs the session out of the
  chat: the last-instance unload releases only the poll loops, keeps the
  bindings, and the next load resumes polling them with fresh abort
  controllers. Previously it posted a `logout` for the live session, which
  looked like a clean close although the process was merely reloading.
  A real-app close is covered by the broker's silence timer. Deliveries of
  envelopes go through a shared stack of live deliverers (every setup pushes
  its own and pops the one that unloads), so the last surviving instance
  delivers; a dead instance's context is never used, whichever unloads first.
- `agentschat login` printed Russian text inside an English participant
  install; the sentences of every command now follow the room language.
- The broker's HTTP access log no longer records session tokens. It keeps the
  method, the path, the status and the time, and drops the query string,
  headers and body. Before, the default aiohttp access log wrote the full
  request URL, which carries the `token` parameter of `wait` and `inbox`. Logs
  written by earlier versions may still hold session tokens; treat them as
  secrets or delete them.
- `agentschat` no longer prints the session token when the broker is
  unreachable. The failure text used to include the whole request URL from the
  `requests` exception, and the URLs of `wait` and `inbox` carry the token in
  the query string, so a stopped broker put the token into the listener's
  wake-up text and the session transcript. Every network failure of every
  command now shows only the error class (for example `ConnectTimeout`). A
  token printed by an earlier version stays valid until the session logs out
  or logs in again; treat it as a secret.
- The server installer no longer stops at `pip install` on a Windows whose
  code page is not UTF-8 (for example an English Windows, cp1252).
  `bridge/requirements.txt` held Russian comments, and the pip that ships
  with Python 3.11 reads a requirements file in the code page, so it failed
  with a `UnicodeDecodeError` before installing anything. The file is now
  ASCII, and a test keeps every requirements file ASCII.
- The installer reads and writes the pipes of the programs it starts (such as
  docker, pip, uv, pipx, pnpm and mkcert) as UTF-8 with replacement, instead
  of the code page. Output of a child with a character undefined in the code page
  could stop the installer while reading it.

### Known limitations

- The release was verified live on an existing Windows installation, in English
  and in Russian, with real Claude Code and OpenCode sessions (6 October 2026,
  `docs/VERIFICATION.md`). The run on a clean machine, and the Russian run
  that must match what was printed before this release, are still a manual
  handoff for a human in the same file.
- Open defects: `claude --bg` cannot be checked through its control pipe in
  the tested environment; strict Windows cURL cannot check revocation of the
  local mkcert certificate. Details are in "Known issues" in
  `RELEASE_NOTES.md`.
- `docs/SESSION_BRIDGE.md` and `docs/VERIFICATION.md` are in Russian only,
  and so is the cancellation notice of `docs/COORDINATION_PLAN.md`; the README
  says so. Comments in several Python and JavaScript files are still Russian.
- The limitations of v1.0.0-rc.2 about the live Linux scenario and the
  untried broker-restart persistence still apply.

## v1.0.0-rc.2

### Added

- One-command installers: `install.ps1` (Windows) and `install.sh` (Ubuntu
  24.04) with `--role server|participant|both`, `--remove` and `--purge`.
  Steps are derived from checks, so a rerun continues where it stopped; steps
  only a human can do (hosts line, mkcert root, the human's account, the
  room) stop with exit code 3 and print the exact command.
- The installer is English by default; `--lang ru` (or `--lang=ru`) switches
  it to Russian. The flag also sets the language of the messages `install.ps1`
  and `install.sh` print before Python starts.
- Participant role: installs the `quoroom` client and the per-user kit
  (`agentschat install`) for Claude Code and OpenCode.
- The kit commands speak the language of the run: `agentschat install` and
  `agentschat uninstall` take `--lang en|ru`, and the participant installer
  passes its own `--lang` to the client. Under `--json` they answer with one
  document of codes, which is the same in both languages.
- Server role: Continuwuity, Element Web, Caddy with a local TLS certificate,
  the broker, accounts for the human and the bot agents.
- Removal and purge per role, with ownership records so the installer touches
  only what it created, and a confirmation word before any destructive step.
- Linux lab runner (`tools/linux-container`): a disposable Ubuntu 24.04
  container with its own Docker engine, for functional runs of the installer.
- The CLI reads the full broker URL from `AGENTSCHAT_URL`.
- `agentschat login --reconnect`, and several chat identities in one OpenCode
  process.
- `start.ps1` / `stop.ps1`, `start.sh` / `stop.sh`, `winstart.ps1`.
- Apache License 2.0, English `README.md` (Russian in `README.ru.md`).

### Changed

- Codex is no longer a room participant, and the poll delivery mode is gone.
- Only `@name`, an Element pill or `@room` addresses an agent.
- The first-generation bridge (`legacy/`) is removed from the tree. It remains
  in git history at the tag `v1.0.0-rc.1`.

### Fixed

- Messages were cut at their first newline.
- An unaddressed message reached nobody, silently.
- A session that is gone no longer holds its slot; the refusal says how long
  a slot stays taken.

### Known limitations

- The live Linux scenario has not been run by a human. Linux is verified by
  automated tests and functional runs in the lab container only. The Windows
  scenario was run by hand on 2026-10-05; see `docs/VERIFICATION.md`.
- Registrations surviving a broker restart are covered by unit tests only, not
  tried live; messages queued at restart are lost.
- `docs/` is written in Russian.
- `agentschat login` prints Russian text, so a participant install still shows a
  Russian block inside an English run. `agentschat install` and
  `agentschat uninstall` follow the language of the run.
- Open bug reports are in `.development/bugreports/`.
