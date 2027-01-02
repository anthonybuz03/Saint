# SAINT | Python Automation Engineering Portfolio

**Developed by Anthony Buzea**

Python Automation | REST API Integration | Workflow Reliability | AI Operations Engineering

## Overview

SAINT is a collection of hands-on Python automation projects designed around real-world business integration challenges.

The portfolio demonstrates REST API integration, defensive programming, structured data transformation, credential management, automated pagination, resilient workflow execution, and failure recovery.

These personal, enterprise-inspired projects were developed through hands-on learning, guided technical exercises, debugging, and manual integration testing.

## Project Portfolio

| Project | Engineering Focus | Source Code |
|---|---|---|
| 01 — Customer Support Ticket Enrichment | Request chaining and cross-system validation | [View Project](support_ticket_api.py) |
| 02 — Customer Profile Validation | Data validation and exception handling | [View Project](user_profile_assessment.py) |
| 03 — Resilient Ticket Collector | Pagination, retry policies, and failure recovery | [View Project](advanced_api/ticket_collector_assessment.py) |
| 04 — Reliable API Collector | Collection tracking and partial failure handling | [View Project](advanced_api/reliable_api_collector.py) |
| 05 — Automatic Pagination | Automated multi-page data retrieval | [View Project](advanced_api/automatic_pagination.py) |
| 06 — Rate-Limit Handling | HTTP 429, server errors, and exponential backoff | [View Project](advanced_api/rate_limit.py) |
| 07 — Bearer Token Integration | Environment-based credential configuration | [View Project](advanced_api/authenticated_api.py) |
| 08 — API Key Integration | API key header transmission | [View Project](advanced_api/api_key_auth.py) |

## Technical Skills

| Category | Demonstrated Skills |
|---|---|
| Programming | Python, reusable functions, conditional logic, nested loops |
| API Integration | REST APIs, HTTP headers, request chaining, pagination |
| Data Processing | JSON serialization, data validation, structured transformation |
| Reliability | Bounded retries, exponential backoff, timeout handling |
| Error Handling | HTTP status validation, targeted exception handlers, graceful failure |
| Credential Management | Environment variables, dotenv, bearer tokens, API key headers |
| Testing | Manual integration testing, negative testing, fault injection |
| Development | Git, GitHub, VS Code, virtual environments, technical documentation |

---

## Project 01 — Customer Support Ticket Enrichment

### Business Problem

Customer support systems may store ticket information separately from customer profile data. Manually retrieving information across multiple systems creates unnecessary operational effort.

### Solution

A Python automation that retrieves support tickets, validates customer identifiers, retrieves associated customer profiles, and combines the information into a standardized JSON payload.

### Key Features

- Chained REST API requests
- Reusable API functions
- Cross-system customer ID matching
- Request timeout handling
- Bounded retries
- Exponential backoff
- Structured JSON output

### System Architecture

```mermaid
flowchart TD
    A[Start Automation] --> B[Retrieve Support Ticket]
    B --> C{HTTP 200?}
    C -->|No| X[Handle Error]
    C -->|Yes| D[Extract Customer ID]
    D --> E{Valid Customer ID?}
    E -->|No| X
    E -->|Yes| F[Retrieve Customer Profile]
    F --> G{HTTP 200?}
    G -->|No| X
    G -->|Yes| H{Customer IDs Match?}
    H -->|No| X
    H -->|Yes| I[Combine Ticket and Customer Data]
    I --> J[Generate JSON Payload]
    J --> K[Complete]
```

### Project Resources

- [Source Code](support_ticket_api.py)
- [Example JSON Output](examples/support_ticket_output.json)

---

## Project 02 — Customer Profile Validation

### Business Problem

External integrations can introduce incomplete or malformed customer records into downstream business systems.

### Solution

A Python automation that retrieves customer profiles, validates required data fields, and generates standardized JSON output while handling API and validation failures.

### Key Features

- HTTP status validation
- Positive integer ID validation
- Nonempty email string validation
- Fail-fast error handling
- Targeted exception handlers
- Bounded timeout retries
- Formatted JSON output

### System Architecture

```mermaid
flowchart TD
    A[Start Automation] --> B[Retrieve User Profile]
    B --> C{HTTP 200?}
    C -->|No| X[Handle Error]
    C -->|Yes| D[Extract User Information]
    D --> E{Valid User ID?}
    E -->|No| X
    E -->|Yes| F{Nonempty Email String?}
    F -->|No| X
    F -->|Yes| G[Build Structured Dictionary]
    G --> H[Serialize to JSON]
    H --> I[Complete]
```

### Functional Testing

| Test Scenario | Result |
|---|---|
| Successful API request | PASS |
| HTTP 404 response | PASS |
| Invalid user ID | PASS |
| Empty email | PASS |
| Simulated persistent timeout | PASS |

### Project Resources

- [Source Code](user_profile_assessment.py)
- [Example JSON Output](examples/customer_profile_output.json)
- [Testing Documentation](docs/TESTING.md)

---

## Project 03 — Advanced API Integration & Reliability

### Featured Implementation: Resilient Ticket Collector

### Business Problem

Automated workflows that depend on external APIs must account for rate limits, temporary service outages, request timeouts, and incomplete data collection.

Without appropriate reliability controls, failures can interrupt business processes or cause incomplete data to be incorrectly treated as successful output.

### Solution

A Python API collector that retrieves paginated mock support records while implementing bounded retries, rate-limit handling, exponential backoff, and explicit collection completion tracking.

### Key Features

- Automated pagination
- Configurable maximum-page limits
- HTTP 429 rate-limit handling
- Retry-After header processing
- Temporary server error recovery
- Request timeout recovery
- Maximum retry limits
- Partial result preservation in memory
- Explicit collection completion tracking
- Collection summary reporting

### System Architecture

```mermaid
flowchart TD
    A[Start Collection] --> B[Request Current Page]
    B --> C{Request Outcome}
    C -->|HTTP 200| D{Empty Page?}
    C -->|HTTP 429| E{Retry Available?}
    C -->|Server Error or Timeout| F{Retry Available?}
    C -->|Other Failure| G[Stop Collection]
    E -->|Yes| H[Process Retry-After]
    F -->|Yes| I[Calculate Backoff Delay]
    E -->|No| G
    F -->|No| G
    H --> J[Wait]
    I --> J
    J --> B
    D -->|Yes| K[Mark Collection Complete]
    D -->|No| L[Append Records]
    L --> M{Page Limit Reached?}
    M -->|No| N[Increment Page]
    N --> B
    M -->|Yes| G
    G --> O[Preserve Partial Results in Memory]
    O --> P[Report Incomplete Collection]
    K --> Q[Display Summary]
    P --> Q
```

### Reliability Controls

| Failure Condition | Implemented Behavior |
|---|---|
| HTTP 429 | Uses Retry-After or fallback delay |
| HTTP 500, 502, 503, 504 | Retries with exponential backoff |
| Request timeout | Retries within configured attempt limits |
| Invalid Retry-After | Uses a fallback delay |
| Maximum attempts reached | Stops collection |
| Maximum pages reached | Reports potentially incomplete collection |
| Empty successful page | Marks collection complete |
| Persistent failure | Preserves previously collected records in memory |

### Manual Integration Testing

| Test Scenario | Records Collected | Collection Complete | Result |
|---|---:|---|---|
| Normal collection | 100 | Yes | PASS |
| Maximum-page limit | 60 | No | PASS |
| Temporary HTTP 503 | 100 | Yes | PASS |
| Persistent HTTP 503 | 20 | No | PASS |

All four featured-project manual integration tests passed.

Rate-limit and timeout behavior were exercised separately in supporting development scripts.

### Project Resources

- [Featured Ticket Collector](advanced_api/ticket_collector_assessment.py)
- [Advanced API Documentation](advanced_api/README.md)
- [Integration and Failure Recovery Tests](advanced_api/TESTING.md)
- [All Advanced API Projects](advanced_api/)

---

## Shared Reliability Patterns

The portfolio demonstrates reusable reliability patterns across multiple automation workflows.

### Bounded Retry Mechanism

```mermaid
flowchart TD
    A[Send API Request] --> B{Timeout?}
    B -->|No| C[Return HTTP Response]
    B -->|Yes| D{Final Attempt?}
    D -->|Yes| E[Raise Exception or Stop Collection]
    D -->|No| F[Calculate Backoff Delay]
    F --> G[Wait]
    G --> A
```

Implemented reliability principles include:

- Configurable request timeouts
- Bounded retry attempts
- Exponential backoff
- Validation before downstream processing
- Explicit error reporting
- Preservation of partial results during collection failures
- Separation of credentials from application code

## Repository Structure

```text
Saint/
├── advanced_api/
│   ├── README.md
│   ├── TESTING.md
│   ├── .env.example
│   ├── api_key_auth.py
│   ├── authenticated_api.py
│   ├── automatic_pagination.py
│   ├── rate_limit.py
│   ├── reliable_api_collector.py
│   └── ticket_collector_assessment.py
├── docs/
│   └── TESTING.md
├── examples/
│   ├── customer_profile_output.json
│   └── support_ticket_output.json
├── support_ticket_api.py
├── user_profile_assessment.py
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3 | Automation and application logic |
| Requests | HTTP communication |
| Python-dotenv | Environment variable management |
| JSON | Structured data transformation |
| JSONPlaceholder | Simulated REST API records |
| HTTPBin | HTTP behavior and header testing |
| Visual Studio Code | Development and debugging |
| Windows PowerShell | Command-line execution |
| Git and GitHub | Version control and documentation |
| Mermaid | System architecture diagrams |

## Installation and Usage

### Prerequisites

- Python 3.10 or newer
- Git
- Internet connection

### 1. Clone the repository

```bash
git clone https://github.com/anthonybuz03/Saint.git
cd Saint
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Run Customer Support Ticket Enrichment

```powershell
.\.venv\Scripts\python.exe support_ticket_api.py
```

### 5. Run Customer Profile Validation

```powershell
.\.venv\Scripts\python.exe user_profile_assessment.py
```

### 6. Run the Featured Resilient Ticket Collector

```powershell
.\.venv\Scripts\python.exe advanced_api\ticket_collector_assessment.py
```

### 7. Configure Authentication Demonstrations

Create a local environment file from the provided example:

```powershell
Copy-Item advanced_api\.env.example advanced_api\.env
```

The example contains dummy credentials:

```ini
API_TOKEN=practice_token_123
API_KEY=practice_key_123
```

Run the authentication demonstrations:

```powershell
.\.venv\Scripts\python.exe advanced_api\authenticated_api.py
.\.venv\Scripts\python.exe advanced_api\api_key_auth.py
```

Only use dummy credentials with HTTPBin. These demonstrations verify header transmission rather than real credential authentication.

The remaining API projects do not require authentication credentials.

## Testing and Documentation

- [Core API Testing Documentation](docs/TESTING.md)
- [Advanced API Testing Documentation](advanced_api/TESTING.md)
- [Support Ticket Example Output](examples/support_ticket_output.json)
- [Customer Profile Example Output](examples/customer_profile_output.json)

Testing includes normal execution, negative input validation, temporary service failures, persistent failures, timeout handling, and collection limits.

## Current Limitations

These projects are educational engineering prototypes rather than production deployments.

Current limitations include:

- Manual rather than automated regression testing
- In-memory rather than persistent collection storage
- Limited response schema validation
- No record deduplication
- No persistent checkpoint recovery
- No production monitoring or alerting
- Limited Retry-After format handling
- No production-scale performance testing

## Development Roadmap

### Completed

- [x] REST API integration
- [x] Request chaining
- [x] Structured JSON transformation
- [x] Data validation and exception handling
- [x] Request timeout handling
- [x] Bounded retries and exponential backoff
- [x] Automated pagination
- [x] Rate-limit handling
- [x] Environment-based credential configuration
- [x] Partial failure handling
- [x] Manual integration and fault-injection testing
- [x] System architecture documentation

### Planned Enhancements

- [ ] Automated unit and integration testing with pytest
- [ ] Structured application logging
- [ ] Expanded JSON schema validation
- [ ] Persistent database storage
- [ ] Checkpointing and resumable workflows
- [ ] Record deduplication
- [ ] Retry jitter and maximum delay limits
- [ ] Reusable API client architecture
- [ ] Docker containerization
- [ ] CI/CD with GitHub Actions
- [ ] LLM-powered ticket classification
- [ ] Multi-agent workflow orchestration
- [ ] Agent output validation and evaluation

## Engineering Philosophy

Reliable automation requires more than successful API requests.

Systems must account for unexpected responses, invalid data, temporary failures, incomplete execution, and downstream consequences.

SAINT explores these engineering principles through practical implementation, controlled testing, debugging, and iterative improvement.

## Data Privacy

All projects use public testing APIs and simulated records.

No proprietary employer data, production credentials, or real customer records are intentionally included.

Local environment files and virtual environments are excluded from version control.

## Author

**Anthony Buzea**

Focus: AI Automation Engineering, AI Operations Engineering, API Integration, Agentic Workflows, and Intelligent Business Automation.

[GitHub Profile](https://github.com/anthonybuz03)

## Cybersecurity Incident Processing Pipeline

A six-stage simulated agent pipeline for cybersecurity
incident classification, evidence evaluation, confidence
scoring, and escalation recommendations.

### Engineering Capabilities

- Sequential agent orchestration
- Six dedicated validation layers
- Structured JSON processing
- Deterministic business-rule enforcement
- Cross-stage data integrity protection
- Stage-level failure isolation
- Bounded retries with exponential backoff
- Human-review recommendation routing
- Manual fault injection and negative testing

### Verified Testing Results

- 11 documented manual test scenarios
- Successful recovery from transient validation failures
- Controlled termination after retry exhaustion
- Prevention of invalid downstream execution
- Detection of unauthorized field modifications

### Project Resources

- [Project Documentation](incident_pipeline/README.md)
- [Source Code](incident_pipeline/incident_pipeline.py)
- [Testing and Validation](incident_pipeline/TESTING.md)

### Run the Pipeline

    python incident_pipeline/incident_pipeline.py

This project is a deterministic Python simulation
using fictional cybersecurity incident data.
Live LLM integration, persistent checkpointing,
and automated regression testing are planned
future enhancements.
## JavaScript Reliable API Client

A reusable Node.js HTTP client designed to demonstrate resilient API integration, defensive error handling, and automated software testing.

### Engineering Capabilities

- Asynchronous JavaScript and API request chaining
- Reusable HTTP client architecture
- Bounded retries with exponential backoff and jitter
- Transient network error classification
- HTTP 429 rate-limit handling
- Retry-After support for seconds and HTTP dates
- Request and response-body timeout handling
- Malformed JSON detection
- URL credential and query-string redaction in JSON parsing errors
- Unread response-body cancellation
- Process exit codes and stderr error reporting
- Deterministic testing through dependency injection

### Verified Testing Results

| Test Suite | Result |
|---|---|
| Unit and regression tests | 37/37 passed |
| Local-server integration tests | 6/6 passed |
| Offline workflow checks | 6/6 passed |
| Additional live API checks | 2/2 passed |
| **Total** | **51/51 passed** |

The project also includes deliberate regression checks to verify that removing safeguards causes automated tests to fail.

### Project Resources

- [Project Documentation](javascript/README.md)
- [Reusable API Client](javascript/api_client.js)
- [API Chaining Workflow](javascript/api_chaining.js)
- [Reliable Fetch Workflow](javascript/reliable_fetch.js)
- [Testing Documentation](javascript/tests/README.md)

### Development Approach

Developed through hands-on JavaScript implementation and Claude Code-assisted refactoring, with controlled change approvals, regression testing, integration testing, and documented engineering limitations.

This project is an independent engineering implementation, not a deployed production service.

## License

MIT License. See [LICENSE](LICENSE) for details.


## Local LLM Incident Classifier

A locally hosted cybersecurity incident classification system built with Python, Ollama, Qwen3:8b, and Pydantic.

### Engineering Capabilities

- Local LLM inference
- Strict JSON schema validation
- Prompt injection screening and input normalization
- Deterministic routing and human-review fallbacks
- API retries, exponential backoff, and timeout handling
- Structured logging and performance metrics
- Automated unit and regression testing

### Testing Results

| Metric | Result |
|---|---:|
| Original automated tests | 14 |
| Expanded automated tests | 89 |
| Additional tests | 75 |
| Tests passed | 89/89 |
| Offline execution time | 0.391 seconds |

### Observed Live LLM Performance

| Metric | Result |
|---|---:|
| Model | Qwen3:8b |
| Input tokens | 196 |
| Output tokens | 50 |
| Total duration | 7.44 seconds |
| Generation throughput | 66.92 tokens/sec |

Performance figures represent one observed local run, not a comprehensive benchmark.

### Development Approach

Hands-on guided development followed by a Claude Code-assisted security audit, reliability improvements, and expanded regression testing.

This is an independent engineering portfolio project, not a production-deployed system. Model confidence is uncalibrated, prompt injection screening is heuristic, and passing automated tests does not establish model accuracy.

[View Project Documentation](llm_integration/README.md) | [View Automated Tests](llm_integration/tests/)
