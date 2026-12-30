// Workflow exit-code tests: runs reliable_fetch.js and api_chaining.js as child
// processes with fetch mocked (tests/fixtures/mock_fetch.js), and checks the
// exit code, stderr and stdout of each.
// Usage (from anywhere): node tests/workflow_exit_codes.test.js
// Set LIVE=1 to also run both scripts against the real jsonplaceholder API.
const assert = require("node:assert");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.join(__dirname, "..");
const mockPath = path.join(__dirname, "fixtures", "mock_fetch.js");

// Fail closed: the exit code only becomes 0 after every check has passed.
process.exitCode = 1;

const workflows = [
    {
        script: "reliable_fetch.js",
        failPrefix: "Request failed:",
        successStdout: ["Data retrieved:", "id: 15", "title: 'eveniet quod temporibus'"],
    },
    {
        script: "api_chaining.js",
        failPrefix: "Workflow failed:",
        successStdout: ["Customer ID: 2", "Final combined data:", '"ticket_id": 15', '"customer_name": "Ervin Howell"', '"customer_email": "Shanna@melissa.tv"'],
    },
];

function run(script, mockMode) {
    const args = mockMode ? ["--require", mockPath, script] : [script];
    const env = { ...process.env };
    if (mockMode) env.MOCK_MODE = mockMode; else delete env.MOCK_MODE;
    return spawnSync(process.execPath, args, { cwd: root, env, encoding: "utf8", timeout: 60000 });
}

const checks = [];
for (const w of workflows) {
    checks.push({
        name: `${w.script}: mocked success -> exit 0, empty stderr, expected output`,
        mode: "success", script: w.script,
        verify: r => {
            assert.strictEqual(r.status, 0, "exit code");
            assert.strictEqual(r.stderr, "", "stderr");
            for (const text of w.successStdout) assert.ok(r.stdout.includes(text), `stdout missing ${JSON.stringify(text)}`);
        },
    });
    for (const [mode, message] of [["404", "HTTP error: 404"], ["econnreset", "Maximum network failure attempts reached"]]) {
        checks.push({
            name: `${w.script}: mocked ${mode} -> exit 1, error on stderr only`,
            mode, script: w.script,
            verify: r => {
                assert.strictEqual(r.status, 1, "exit code");
                assert.strictEqual(r.stderr.trim(), `${w.failPrefix} ${message}`, "stderr");
                assert.ok(!r.stdout.includes(w.failPrefix), "error message leaked to stdout");
            },
        });
    }
    if (process.env.LIVE === "1") {
        checks.push({
            name: `${w.script}: LIVE jsonplaceholder -> exit 0, empty stderr`,
            mode: null, script: w.script,
            verify: r => {
                assert.strictEqual(r.status, 0, `exit code (stderr: ${r.stderr.trim()})`);
                assert.strictEqual(r.stderr, "", "stderr");
            },
        });
    }
}

const suiteStart = Date.now();
let failed = 0;
for (const c of checks) {
    const t0 = Date.now();
    const result = run(c.script, c.mode);
    const ms = Date.now() - t0;
    try {
        if (result.error) throw result.error;
        c.verify(result);
        console.log(`PASS  ${c.name}  (${ms}ms)`);
    } catch (e) {
        failed++;
        console.log(`FAIL  ${c.name}: ${e.message}`);
    }
}
console.log(`${checks.length - failed}/${checks.length} checks passed in ${Date.now() - suiteStart}ms${process.env.LIVE === "1" ? " (including live)" : ""}`);
console.log(failed ? `${failed} FAILED` : "ALL PASSED");
process.exitCode = failed ? 1 : 0;
