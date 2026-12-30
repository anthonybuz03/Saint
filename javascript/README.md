# JavaScript Reliable API Client

A small Node.js project that grows a naive `fetch()` call into a hardened,
test-covered HTTP client, with bounded retries, timeouts, rate-limit handling,
network-error classification, safe JSON parsing and correct process exit codes.

An independent personal engineering project.

---

## Contents

- [Overview and objectives](#overview-and-objectives)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Source files](#source-files)
- [Architecture](#architecture)
- [Retry decision flow](#retry-decision-flow)
- [Reliability features and rationale](#reliability-features-and-rationale)
- [Running the workflows](#running-the-workflows)
- [Running the tests](#running-the-tests)
- [Verified test results](#verified-test-results)
- [Security considerations](#security-considerations)
- [Remaining limitations](#remaining-limitations)
- [Future production improvements](#future-production-improvements)
- [About this project](#about-this-project)

---

## Overview and objectives

The project starts from JavaScript fundamentals (objects, JSON, validation,
`async`/`await`) and builds up to a reusable API client that two workflow
scripts share.

Objectives:

1. **Fail predictably.** Every request is bounded: at most 3 attempts, a 5s
   timeout per attempt, and a 30s cap on server-requested waits.
2. **Retry only what is transient.** Distinguish temporary failures (timeouts,
   connection resets, 5xx, 429) from permanent ones (404, malformed JSON,
   programming errors).
3. **Be honest to automation.** Workflows write errors to stderr and exit with
   code 1, so schedulers and CI can detect failure.
4. **Prove it.** Every behavior is covered by deterministic, offline tests, and
   the tests are shown to fail when a safeguard is removed.

## Technology stack

| Component | Choice |
|---|---|
| Runtime | Node.js, using only built-in APIs: global `fetch`, `AbortSignal.timeout`, `ReadableStream`, `node:http`, `node:assert`, `node:child_process` |
| Module system | CommonJS (`require` / `module.exports`) |
| Dependencies | **None.** No `package.json`, no `npm install` |
| Test runner | Custom minimal runners built on `node:assert` |
| Test API | [JSONPlaceholder](https://jsonplaceholder.typicode.com), a public fake REST API |

**Node.js version:** verified on **Node.js 26.14.0**. Use a currently supported
Node.js LTS release (22 or later). The code relies on features introduced in
Node 18, but older versions are end-of-life and have not been tested.

## Project structure

```
javascript/
├── .gitignore                      Excludes dependencies, secrets, logs, temp and OS files
├── README.md                       Project documentation (this file)
├── api_client.js                   Shared reliable HTTP client: fetchData()
├── reliable_fetch.js               Workflow: fetch one resource via the client
├── api_chaining.js                 Workflow: two dependent requests via the client
├── javascript_basics.js            Learning script: objects and JSON round-trip
├── incident_validator.js           Learning script: input validation
├── async_practice.js               Learning script: a single async fetch
├── retry_practice.js               Learning script: simulated backoff loop
└── tests/
    ├── README.md                   Test-suite reference and limitations
    ├── api_client.test.js          37 unit / regression tests
    ├── integration.test.js         6 local-server integration scenarios
    ├── workflow_exit_codes.test.js 6 workflow exit-code checks (+2 live)
    └── fixtures/
        └── mock_fetch.js           Preloadable fetch mock (success / 404 / econnreset)
```

## Source files

| File | Role | Description |
|---|---|---|
| `api_client.js` | **Shared library** | Exports `fetchData(url, options)`. Handles per-attempt timeouts that cover headers and body, exponential backoff with jitter, 429 `Retry-After` (numeric and HTTP-date, capped at 30s), classification of transient network errors, cancellation of unread bodies, and explicit malformed-JSON errors with redacted URLs. Has no side effects when imported. |
| `reliable_fetch.js` | Workflow | Fetches post 15 through `fetchData` and prints it. On failure it writes to stderr and sets exit code 1. |
| `api_chaining.js` | Workflow | Fetches a post, checks that its `userId` is a positive integer, fetches that user, checks that the IDs match, and prints a combined JSON record. On failure it writes to stderr and sets exit code 1. |
| `javascript_basics.js` | Learning | Object literals, `typeof`, and `JSON.stringify` / `JSON.parse`. |
| `incident_validator.js` | Learning | Validates an incident record: string ID, allowed severity values, and a finite confidence between 0 and 1. |
| `async_practice.js` | Learning | A single `fetch` with `async`/`await` and a `response.ok` check. |
| `retry_practice.js` | Learning | A simulated retry loop with 1s and 2s exponential delays and no network calls. |

The four learning scripts are standalone exercises and intentionally kept in
their original form.

## Architecture

```mermaid
flowchart LR
    subgraph Workflows
        RF["reliable_fetch.js<br/>main()"]
        AC["api_chaining.js<br/>main()"]
    end

    subgraph Client["api_client.js"]
        FD["fetchData(url, options)"]
        H["Helpers: backoff with jitter,<br/>Retry-After parser, network error classifier,<br/>body cancellation, URL redaction, JSON parsing"]
        FD --- H
    end

    API[("JSONPlaceholder<br/>public test API")]

    RF -->|"GET /posts/15"| FD
    AC -->|"1. GET /posts/15"| FD
    AC -->|"2. GET /users/{userId}"| FD
    FD -->|"fetch() with 5s timeout"| API

    RF -.->|"success: stdout, exit 0<br/>failure: stderr, exit 1"| OUT1(["Process result"])
    AC -.->|"success: combined JSON, exit 0<br/>failure: stderr, exit 1"| OUT2(["Process result"])
```

`api_chaining.js` validates between the two calls: `userId` must be a positive
integer before it is placed in the second URL, and the returned user's `id`
must match it.

## Retry decision flow

```mermaid
flowchart TD
    A["Attempt n of 3"] --> B["fetch(url) with AbortSignal.timeout(5000)"]
    B -->|"resolves"| C{"response.ok?"}
    B -->|"rejects"| E{"Classify error"}

    C -->|"yes"| D["Read body as text<br/>(same 5s timeout)"]
    D -->|"read fails"| E
    D -->|"read succeeds"| J{"JSON.parse"}
    J -->|"valid"| OK(["Return parsed data"])
    J -->|"SyntaxError"| FJ["FAIL: Invalid JSON response<br/>(redacted URL, not retried)"]

    C -->|"no"| X["Cancel unread response body"]
    X --> S{"HTTP status"}

    S -->|"429"| R1{"Final attempt?"}
    R1 -->|"yes"| F429["FAIL: Maximum rate limit attempts reached"]
    R1 -->|"no"| P["Parse Retry-After:<br/>seconds, HTTP date, or 3s fallback"]
    P --> CAP{"Delay over 30s?"}
    CAP -->|"yes"| FCAP["FAIL fast: Retry-After exceeds maximum<br/>(error.retryAfterSeconds for deferral)"]
    CAP -->|"no"| WRA["Wait the requested delay"] --> NEXT["n = n + 1"]

    S -->|"500 / 502 / 503 / 504"| R2{"Final attempt?"}
    R2 -->|"yes"| F5XX["FAIL: Maximum attempts reached"]
    R2 -->|"no"| BO["Wait 2^(n-1) s × (1 + up to 50% jitter)"]

    S -->|"any other status"| FHTTP["FAIL: HTTP error: status"]

    E -->|"TimeoutError"| R3{"Final attempt?"}
    R3 -->|"yes"| FTO["FAIL: Maximum timeout attempts reached"]
    R3 -->|"no"| BO

    E -->|"TypeError with transient code<br/>ECONNRESET, EAI_AGAIN, ..."| R4{"Final attempt?"}
    R4 -->|"yes"| FNET["FAIL: Maximum network failure attempts reached<br/>(original error kept as cause)"]
    R4 -->|"no"| BO

    E -->|"anything else<br/>ENOTFOUND, invalid URL, bugs"| FRE["FAIL: rethrow original error"]

    BO --> NEXT
    NEXT --> A
```

Every failure path stops immediately; there is never a wait after the final
attempt. In the workflows, any thrown error ends in `console.error(...)` and
`process.exitCode = 1`.

## Reliability features and rationale

| Feature | Behavior | Engineering rationale |
|---|---|---|
| **Bounded attempts** | Maximum 3 attempts for every failure class | Puts a firm limit on the total time and load a single call can cause. |
| **Timeout covers the whole attempt** | One `AbortSignal.timeout(5000)` covers the headers **and** the body read | A server that sends headers and then stalls would otherwise hang the process. |
| **Exponential backoff with jitter** | 1–1.5s, then 2–3s (`base × (1 + random × 0.5)`) | Backing off reduces pressure on a struggling server. Jitter spreads out clients that failed at the same moment. The jitter is only ever added, so retries are never sooner than the plain 1s/2s backoff. |
| **Retry-After support** | Numeric seconds or an HTTP date; missing, blank, negative or malformed values fall back to 3s | Respects the server's own rate-limit guidance. HTTP dates must begin with a day name (as all three RFC 9110 formats do), because V8's lenient `Date.parse` accepts values like `"- 5"` and `"1,5"` as 2001 dates, which would cause an immediate retry. |
| **Retry-After cap** | Over 30s: fail immediately, exposing `retryAfterSeconds` | Retrying early only earns another 429, and silently sleeping for minutes inside a CLI run is worse than failing clearly and letting a scheduler defer the request. |
| **Network error classification** | Retry only a `TypeError` whose `cause.code` (or an `AggregateError` member's code) is on an allowlist | `fetch` reports every network failure as `TypeError: fetch failed`, but programming errors are also TypeErrors. Classifying by code avoids retrying bugs. `ENOTFOUND` is excluded because it usually means a misspelled host. |
| **Explicit malformed-JSON handling** | `Invalid JSON response from <origin+path>`, not retried | A complete response with invalid JSON (a proxy error page, the wrong endpoint) is deterministic, so retrying only adds delay. Truncated bodies fail *while reading*, which is retried, so true transient cases are still covered. |
| **Unread body cancellation** | `response.body.cancel()` on every non-OK path, including the final attempt; cleanup errors are ignored | Releases the connection instead of leaving it open until garbage collection. Cleanup can never mask the real outcome. |
| **Error context preserved** | The final network error keeps the original error as `cause` | Diagnostics survive without changing the message the user sees. |
| **Correct exit codes** | Workflows use `console.error` and `process.exitCode = 1` | Lets cron, CI and shell scripts detect failure. Error text stays off stdout, which carries the data. |
| **Dependency injection for tests** | `fetchData(url, { timeoutMs, maxRetryAfterSeconds, sleep, random, now })`; every default matches production | Makes retry timing fully deterministic in tests while callers keep calling `fetchData(url)`. |

## Running the workflows

From the project root (PowerShell or any shell):

```powershell
node reliable_fetch.js     # prints post 15
node api_chaining.js       # prints the combined ticket + customer JSON
$LASTEXITCODE              # 0 on success, 1 on failure
```

Sample `api_chaining.js` output:

```text
Requesting support ticket...
Attempt: 1
Status code: 200
Customer ID: 2
Requesting customer details...
Attempt: 1
Status code: 200
Final combined data:
{
    "ticket_id": 15,
    "ticket_title": "eveniet quod temporibus",
    "customer_id": 2,
    "customer_name": "Ervin Howell",
    "customer_email": "Shanna@melissa.tv"
}
```

The workflows need internet access to reach JSONPlaceholder. The test suites
below do not.

## Running the tests

All three suites run offline and work from any directory. Each exits with
code 0 only if every check passed. Each one starts with exit code 1 and
sets 0 only at the end, so a crash or a stalled promise cannot pass silently.

**PowerShell (Windows PowerShell 5.1 or later):**

```powershell
# Individually
node tests/api_client.test.js             # 37 unit / regression tests
node tests/integration.test.js            # 6 local-server integration scenarios
node tests/workflow_exit_codes.test.js    # 6 offline workflow exit-code checks

# All three, stopping at the first failing suite
node tests/api_client.test.js; if ($?) { node tests/integration.test.js }; if ($?) { node tests/workflow_exit_codes.test.js }
```

### Optional live API verification

Adds two checks that run both workflows against the real JSONPlaceholder API
and expect exit code 0 with empty stderr. Requires internet access.

```powershell
$env:LIVE = "1"; node tests/workflow_exit_codes.test.js; Remove-Item Env:LIVE
```

See [`tests/README.md`](tests/README.md) for what each suite covers, Bash
equivalents, and how to use the fetch mock by hand.

## Verified test results

| Suite | Checks | Result | Typical duration |
|---|---|---|---|
| Unit and regression (`api_client.test.js`) | 37 | 37/37 pass | ~1.3s |
| Local-server integration (`integration.test.js`) | 6 | 6/6 pass | ~8.5s |
| Offline workflow exit codes (`workflow_exit_codes.test.js`) | 6 | 6/6 pass | ~7.5s |
| **Total offline** | **49** | **49/49 pass** | |
| Optional live API checks (`LIVE=1`) | 2 | 2/2 pass | ~0.4s |
| **Total including live** | **51** | **51/51 pass** | |

Results were verified on Node.js 26.14.0 on Windows 11, both from the project
root and from a different working directory. Durations are from the development
machine and include real backoff waits in the integration and workflow suites.

The integration suite uses Node's real `fetch` against a throwaway server on
`127.0.0.1` to confirm behavior that mocks cannot. For example, the server
observes the connection close after 1 of 200 chunks of a 503 body, which shows
the body really was cancelled.

### Test performance through dependency injection

The first version of the unit suite slept for real: 15 tests took about
**22 seconds** and relied on wall-clock assertions that could fail on a slow
machine. `fetchData` now accepts `sleep`, `random` and `now` options. The unit
tests inject a `sleep` that records each requested delay and returns
immediately, a fixed `random` and a fixed clock, and then assert the **exact
delays**, for example `[1000, 2000]` or `[1250, 2500]` with jitter.

| | Before | After |
|---|---|---|
| Tests | 15 | 37 |
| Duration | ~22s | ~1.3s |
| Timing assertions | Elapsed-time bounds (could fail on slow machines) | Exact recorded delays; a single real-timer test with a lower bound only |
| "No wait after final attempt" | Inferred from an upper time bound | Asserted directly: exactly 2 recorded sleeps |

### Regression detection through deliberately removed safeguards

To confirm that the tests actually guard behavior, the suite was run against
throwaway copies of `api_client.js` with one safeguard removed each time:

| Safeguard removed | Result |
|---|---|
| Unread body cancellation | 6 tests failed, exit 1 |
| Jitter | 1 test failed, exit 1 |
| URL redaction in JSON errors | 1 test failed, exit 1 |
| Body read inside the guarded/retried block | 20 tests failed, exit 1 |
| HTTP-date day-name guard | **Initially undetected.** Two tests were added (`"- 5"`, `"1,5"`); it now fails 2 tests, exit 1 |
| A deliberately wrong expectation, in each of the three suites | Reported as FAIL, exit 1 |

This process also surfaced a test-runner flaw that was then fixed: a stalled
promise let Node exit early with code 0. That is why every suite now starts
with exit code 1 and only sets 0 after finishing.

## Security considerations

- **No secrets in the repository.** The project calls only a public,
  unauthenticated test API. The credential-like strings in the tests
  (`user:s3cret@example.test`, `?token=abc123`, `?token=s3cret`) are deliberate
  fake values used to prove that URL redaction works. They point at reserved,
  non-resolvable domains (`example.test`, `test.invalid`) and `127.0.0.1`.
- **Fixture data is public sample data.** Names and emails such as
  `Shanna@melissa.tv` come from JSONPlaceholder's published fake dataset.
- **URL redaction.** Malformed-JSON errors show only the origin and path; any
  credentials, query string and fragment are removed.
- **Input validation before URL construction.** `api_chaining.js` only puts
  `userId` into the second URL after checking it is a positive integer.
- **No dependency supply chain.** The project has no third-party packages.
- **Bounded resource use.** Attempts, timeouts and server-requested waits are
  all capped.

## Remaining limitations

1. **Retry-After on HTTP 503 is not honored.** 503 uses exponential backoff.
   This was out of scope for this exercise.
2. **A Retry-After over 30s fails; it isn't rescheduled.** Deferring the request
   is left to the caller, and both workflows simply exit 1.
3. **The JSON parse error can contain part of the body.** `error.message` is
   redacted, but the attached `SyntaxError` may quote the start of the response
   body, so `error.cause` should not be logged in full.
4. **Node's own errors aren't redacted.** For example, `Failed to parse URL from <url>`
   comes from Node and includes the whole URL.
5. **Retry-After isn't jittered.** Clients told the same HTTP date retry
   together, and HTTP dates have one-second precision.
6. **Retries are only safe for idempotent requests.** `fetchData` only performs
   GET.
7. **The list of transient error codes is specific to Node's built-in `fetch`.**
   Some rare codes (e.g. `UND_ERR_CLOSED`) aren't on it.
8. **Test tooling is minimal.** The runners are custom and run one check at a
   time, the integration and workflow suites use real timers (~16s together),
   and the `success` fixture can drift from the live API. The optional live
   check exists to catch that drift.

## Future production improvements

- Add a `package.json` with `"engines"`, an `npm test` script, and a GitHub
  Actions CI matrix across supported Node.js LTS versions.
- Move the tests to the built-in `node:test` runner for parallelism, filtering
  and TAP/JUnit reporting.
- Honor `Retry-After` on 503 and add small jitter to server-requested waits.
- Provide a deferral queue or scheduler hook for over-cap Retry-After errors.
- Add a circuit breaker so a dependency that keeps failing is not retried on
  every call.
- Use structured, leveled logging (JSON) instead of `console.log`, with
  redaction of URLs and error causes.
- Accept a caller-supplied `AbortSignal` for cancellation and an overall
  deadline across attempts.
- Support non-GET methods safely through idempotency keys.
- Add response schema validation, for example with JSON Schema, for chained
  workflow data.
- Add JSDoc or TypeScript type definitions and ESLint.

## About this project

This is an **independent, personal, AI-assisted engineering project**.
Code review, planning, implementation and
verification were carried out with an AI coding assistant, under step-by-step
human direction and approval.

All network activity uses the public
[JSONPlaceholder](https://jsonplaceholder.typicode.com) test API, mocked `fetch`
responses, or throwaway HTTP servers bound to `127.0.0.1`. No production
systems, private APIs, real customer data or credentials are involved.
