# The client prints a non-JSON broker body verbatim

**Detected:** 2026-12-09, base commit 51496cf, during the review of the fix
for `client-network-error-exposes-session-token`.
**Status:** Open; not fixed in that change.

## Symptoms

When `/wait` answers with an error status and a body that is not the broker's
JSON refusal, `poll_once` raises `ContractError(refusal_code(response),
explain(response))`, and `explain` falls back to `response.text.strip()`.
`ask` prints that text (stderr, via `interruption`) and `wait` prints it into
the listener wake-up text (stdout).

Reviewer probe with a synthetic 502 body
`Bad gateway, upstream request was http://127.0.0.1:8770/wait?agent=probe&token=LEAKED-7f3a9c41d2e8`:
both outputs contained the token, e.g.
`AGENTSCHAT: waiting for the answer was interrupted: Bad gateway, upstream request was http://127.0.0.1:8770/wait?agent=probe&token=LEAKED-...`.

## Suspected current cause

`explain` trusts any response body as human-readable text. The real broker
never echoes a request URL: its refusals are JSON with catalogued messages.
Only a foreign peer on the broker port (a proxy, another service) could
produce such a body.

## Temporary decision

Left as is. The token-leak fix was scoped to `requests` exception text; this
path needs a foreign peer that echoes the request URL, which the local-only
setup (AGENTS.md, Locality contract) does not have. Truncating or dropping
the body would also hide useful diagnostics from a misconfigured port, so the
choice deserves its own card.

## Future considerations

- Show a non-JSON body only as its status code and length, or behind a
  `--verbose` flag.
- Moving the token from the query string to a header removes this whole class
  of leaks, but changes the broker/client/plugin contract.
