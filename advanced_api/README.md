# SAINT | Advanced API Integration & Reliability

## Project Overview

A collection of Python automation projects demonstrating reliable API integration, secure credential configuration, automated pagination, retry strategies, and graceful failure handling.

These projects simulate real-world automation challenges using public testing APIs.

## Technical Skills Demonstrated

- REST API integration
- Bearer token and API key header configuration
- Environment variable management
- Automated pagination
- HTTP status code handling
- Rate-limit handling
- Exponential backoff
- Bounded retry policies
- Request timeout handling
- Partial data preservation
- Collection completion tracking
- Manual integration and fault-injection testing

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Automation and application logic |
| Requests | HTTP communication |
| Python-dotenv | Environment variable configuration |
| JSONPlaceholder | Mock API records |
| HTTPBin | HTTP request and response testing |
| GitHub | Version control and documentation |

## Project Directory

| Script | Description |
|---|---|
| `ticket_collector_assessment.py` | Featured project combining pagination, retries, and failure handling |
| `reliable_api_collector.py` | Resilient user collection with partial result preservation |
| `automatic_pagination.py` | Automated collection across multiple API pages |
| `rate_limit.py` | Rate-limit handling and exponential backoff |
| `authenticated_api.py` | Bearer token header demonstration |
| `api_key_auth.py` | API key header transmission demonstration |
| `.env.example` | Example environment configuration |

## Featured Project: Resilient Ticket Collector

The ticket collector retrieves paginated records from an external mock API while handling temporary service failures, rate limits, and request timeouts.

### Workflow Architecture

```mermaid
flowchart TD
    A[Start collection] --> B[Request current page]
    B --> C{Request outcome}
    C -->|HTTP 200| D{Empty page?}
    C -->|HTTP 429| E[Process Retry-After]
    C -->|Retryable server error or timeout| F[Exponential backoff]
    C -->|Other failure| G[Stop collection]
    E --> H{Retry available?}
    F --> H
    H -->|Yes| B
    H -->|No| G
    D -->|Yes| I[Mark collection complete]
    D -->|No| J[Append records]
    J --> K{Page limit reached?}
    K -->|No| L[Increment page]
    L --> B
    K -->|Yes| G
    G --> M[Preserve partial results]
    M --> N[Display incomplete warning]
    I --> O[Display collection summary]
    N --> O
```

### Reliability Controls

| Failure condition | System behavior |
|---|---|
| HTTP 429 | Processes Retry-After or uses a fallback delay |
| HTTP 500, 502, 503, 504 | Retries using exponential backoff |
| Request timeout | Retries within the configured attempt limit |
| Invalid Retry-After value | Uses a three-second fallback |
| Maximum attempts reached | Stops the affected collection |
| Maximum page limit reached | Reports potentially incomplete results |
| Empty successful page | Marks collection complete |
| Persistent failure | Preserves previously collected records in memory |

## Integration Testing Results

The featured ticket collector was manually tested using normal requests and temporary fault injection.

| Test scenario | Expected result | Observed result |
|---|---|---|
| Normal collection | Retrieve all 100 mock records | Passed |
| Maximum-page limit | Preserve 60 records and report incomplete collection | Passed |
| Temporary HTTP 503 | Retry and recover successfully | Passed |
| Persistent HTTP 503 | Preserve 20 records and stop safely | Passed |

Rate-limit and timeout behavior were also exercised separately during development.

Temporary fault-injection code was removed from the final ticket collector.

## Installation

Clone the repository:

```bash
git clone https://github.com/anthonybuz03/Saint.git
cd Saint
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install requests python-dotenv
```

Navigate to the advanced API directory:

```bash
cd advanced_api
```

Run the featured project:

```bash
python ticket_collector_assessment.py
```

## Environment Configuration

For the authentication demonstrations, create a local `.env` file using `.env.example` as a reference.

```ini
API_TOKEN=practice_token_123
API_KEY=practice_key_123
```

Only use dummy credentials with HTTPBin. Its endpoints demonstrate header transmission rather than real credential validation.

Never commit real credentials or local `.env` files to version control.

## Current Limitations and Future Enhancements

These projects are educational engineering prototypes, not production deployments.

Planned improvements include:

- Automated unit and integration tests
- Structured logging and monitoring
- JSON schema validation
- Record deduplication
- Persistent database storage
- Checkpointing and resumable collection
- Exponential backoff with jitter
- HTTP-date support for Retry-After
- Maximum retry delay limits
- Modular and reusable API client architecture
- CI/CD integration

## Engineering Principles

The projects prioritize predictable failure handling, bounded retries, transparent collection status, and credential separation.

A successful HTTP response alone does not guarantee data integrity or collection completeness. Reliable automation must account for unexpected responses, temporary failures, and incomplete results.

## Author

**Anthony Buzea**

AI Automation Engineering | Python | API Integration | Intelligent Workflow Development

Part of the SAINT Python Automation Engineering Portfolio.
