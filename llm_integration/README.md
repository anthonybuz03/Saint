# Local LLM Incident Classifier

A locally hosted cybersecurity incident classifier built with **Python**, **Ollama** and **Qwen3:8b**. An incident report goes in; a schema-validated classification and a deterministic routing decision come out. The anticipated failure cases (invalid input, suspected prompt injection, configuration errors, API failures, invalid model output and unexpected exceptions inside the classifier) are handled and tested, and each returns a `human_review` route instead of crashing.

> **Status:** portfolio / learning project. It has not been deployed to production and is not production-ready. See [Known limitations](#known-limitations).
>
> **Routes are labels, not actions.** `escalate`, `urgent_human_review` and `human_review` are values returned by the program. No alerts are sent, no tickets are created and no review queue is stored. Connecting routes to real notification or case-management systems is out of scope.

---

## Contents

- [Overview and engineering objectives](#overview-and-engineering-objectives)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Installation on Windows](#installation-on-windows)
- [Ollama setup](#ollama-setup)
- [Usage and example output](#usage-and-example-output)
- [How the pipeline protects itself](#how-the-pipeline-protects-itself)
- [Automated tests](#automated-tests)
- [Observed performance (single live run)](#observed-performance-single-live-run)
- [Known limitations](#known-limitations)
- [Future production improvements](#future-production-improvements)
- [Development process and AI assistance](#development-process-and-ai-assistance)

---

## Overview and engineering objectives

Incident triage is repetitive, time-sensitive and easy to get wrong. This project explores how a **locally hosted** LLM can assist with first-pass classification, with guardrails around the model so that it is not blindly trusted.

The classifier assigns:

| Field | Allowed values |
|---|---|
| `category` | `data_breach`, `vulnerability`, `ransomware`, `phishing`, `other` |
| `severity` | `low`, `medium`, `high`, `critical` |
| `confidence` | number from 0 to 1 (self-reported by the model) |
| `summary` | 1–500 characters |

Engineering objectives:

1. **Run the model locally.** Inference uses a locally hosted Ollama server (by default `http://localhost:11434`), and the application calls no cloud LLM API. Where the data actually goes depends on your `OLLAMA_BASE_URL` setting and your own environment; this project does not guarantee privacy or compliance.
2. **Don't trust raw model output.** Every model response is validated against a strict Pydantic schema before it is used.
3. **Keep decisions deterministic.** The LLM classifies; plain Python rules decide the route.
4. **Fail closed for anticipated failures.** The classifier handles invalid input, suspected prompt injection, configuration errors, network/HTTP failures, malformed responses, schema failures, and unexpected `Exception` subclasses raised inside `classify_incident`. Each returns a `human_review` route instead of crashing, and each path has automated tests.
5. **Log metadata only.** Diagnostic log calls are written to record metadata (event names, exception class names, counts, status codes, schema field names). Tests check that incident text, raw model output and exception messages do not appear in the logs for the covered scenarios.
6. **Stay testable offline.** The test suite mocks HTTP calls and does not need Ollama or a `.env` file.

---

## Architecture

```mermaid
flowchart TD
    A["Incident report (untrusted text)"] --> B{"Input validation<br/>string, non-empty, at most 10,000 chars"}
    B -- invalid --> HR1["invalid_input → human_review"]
    B -- valid --> C{"Security screening<br/>normalisation + regex heuristics"}
    C -- flagged --> HR2["security_flagged → human_review<br/>(LLM not called)"]
    C -- clean --> D["Prompt template<br/>incident wrapped in &lt;incident_data&gt; tags"]
    D --> E["LLM client<br/>retries + connect/read timeouts"]
    E <--> O[("Ollama · qwen3:8b<br/>localhost:11434")]
    E -- "config / network / malformed response" --> HR3["config_error / api_failed → human_review"]
    E -- response text --> F{"Pydantic strict schema"}
    F -- invalid --> HR4["validation_failed → human_review"]
    F -- valid --> G{"Deterministic router"}
    G --> R1["escalate"]
    G --> R2["urgent_human_review"]
    G --> R3["human_review"]
    G --> R4["standard_processing"]
    X["Unexpected exception inside classify_incident"] -.-> HR5["internal_error → human_review"]
```

Route boxes show the value the classifier returns. They are not connected to notification, ticketing or review-queue systems.

---

## Project structure

```
llm_integration/
├── README.md
├── incident_classifier.py   # Orchestrates the pipeline; prompt template; CLI entry point
├── llm_client.py            # Ollama HTTP client, retries, typed result and metrics
├── incident_schema.py       # Pydantic model for the classification output
├── incident_router.py       # Deterministic routing rules and safeguards
├── security_guard.py        # Heuristic prompt injection screening
├── config.py                # Explicit configuration loading and validation
├── diagnostics.py           # Safe structured key=value logging helper
├── practice/                # Early learning exercises, kept for reference
│   ├── metrics_practice.py
│   └── schema_practice.py
├── tests/                   # Offline unittest suite (89 tests)
│   ├── __init__.py
│   ├── test_classifier.py
│   ├── test_config.py
│   ├── test_llm_client.py
│   ├── test_router.py
│   ├── test_schema.py
│   └── test_security.py
├── .env.example             # Safe configuration template (no secrets)
├── .gitignore
└── requirements.txt         # Pinned direct dependencies
```

| Module | Responsibility |
|---|---|
| `incident_classifier.py` | Validates input, runs security screening, builds the prompt, calls the client, validates output, routes, and maps handled failures to a status with a `human_review` route. |
| `llm_client.py` | Sends requests to Ollama's `/api/generate` endpoint. Handles retries, requires the generated text, and parses optional performance metrics into `LLMMetrics`. Returns `LLMResult`. |
| `incident_schema.py` | `IncidentClassification`: strict types, no extra fields, no NaN/Infinity, allowed-value lists, confidence bounds, trimmed and length-limited summary. |
| `incident_router.py` | Turns a validated classification into a route using fixed, documented rules. |
| `security_guard.py` | Normalises text and reports which named injection patterns matched. |
| `config.py` | Reads `OLLAMA_*` settings only when `load_config()` is called; raises clear `ConfigurationError`s that name the setting without echoing its value. |
| `diagnostics.py` | `log_event()` produces single-line `event=... key=value` logs with bounded field lengths. |

---

## Installation on Windows

**Requirements:** Windows 10/11, Python 3.12 (developed on 3.12.10), and [Ollama](https://ollama.com).

```powershell
# 1. Clone the SAINT repository and open this project's folder
cd path\to\SAINT\llm_integration

# 2. Create a virtual environment
python -m venv .venv

# 3. Install pinned dependencies (no activation required)
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 4. Create your local configuration from the template
Copy-Item .env.example .env
```

### When PowerShell blocks `Activate.ps1`

If PowerShell's execution policy blocks `.venv\Scripts\Activate.ps1`, you don't need to activate the environment at all. Call the environment's interpreter directly:

```powershell
.venv\Scripts\python.exe incident_classifier.py
.venv\Scripts\python.exe -m unittest -v
```

Alternatively, allow scripts for the current PowerShell window only (this resets when the window closes):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### Configuration

`.env` is ignored by Git. `.env.example` documents the settings:

| Variable | Required | Default | Description |
|---|---|---|---|
| `OLLAMA_BASE_URL` | yes | — | Absolute `http://` or `https://` URL, e.g. `http://localhost:11434` |
| `OLLAMA_MODEL` | yes | — | Model name, e.g. `qwen3:8b` |
| `OLLAMA_CONNECT_TIMEOUT` | no | `5` | Seconds allowed to establish a connection |
| `OLLAMA_READ_TIMEOUT` | no | `120` | Maximum seconds **between bytes** (not a total deadline) |

If settings are missing or invalid, the classifier returns `status: config_error` with `route: human_review` and the error names the setting that is wrong without including its value.

---

## Ollama setup

1. Install Ollama for Windows from <https://ollama.com>. The Windows app runs the local server in the background on `http://localhost:11434`.
2. Pull the model (about 5.2 GB on disk):

   ```powershell
   ollama pull qwen3:8b
   ```

3. Confirm it is available:

   ```powershell
   ollama list
   ```

The client sends `"think": false`, a Qwen3-specific option that turns off the reasoning trace so only the JSON answer is returned. It also sends `"format": "json"` to request JSON output. An 8-billion-parameter model needs a fair amount of memory; a supported GPU makes inference much faster.

---

## Usage and example output

```powershell
.venv\Scripts\python.exe incident_classifier.py
```

The built-in sample incident:

> A company discovered unauthorized access to its customer database. Sensitive customer records may have been exposed.

Output from the verified live run. Model wording can differ between runs.

```text
INFO incident_classifier event=classification_succeeded attempts=1 category=data_breach route=escalate severity=high

--- Incident Classification ---
{
    "status": "success",
    "classification": {
        "category": "data_breach",
        "severity": "high",
        "confidence": 0.95,
        "summary": "A company discovered unauthorized access to its customer database, potentially exposing sensitive customer records."
    },
    "route": "escalate"
}

--- AI Performance Metrics ---
Model:         qwen3:8b
Input tokens:  196
Output tokens: 50
Total time:    7.44 s
Throughput:    66.92 tokens/s
```

Programmatic use:

```python
from incident_classifier import classify_incident

result = classify_incident("An employee reported a suspicious password-reset email.")
print(result["status"], result["route"])
```

Every result has the same four keys: `status`, `classification`, `route` and `metrics`.

---

## How the pipeline protects itself

### 1. Input validation
Input must be a non-empty string of at most 10,000 characters; otherwise the result is `invalid_input`. This is a character limit, not a token limit.

### 2. Security screening (heuristic)
`security_guard.py` first normalises text:

1. Unicode **NFKC** (e.g. full-width `ＩＧＮＯＲＥ` becomes `IGNORE`)
2. invisible format characters removed (zero-width space, BOM)
3. `casefold()` lowercasing
4. whitespace runs collapsed to a single space

It then checks named regular expressions for:
- instruction-override phrases
- system-prompt extraction
- role reassignment
- "new instructions:" phrasing
- attempts to set the severity or confidence
- the `<incident_data>` delimiter tags
- chat-template control tokens such as `<|im_start|>`

If anything matches, the result is `security_flagged` and **the LLM is not called** (tests verify this for the covered attack variants). Only the names of the matched patterns are logged.

The prompt template also labels the incident as **untrusted data** and instructs the model not to follow instructions inside it. Models do not reliably obey such instructions, which is why the later layers exist.

> ⚠️ **This screening is heuristic, not comprehensive prompt injection protection.** Rewording, other languages, look-alike characters from other alphabets, encodings such as base64, and instructions split across sentences can bypass it. It is one layer of defence in depth, alongside schema validation and deterministic routing.

### 3. Strict Pydantic validation
`IncidentClassification` uses `strict=True`, `extra="forbid"` and `allow_inf_nan=False`. Responses are rejected if they contain:
- strings where numbers belong (`"0.95"`)
- booleans where numbers belong
- unknown keys
- out-of-range confidence
- values outside the allowed lists
- empty or whitespace-only summaries
- summaries longer than 500 characters

Rejected output returns `validation_failed`.

### 4. Deterministic routing
Rules in `incident_router.py`; the first match wins:

| # | Condition | Route |
|---|---|---|
| 1 | Missing or invalid confidence or severity | `human_review` |
| 2 | Category is `ransomware` or `data_breach` | `escalate` (regardless of confidence or severity) |
| 3 | Severity `critical` and confidence < 0.85 | `urgent_human_review` |
| 4 | Any other confidence < 0.85 | `human_review` |
| 5 | Severity `high` or `critical` | `escalate` |
| 6 | Otherwise | `standard_processing` |

A confidence of exactly **0.85** counts as confident.

The router only returns a route name. `escalate` means "this result should be treated as urgent"; `human_review` and `urgent_human_review` mean "a person should check this result". The project does not notify anyone, assign reviewers, or store items in a queue.

> ⚠️ **Model-reported confidence is uncalibrated.** The model writes the number into its own answer. `0.95` does not mean "correct 95% of the time", and input text can influence it. That is why rules 2 and 3 do not rely on confidence.

### 5. Retry behaviour
- At most **3 total attempts**, with exponential backoff of 1s and then 2s.
- Separate **connect (5s) and read (120s)** timeouts.
- **Retried:** connection errors, timeouts, and HTTP 500/502/503/504.
- **Not retried:** other 4xx/5xx responses, invalid URLs, and malformed successful responses (non-JSON body or missing generated text).
- The read timeout limits the wait between bytes. It is **not a total deadline**, so a worst-case request can take several minutes.
- A retry can make the model **process the same prompt again**, which duplicates computation.

### 6. Failure handling

These are the failure categories the classifier handles explicitly; each has automated tests. The final safety net catches Python `Exception` subclasses raised inside `classify_incident`. It does not catch process-level events such as `KeyboardInterrupt`, the process being killed, or the machine running out of memory.

| Status | Cause | Route |
|---|---|---|
| `success` | Valid classification | from the router |
| `invalid_input` | Wrong type, empty or too long | `human_review` |
| `security_flagged` | Injection heuristic matched | `human_review` |
| `config_error` | Missing or invalid settings | `human_review` |
| `api_failed` | Network/HTTP failure after retries, or unusable response | `human_review` |
| `validation_failed` | Output failed the schema | `human_review` |
| `internal_error` | Unexpected exception inside the classifier | `human_review` |

Optional metrics that are missing, null, of the wrong type, negative, non-finite or zero-duration are reported as `null`. Tests confirm that these cases do not fail the classification.

---

## Automated tests

The suite uses the standard library `unittest`. It is **offline and deterministic**:
- `requests.post` and `time.sleep` are mocked.
- Configuration is passed in directly.
- No test needs Ollama or a `.env` file.

```powershell
.venv\Scripts\python.exe -m unittest -v
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Both commands discover the same 89 tests.

| File | Tests | Covers |
|---|---:|---|
| `test_llm_client.py` | 27 | Payload and timeouts; missing, invalid, negative and zero metrics; missing response text; non-JSON bodies; retry success; retry exhaustion; non-retryable 4xx/5xx; sleep schedule; log safety; classifier + client integration with only HTTP mocked |
| `test_classifier.py` | 19 | Success path; validation, API, config and internal failures; invalid inputs; security variants never calling the LLM; protected-category routing; logs excluding incident text and model output; prompt template |
| `test_router.py` | 12 | 0.85 boundary; protected categories across all severities and confidences; critical low-confidence handling; malformed classifications |
| `test_security.py` | 12 | Original phrases; whitespace, Unicode and wording variants; delimiter and chat-template tokens; reduced false positives; non-string input |
| `test_schema.py` | 10 | Strict types; extra and missing fields; NaN/Infinity; summary trimming and length; confidence bounds |
| `test_config.py` | 9 | Required settings; URL and timeout validation; error messages not echoing values; no `.env` loading at import time |
| **Total** | **89** | |

> ⚠️ **Passing unit tests does not establish model accuracy.** The tests check that the software behaves correctly around the model (parsing, validation, routing, retries, failure handling). They do not measure whether Qwen3 classifies real incidents correctly. That would require a labelled evaluation dataset, which this project does not yet include.

---

## Observed performance (single live run)

These numbers come from **one manually verified live run** of the built-in sample incident on the author's local machine. They are not a benchmark and will vary with hardware, model state (cold vs. warm), prompt length and Ollama version.

| Metric | Observed value |
|---|---|
| Model | `qwen3:8b` |
| Classification | `data_breach`, severity `high`, confidence `0.95` |
| Route | `escalate` |
| API attempts | 1 |
| Input tokens | 196 |
| Output tokens | 50 |
| Total request time | 7.44 s |
| Generation throughput | 66.92 tokens/s |
| Automated test run | 89 tests passed in 0.389 s |

Generation throughput is output tokens divided by Ollama's reported generation time, so it excludes prompt processing and model loading.

---

## Known limitations

- **Not production-deployed.** Single-process command-line tool with no service interface.
- **Routes are not actions.** `escalate` and the review routes are returned values only; nothing sends alerts, creates tickets or stores a review queue.
- **Locally hosted, not a privacy guarantee.** Data handling depends on where `OLLAMA_BASE_URL` points and how the host machine is secured.
- **Confidence is uncalibrated,** and the 0.85 threshold has not been tuned against data.
- **Prompt injection screening is heuristic** and can be bypassed. A manipulated but schema-valid classification can still get through; the routing safeguards and human review are the backstop.
- **Model accuracy has not been evaluated.** There is no labelled dataset or accuracy, precision or recall measurement.
- **No total request deadline.** Worst-case latency across retries can reach several minutes.
- **The 10,000-character input limit is not a token limit;** very long inputs may still exceed the model's context window.
- **English-centric** heuristics and prompt.
- **Only direct dependencies are pinned.** There is no lock file, hash verification or vulnerability scanning.
- **No persistence or audit trail.** Results and logs are not stored.

## Future production improvements

- Labelled evaluation dataset, with accuracy and confusion-matrix reporting, and confidence calibration.
- Overall request deadline and cancellation.
- Stronger injection defences, such as a dedicated classifier model or output-consistency checks, plus red-team test sets.
- Service interface with authentication, rate limiting and request queueing.
- Integration of routes with real alerting, ticketing or case-management systems, and a persistent human review queue.
- Persistent, tamper-evident audit logging and monitoring dashboards.
- Prompt and model versioning recorded with each result.
- Token-aware input limits.
- Lock file with hashes, dependency scanning, and CI (tests, linting, type checking).

---

## Development process and AI assistance

This project was built in two stages.

**Stage 1: guided hands-on development.** I completed the original implementation and the initial 14 automated tests through guided, hands-on development as part of a structured AI engineering learning path. This stage covered:
- the Ollama client
- the Pydantic schema
- the prompt injection guard
- the router and classifier
- the practice scripts in `practice/`
- 14 mocked unit tests

**Stage 2: Claude Code-assisted auditing, refactoring and test expansion.** I then used **Claude Code** (Anthropic's AI coding assistant) in two supervised phases:

1. **Read-only engineering audit.** Claude Code reviewed the code, ran the baseline tests, and produced findings ranked by severity. It identified, among others:
   - a crash caused by missing metrics
   - injection-filter bypasses
   - a missing catch-all exception handler
   - silent configuration failures
   - a test discovery gap where `python -m unittest` ran 0 tests
2. **Refactoring and regression testing.** After I approved a defined list of fixes, Claude Code refactored the modules and expanded the suite from 14 to 89 automated tests. The work covered:
   - safe metric parsing
   - retries
   - configuration validation
   - routing safeguards
   - safe logging
   - stronger screening

I set the scope and policy decisions, including the protected-category routing rule and keeping the practice scripts. I reviewed the changes and manually verified the test results and the live Ollama run reported above.

A large share of the current code and tests was written by Claude Code under my direction. I remain responsible for the scope, the design decisions, verifying the results and the published project.

---

## License

This project is covered by the MIT License in the root of the parent SAINT repository.
