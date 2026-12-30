// Integration tests: real Node fetch against a throwaway local HTTP server (no internet).
// Usage (from anywhere): node tests/integration.test.js
const assert = require("node:assert");
const http = require("node:http");
const path = require("node:path");

const { fetchData } = require(path.join(__dirname, "..", "api_client.js"));

// Fail closed: the exit code only becomes 0 after every scenario has passed.
process.exitCode = 1;

const hits = {};
const serverEvents = [];
const server = http.createServer((req, res) => {
    const route = new URL(req.url, "http://x").pathname;
    const n = (hits[route] = (hits[route] || 0) + 1);

    if (route === "/stall") { // headers + partial body, then nothing
        res.writeHead(200, { "Content-Type": "application/json" });
        res.write('{"partial":');
        return;
    }
    if (route === "/badjson") {
        res.writeHead(200, { "Content-Type": "application/json" });
        return res.end("<html>proxy error</html>");
    }
    if (route === "/ratelimit-long") {
        res.writeHead(429, { "Retry-After": "120" });
        return res.end("slow down");
    }
    if (route === "/ratelimit-date") {
        if (n === 1) {
            res.writeHead(429, { "Retry-After": new Date(Date.now() + 2000).toUTCString() });
            return res.end("slow down");
        }
        res.writeHead(200); return res.end('{"ok":"after-date"}');
    }
    if (route === "/reset-midbody") { // headers, partial body, then kill the socket
        if (n === 1) {
            res.writeHead(200, { "Content-Type": "application/json" });
            res.write('{"partial":');
            return setTimeout(() => req.socket.destroy(), 50);
        }
        res.writeHead(200); return res.end('{"ok":"after-reset"}');
    }
    if (route === "/flaky-bigbody") { // 503 with a slow, large body the client should cancel
        if (n === 1) {
            res.writeHead(503, { "Content-Type": "text/plain" });
            let chunks = 0;
            const timer = setInterval(() => {
                if (chunks++ >= 200) { clearInterval(timer); return res.end(); }
                res.write("x".repeat(64 * 1024));
            }, 20);
            res.on("close", () => {
                clearInterval(timer);
                serverEvents.push(`503 body closed early=${!res.writableFinished} after ${chunks} of 200 chunks`);
            });
            return;
        }
        res.writeHead(200); return res.end('{"ok":"after-503"}');
    }
    res.writeHead(404); res.end();
});

let failed = 0;

async function check(name, route, opts, expectFn) {
    const realLog = console.log; const logs = [];
    console.log = (...a) => logs.push(a.join(" "));
    const key = route.split("?")[0]; const t0 = Date.now(); let value, error;
    try { value = await fetchData(`http://127.0.0.1:${server.address().port}${route}`, opts); } catch (e) { error = e; }
    const ms = Date.now() - t0;
    console.log = realLog;
    let verdict;
    try { expectFn({ value, error, ms, hits: hits[key] || 0 }); verdict = "PASS"; } catch (e) { verdict = `FAIL (${e.message})`; failed++; }
    console.log(`${verdict}  ${name}  [${ms}ms, ${hits[key] || 0} request(s)] -> ${error ? "error: " + error.message : JSON.stringify(value)}`);
    console.log(`        client log: ${logs.join(" | ")}`);
}

server.listen(0, "127.0.0.1", async () => {
    const suiteStart = Date.now();
    try {
        // timeoutMs is shortened from 5000 to 300 only to keep this run fast.
        await check("(a) stalled body -> real timeout, 3 attempts", "/stall", { timeoutMs: 300 },
            r => { assert.strictEqual(r.error?.message, "Maximum timeout attempts reached"); assert.strictEqual(r.hits, 3); });
        await check("(b) malformed JSON -> 1 attempt, redacted URL", "/badjson?token=s3cret", {},
            r => { assert.match(r.error?.message, /^Invalid JSON response from http:\/\/127\.0\.0\.1:\d+\/badjson$/); assert.ok(r.error.cause instanceof SyntaxError); assert.strictEqual(r.hits, 1); });
        await check("(c) 429 Retry-After 120 -> fails fast, no wait", "/ratelimit-long", {},
            r => { assert.match(r.error?.message, /exceeds maximum of 30s/); assert.strictEqual(r.hits, 1); assert.ok(r.ms < 1000); });
        await check("(d) 429 Retry-After HTTP-date ~+2s -> real wait, then success", "/ratelimit-date", {},
            r => { assert.deepStrictEqual(r.value, { ok: "after-date" }); assert.strictEqual(r.hits, 2); assert.ok(r.ms >= 900); });
        await check("(e) socket reset mid-body -> classified, retried, success", "/reset-midbody", {},
            r => { assert.deepStrictEqual(r.value, { ok: "after-reset" }); assert.strictEqual(r.hits, 2); });
        await check("(f) 503 with large slow body -> body cancelled, retry succeeds", "/flaky-bigbody", {},
            r => { assert.deepStrictEqual(r.value, { ok: "after-503" }); assert.strictEqual(r.hits, 2); });

        await new Promise(r => setTimeout(r, 200));
        console.log(`        server saw: ${serverEvents.join("; ") || "(no close event)"}`);
        if (!serverEvents.some(e => e.includes("closed early=true"))) {
            console.log("FAIL  (f) 503 body was not cancelled early");
            failed++;
        }
    } finally {
        server.close();
        server.closeAllConnections();
    }
    console.log(`${6 - Math.min(failed, 6)}/6 scenarios passed in ${Date.now() - suiteStart}ms`);
    console.log(failed ? `${failed} FAILED` : "ALL PASSED");
    process.exitCode = failed ? 1 : 0;
});
