# Tests

Three suites, all written with Node's built-in modules only (no dependencies,
no `package.json`). Requires Node 18 or later (developed on Node 26).
Every command works from any directory; paths below are from the project root.

| Suite | Command | Checks | Network | Typical time |
|---|---|---|---|---|
| Unit regression | `node tests/api_client.test.js` | 37 tests of `fetchData` with mocked `fetch` | none | ~1.5s |
| Local-server integration | `node tests/integration.test.js` | 6 scenarios with real Node `fetch` against a throwaway `127.0.0.1` server | localhost only | ~9s |
| Workflow exit codes | `node tests/workflow_exit_codes.test.js` | 6 checks: both workflow scripts × success / 404 / persistent ECONNRESET | none (mocked) | ~8s |

Each suite prints one `PASS`/`FAIL` line per check and a summary, and exits
with code **0 only if every check passed**. Each one starts with exit code 1
and sets 0 only after finishing, so a crash or a stalled promise can't pass silently.

Run everything:

```bash
# Bash
node tests/api_client.test.js && node tests/integration.test.js && node tests/workflow_exit_codes.test.js
```

```powershell
# Windows PowerShell 5.1
node tests/api_client.test.js; if ($?) { node tests/integration.test.js }; if ($?) { node tests/workflow_exit_codes.test.js }
```

### Optional live check

Also runs `reliable_fetch.js` and `api_chaining.js` against the real
jsonplaceholder API and expects exit 0 with empty stderr (8 checks total).
Requires internet access.

```bash
LIVE=1 node tests/workflow_exit_codes.test.js
```

```powershell
$env:LIVE = "1"; node tests/workflow_exit_codes.test.js; Remove-Item Env:LIVE
```

## What each suite covers

**`api_client.test.js`** passes fake `sleep`, `random` and `now` functions to
`fetchData`, so every retry delay is checked exactly and no test waits on a real
timer. The exception is the last test, which uses the real timer with a minimum
time only. Mock response bodies are open streams with an observable `cancel()`,
so the tests can prove a body was cancelled. Areas covered:
- success
- 5xx backoff
- 429 / Retry-After: numeric values, HTTP dates, the 30s cap, fallbacks, and
  malformed values that lenient `Date.parse` would accept
- timeouts while waiting for headers and while reading the body
- transient vs. non-retryable network errors
- malformed or empty JSON, with URL redaction
- jitter bounds
- body cancellation on every non-OK path

**`integration.test.js`**: (a) a stalled body hits a real timeout, (b) malformed
JSON with a redacted URL, (c) a Retry-After over the cap fails fast, (d) a
Retry-After HTTP date is honored, (e) a socket reset mid-body is retried, and
(f) a 503 body is cancelled, which the server confirms by seeing the
connection close early.

**`workflow_exit_codes.test.js`** runs each workflow script as a child process
with `node --require tests/fixtures/mock_fetch.js`. It checks the exit code,
the exact stderr message, and that no error text appears on stdout.

**`fixtures/mock_fetch.js`** replaces `fetch` according to `MOCK_MODE`
(`success`, `404`, `econnreset`). It can also be used by hand:

```bash
MOCK_MODE=404 node --require ./tests/fixtures/mock_fetch.js reliable_fetch.js; echo "exit $?"
```

## Remaining limitations

### Application (`api_client.js`)
1. **Retry-After on HTTP 503 is not honored.** 503 uses exponential backoff.
   This was out of scope for this exercise.
2. **A Retry-After over 30s fails; it isn't rescheduled.** The error carries
   `retryAfterSeconds`, but deferring the request is the caller's job, and both
   workflows just exit 1.
3. **The JSON parse error can contain part of the body.** The thrown
   `error.message` is redacted, but the attached `SyntaxError` may quote the
   start of the response body. Don't log `error.cause` in full.
4. **Node's own errors aren't redacted.** For example, `Failed to parse URL from <url>`
   comes from Node and includes the whole URL.
5. **Retry-After isn't jittered.** Clients told the same HTTP date retry together.
   HTTP dates have one-second precision, so the real wait can be up to about 1s
   shorter than intended.
6. **Retries are only safe for idempotent requests.** `fetchData` only does GET;
   reusing it for POST would need an idempotency check first.
7. **The list of transient error codes is specific to Node's built-in `fetch`.**
   Rare codes such as `UND_ERR_CLOSED` aren't on it. `ENOTFOUND` is deliberately
   not retried.
8. **Retry log lines show two decimals** (e.g. `Retrying in 1.37 seconds...`).

### Tests
9. The integration and workflow suites use real timers (backoff waits), about
   17s together. Integration scenario (a) uses `timeoutMs: 300` instead of
   5000ms to keep the run short.
10. The `success` fixture copies jsonplaceholder's data, so it won't notice
    if the real API changes. That's what the optional live check is for.
11. The test runners are custom, minimal and run one check at a time.
    There's no single command for all suites; a `package.json` `test` script
    could add one.
12. Integration tests need a free localhost port (the OS picks one) and
    permission to listen on `127.0.0.1`.
