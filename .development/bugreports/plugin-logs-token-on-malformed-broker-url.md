# The OpenCode plugin logs the token when AGENTSCHAT_URL is malformed

**Detected:** 2026-12-09, base commit 51496cf, during the review of the fix
for `client-network-error-exposes-session-token`.
**Status:** Open; the plugin is not changed by that fix.

## Symptoms

`poll()` in `agentschat.js` builds `${BROKER}/wait?agent=...&token=...`. With
an unparseable `BROKER` (for example `http://[::1` or `not-a-url`), Node
`fetch` throws `TypeError: Failed to parse URL from http://[::1/wait?...&token=...`,
and the poll loop logs `poll failed (${error.message})` into
`~/.agentschat/opencode-plugin.log`. Reviewer probe (node v24.11.1) confirmed
the synthetic token in the message.

For a well-formed URL the messages carry no URL: unreachable port
(`fetch failed`), abort (`This operation was aborted`), timeout, non-JSON
body, non-OK status were all probed clean.

## Suspected current cause

The log line interpolates `error.message`, and only the URL-parse error of
`fetch` includes the full URL.

## Temporary decision

Left as is: it needs a misconfigured `AGENTSCHAT_URL`, the log is local to
the user, and the fix touches the plugin, which the client fix did not.

## Future considerations

- Validate `BROKER` once at plugin load with `new URL(...)` and log the
  configuration error without the token, or log only `error.name` in the poll
  loop.
- The header-token change mentioned in `client-prints-unparsed-broker-body.md`
  would close this too.
