// Offline regression tests for api_client.js. Usage (from anywhere): node tests/api_client.test.js
//
// Retry delays are verified deterministically: each case injects a fake sleep()
// that records the requested delay and resolves immediately, a fixed random()
// for jitter, and a fixed now() for HTTP-date Retry-After values. Only the
// "default wiring" case uses the real timer, with a lower bound only.
const assert = require("node:assert");
const path = require("node:path");

const { fetchData } = require(path.join(__dirname, "..", "api_client.js"));

const realFetch = globalThis.fetch;
const FIXED_NOW = Date.UTC(2026, 11, 30, 12, 0, 0);
const httpDate = offsetSeconds => new Date(FIXED_NOW + offsetSeconds * 1000).toUTCString();

// ---------- mock builders ----------
// Every mock response body is an open stream with an observable cancel(), so
// tests can verify real stream cancellation rather than just bodyUsed.

function trackedBody(ctx, status, pullFn) {
    const record = { status, cancelled: false, read: false };
    ctx.responses.push(record);
    const stream = new ReadableStream({
        pull(controller) { record.read = true; pullFn(controller); },
        cancel() { record.cancelled = true; },
    }, { highWaterMark: 0 });
    return stream;
}

// Response with a text body (default: valid JSON for 200).
function res(status, headers = {}, body) {
    return ctx => {
        const text = body !== undefined ? body : (status === 200 ? JSON.stringify({ ok: true }) : "error body");
        const bytes = new TextEncoder().encode(text);
        const stream = trackedBody(ctx, status, c => { if (bytes.length) c.enqueue(bytes); c.close(); });
        return new Response(stream, { status, headers });
    };
}

// 200 response whose body fails while being read.
function bodyFails(makeError) {
    return ctx => new Response(trackedBody(ctx, 200, c => c.error(makeError())), { status: 200 });
}

// 200 response whose body stalls until the request's AbortSignal fires.
function bodyStallsUntilAbort() {
    return (ctx, init) => {
        const signal = init.signal;
        const stream = new ReadableStream({
            start(c) { signal.addEventListener("abort", () => c.error(signal.reason), { once: true }); },
        });
        ctx.responses.push({ status: 200, stalled: true });
        return new Response(stream, { status: 200 });
    };
}

function timeoutErr() {
    return new DOMException("The operation was aborted due to timeout", "TimeoutError");
}
// Same shape Node's fetch produces for network failures: TypeError("fetch failed") + cause.code.
function netErr(code) {
    return new TypeError("fetch failed", { cause: Object.assign(new Error(code), { code }) });
}
// Multi-address connection failure: cause is an AggregateError of per-address errors.
function aggregateNetErr(code) {
    const perAddress = [Object.assign(new Error(code), { code }), Object.assign(new Error(code), { code })];
    return new TypeError("fetch failed", { cause: new AggregateError(perAddress) });
}
// Step that makes fetch() itself reject.
const reject = makeError => () => { throw makeError(); };

// ---------- cases ----------
// steps: one per fetch() call (the last repeats). expect: value | error, calls,
// sleeps (exact recorded delays in ms), check(value, error, ctx).
const allCancelled = ctx => assert.ok(ctx.responses.every(r => r.cancelled), "every unread body cancelled");

const cases = [
    // ----- existing scenarios (timing assertions replaced by recorded delays) -----
    { name: "200 succeeds on attempt 1", steps: [res(200)], expect: { value: { ok: true }, calls: 1, sleeps: [] } },
    { name: "503,503,200 succeeds on attempt 3", steps: [res(503), res(503), res(200)], expect: { value: { ok: true }, calls: 3, sleeps: [1000, 2000] } },
    { name: "503 x3 -> Maximum attempts reached (all bodies cancelled)", steps: [res(503)], expect: { error: "Maximum attempts reached", calls: 3, sleeps: [1000, 2000], check: (v, e, ctx) => allCancelled(ctx) } },
    { name: "429 Retry-After:0 then 200", steps: [res(429, { "Retry-After": "0" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [0] } },
    { name: "429 no header -> 3s fallback", steps: [res(429), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [3000] } },
    { name: "429 x3 -> Maximum rate limit attempts reached (all bodies cancelled)", steps: [res(429, { "Retry-After": "0" })], expect: { error: "Maximum rate limit attempts reached", calls: 3, sleeps: [0, 0], check: (v, e, ctx) => allCancelled(ctx) } },
    { name: "TimeoutError x3 -> Maximum timeout attempts reached", steps: [reject(timeoutErr)], expect: { error: "Maximum timeout attempts reached", calls: 3, sleeps: [1000, 2000] } },
    { name: "404 -> HTTP error: 404 immediately (body cancelled)", steps: [res(404)], expect: { error: "HTTP error: 404", calls: 1, sleeps: [], check: (v, e, ctx) => allCancelled(ctx) } },
    {
        name: "ECONNRESET x3 -> Maximum network failure attempts reached", steps: [reject(() => netErr("ECONNRESET"))],
        // sleeps.length === 2 proves there is no wait after the final attempt.
        expect: { error: "Maximum network failure attempts reached", calls: 3, sleeps: [1000, 2000], check: (v, e) => assert.strictEqual(e.cause?.cause?.code, "ECONNRESET", "original cause preserved") },
    },
    { name: "ECONNRESET then 200 -> succeeds on attempt 2", steps: [reject(() => netErr("ECONNRESET")), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [1000] } },
    { name: "EAI_AGAIN x2 then 200 -> succeeds on attempt 3", steps: [reject(() => netErr("EAI_AGAIN")), reject(() => netErr("EAI_AGAIN")), res(200)], expect: { value: { ok: true }, calls: 3, sleeps: [1000, 2000] } },
    { name: "AggregateError(ECONNREFUSED) then 200 -> succeeds on attempt 2", steps: [reject(() => aggregateNetErr("ECONNREFUSED")), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [1000] } },
    { name: "ERR_INVALID_URL TypeError -> rethrown on attempt 1", steps: [reject(() => new TypeError("Failed to parse URL from not a url", { cause: Object.assign(new TypeError("Invalid URL"), { code: "ERR_INVALID_URL" }) }))], expect: { error: "Failed to parse URL from not a url", calls: 1, sleeps: [] } },
    { name: "TypeError without cause -> rethrown on attempt 1", steps: [reject(() => new TypeError("x is not a function"))], expect: { error: "x is not a function", calls: 1, sleeps: [] } },
    { name: "ENOTFOUND -> not retried, rethrown on attempt 1", steps: [reject(() => netErr("ENOTFOUND"))], expect: { error: "fetch failed", calls: 1, sleeps: [] } },

    // ----- response body reading -----
    { name: "body TimeoutError then 200 -> retried, succeeds on attempt 2", steps: [bodyFails(timeoutErr), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [1000] } },
    { name: "body TimeoutError x3 -> Maximum timeout attempts reached", steps: [bodyFails(timeoutErr)], expect: { error: "Maximum timeout attempts reached", calls: 3, sleeps: [1000, 2000] } },
    { name: "body stalls until real 50ms timeout fires, then 200 -> succeeds", steps: [bodyStallsUntilAbort(), res(200)], opts: { timeoutMs: 50 }, expect: { value: { ok: true }, calls: 2, sleeps: [1000] } },
    { name: "body UND_ERR_SOCKET mid-read then 200 -> retried, succeeds", steps: [bodyFails(() => new TypeError("terminated", { cause: Object.assign(new Error("other side closed"), { code: "UND_ERR_SOCKET" }) })), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [1000] } },
    {
        name: "malformed JSON -> not retried, SyntaxError cause, URL redacted",
        url: "https://user:s3cret@example.test/v1/items?token=abc123#frag",
        steps: [res(200, {}, "<html>proxy error</html>")],
        expect: {
            error: "Invalid JSON response from https://example.test/v1/items", calls: 1, sleeps: [],
            check: (v, e) => {
                assert.ok(e.cause instanceof SyntaxError, "cause is SyntaxError");
                for (const secret of ["s3cret", "user", "token", "abc123", "frag"]) assert.ok(!e.message.includes(secret), `message leaks ${secret}`);
            },
        },
    },
    { name: "empty 200 body -> Invalid JSON response, not retried", steps: [res(200, {}, "")], expect: { error: "Invalid JSON response from http://test.invalid/", calls: 1, sleeps: [] } },

    // ----- Retry-After parsing and cap -----
    { name: "Retry-After HTTP-date +10s -> waits 10000ms", steps: [res(429, { "Retry-After": httpDate(10) }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [10000] } },
    { name: "Retry-After HTTP-date in the past -> waits 0ms", steps: [res(429, { "Retry-After": httpDate(-60) }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [0] } },
    { name: "Retry-After exactly 30 (at cap) -> allowed", steps: [res(429, { "Retry-After": "30" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [30000] } },
    {
        name: "Retry-After 120 (over cap) -> fails fast, no wait, deferrable, body cancelled", steps: [res(429, { "Retry-After": "120" })],
        expect: { error: "Retry-After of 120s exceeds maximum of 30s", calls: 1, sleeps: [], check: (v, e, ctx) => { assert.strictEqual(e.retryAfterSeconds, 120); allCancelled(ctx); } },
    },
    { name: "Retry-After HTTP-date +120s (over cap) -> fails fast", steps: [res(429, { "Retry-After": httpDate(120) })], expect: { error: "Retry-After of 120s exceeds maximum of 30s", calls: 1, sleeps: [], check: (v, e) => assert.strictEqual(e.retryAfterSeconds, 120) } },
    { name: "Retry-After 'soon' (unparseable) -> 3s fallback", steps: [res(429, { "Retry-After": "soon" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [3000] } },
    { name: "Retry-After '-5' (negative, not a date) -> 3s fallback", steps: [res(429, { "Retry-After": "-5" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [3000] } },
    { name: "Retry-After blank -> 3s fallback", steps: [res(429, { "Retry-After": "   " }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [3000] } },
    { name: "Retry-After '5s' (malformed numeric, not a date) -> 3s fallback", steps: [res(429, { "Retry-After": "5s" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [3000] } },
    // V8's lenient Date.parse() reads these as 2001 dates (a past date -> 0ms wait).
    // The day-name guard must reject them so they use the documented fallback.
    { name: "Retry-After '- 5' (malformed negative; Date.parse would accept) -> 3s fallback", steps: [res(429, { "Retry-After": "- 5" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [3000] } },
    { name: "Retry-After '1,5' (malformed numeric; Date.parse would accept) -> 3s fallback", steps: [res(429, { "Retry-After": "1,5" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [3000] } },

    // ----- jitter -----
    { name: "jitter random=0.5 -> 1250ms, 2500ms", steps: [res(503)], opts: { random: () => 0.5 }, expect: { error: "Maximum attempts reached", calls: 3, sleeps: [1250, 2500] } },
    {
        name: "jitter random~1 -> below +50% bound, never below base", steps: [res(503)], opts: { random: () => 0.999999 },
        expect: { error: "Maximum attempts reached", calls: 3, check: (v, e, ctx) => {
            const [a, b] = ctx.sleeps;
            assert.ok(a >= 1000 && a < 1500 && b >= 2000 && b < 3000, `delays ${ctx.sleeps}`);
        } },
    },

    // ----- body cancellation before retry -----
    {
        name: "503 then 200 -> 503 body cancelled, 200 body read", steps: [res(503), res(200)],
        expect: { value: { ok: true }, calls: 2, sleeps: [1000], check: (v, e, ctx) => {
            assert.ok(ctx.responses[0].cancelled && !ctx.responses[0].read, "503 body cancelled unread");
            assert.ok(ctx.responses[1].read && !ctx.responses[1].cancelled, "200 body read, not cancelled");
        } },
    },
    { name: "429 then 200 -> 429 body cancelled before retry", steps: [res(429, { "Retry-After": "0" }), res(200)], expect: { value: { ok: true }, calls: 2, sleeps: [0], check: (v, e, ctx) => assert.ok(ctx.responses[0].cancelled, "429 body cancelled") } },

    // ----- default wiring (real timer and Math.random; lower bound only) -----
    { name: "defaults: real sleep and jitter, 503 then 200 -> waits >= 1000ms", real: true, steps: [res(503), res(200)], expect: { value: { ok: true }, calls: 2, minMs: 1000 } },
];

// ---------- runner ----------
// Fail closed: if the process exits before the suite finishes (for example a
// promise that never settles), the exit code stays 1 instead of a silent 0.
process.exitCode = 1;
// AbortSignal.timeout() timers do not keep the event loop alive; this does,
// so a stalled mock body still reaches its timeout.
const keepAlive = setInterval(() => {}, 1000);

(async () => {
    const realLog = console.log;
    const suiteStart = Date.now();
    let failed = 0;
    try {
        for (const c of cases) {
            const ctx = { responses: [], sleeps: [], calls: 0 };
            globalThis.fetch = async (url, init) => {
                const step = c.steps[Math.min(ctx.calls++, c.steps.length - 1)];
                return step(ctx, init);
            };
            const hooks = c.real ? {} : {
                sleep: async ms => { ctx.sleeps.push(ms); },
                random: () => 0,
                now: () => FIXED_NOW,
            };
            const options = { ...hooks, ...c.opts };

            console.log = () => {};
            const t0 = Date.now();
            let value, error;
            try { value = await fetchData(c.url || "http://test.invalid/", options); } catch (e) { error = e; }
            const ms = Date.now() - t0;
            console.log = realLog;

            const exp = c.expect;
            try {
                if (exp.error) assert.strictEqual(error?.message, exp.error);
                else { assert.ifError(error); assert.deepStrictEqual(value, exp.value); }
                assert.strictEqual(ctx.calls, exp.calls, "attempt count");
                if (exp.sleeps) assert.deepStrictEqual(ctx.sleeps, exp.sleeps, "recorded delays");
                if (exp.minMs) assert.ok(ms >= exp.minMs - 50, `took ${ms}ms, expected >= ${exp.minMs}`);
                if (exp.check) exp.check(value, error, ctx);
                realLog(`PASS  ${c.name}  (${ms}ms)`);
            } catch (e) {
                failed++;
                realLog(`FAIL  ${c.name}: ${e.message}`);
            }
        }
    } finally {
        console.log = realLog;
        globalThis.fetch = realFetch;
        clearInterval(keepAlive);
    }
    const total = cases.length;
    realLog(`${total - failed}/${total} passed in ${Date.now() - suiteStart}ms`);
    realLog(failed ? `${failed} FAILED` : "ALL PASSED");
    process.exitCode = failed ? 1 : 0;
})();
