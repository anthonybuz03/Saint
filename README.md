
# SAINT | Python Automation Engineering Portfolio

## Overview

SAINT is a collection of hands-on Python automation projects designed around real-world business integration challenges.

These projects demonstrate REST API integration, data validation, workflow reliability, structured data transformation, and defensive programming practices relevant to AI Automation and AI Operations Engineering.

**Developed by Anthony Buzea**

## Technical Skills

- Python
- REST API Integration
- HTTP Request Chaining
- JSON Serialization
- Data Validation
- Exception Handling
- Retry Mechanisms
- Exponential Backoff
- Fault Injection Testing
- Workflow Debugging

## Project 01 — Customer Support Ticket Enrichment

### Business Problem

Customer support systems may store ticket information separately from customer profile data. Manually retrieving information across multiple systems creates unnecessary operational effort.

### Solution

A Python automation that retrieves support tickets, validates customer identifiers, retrieves associated customer profiles, and combines the information into a standardized JSON payload.

### Key Features

- Chained REST API requests
- Reusable API functions
- Cross-system customer ID matching
- Timeout handling
- Bounded retries
- Exponential backoff
- Structured JSON output

### Workflow

```mermaid
flowchart TD
    A[Retrieve Support Ticket] --> B[Extract Customer ID]
    B --> C{Valid Customer ID?}
    C -->|Yes| D[Retrieve Customer Profile]
    C -->|No| E[Handle Validation Error]
    D --> F{Customer IDs Match?}
    F -->|Yes| G[Generate JSON Payload]
    F -->|No| E
```

## Project 02 — Customer Profile Validation

### Business Problem

External integrations can introduce incomplete or malformed customer records into downstream business systems.

### Solution

A Python automation that retrieves customer profiles, validates required data fields, and generates standardized JSON output while handling API and validation failures.

### Key Features

- HTTP status validation
- Positive integer ID validation
- Nonempty email validation
- Fail-fast error handling
- Targeted exception handlers
- Maximum of three attempts
- Formatted JSON output

### Workflow

```mermaid
flowchart TD
    A[Retrieve User Profile] --> B{HTTP 200?}
    B -->|Yes| C[Extract User Information]
    B -->|No| D[Handle API Error]
    C --> E{Valid ID and Email?}
    E -->|Yes| F[Transform Data]
    E -->|No| G[Handle Validation Error]
    F --> H[Generate JSON Payload]
```

## Functional Testing

The customer profile automation was manually tested against five scenarios.

| Test Scenario | Result |
|---|---|
| Successful API request | Passed |
| HTTP 404 response | Passed |
| Invalid user ID | Passed |
| Empty email | Passed |
| Simulated persistent timeout | Passed |

## Reliability and Error Handling

Both projects implement reliability safeguards, including:

- 10-second request timeout
- Maximum of three attempts for timeout exceptions
- Exponential backoff with 1-second and 2-second delays
- Exception propagation after the final failed attempt
- Prevention of invalid downstream payloads

## Technologies

- Python 3
- Requests
- JSON
- JSONPlaceholder REST API
- Visual Studio Code
- Windows PowerShell

## Project Scope

These are personal, enterprise-inspired portfolio projects developed through hands-on learning and guided technical exercises.

JSONPlaceholder provides simulated data for development and testing. No proprietary company information or real customer records are used.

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

Both projects use the JSONPlaceholder REST API for simulated customer data. No API keys or authentication credentials are required.

## Future Enhancements

- Automated unit and integration testing
- Structured application logging
- LLM-powered ticket classification
- AI agent integration
- Docker containerization
- CI/CD pipelines

## Author

Anthony Buzea

Focus: AI Automation Engineering, AI Operations,
API Integration, and Intelligent Business Workflows.

## License

MIT License

## System Architecture

### Project 1 — Customer Support Ticket Enrichment

This workflow simulates an integration between a
support ticket system and a customer database.
It validates customer identifiers before combining
records into a structured JSON payload.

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

### Project 2 — Customer Profile Validation

This workflow retrieves customer information,
validates required data, and transforms the
response into a structured JSON object.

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

### Shared Retry Mechanism

Both projects implement bounded timeout retries
with exponential backoff.

```mermaid
flowchart TD
    A[Send API Request] --> B{Timeout?}
    B -->|No| C[Return HTTP Response]
    B -->|Yes| D{Third Attempt?}
    D -->|Yes| E[Raise Exception]
    D -->|No| F[Calculate Backoff Delay]
    F --> G[Wait]
    G --> A
```

## Testing and Example Outputs

- [Testing Documentation](docs/TESTING.md)
- [Support Ticket Example](examples/support_ticket_output.json)
- [Customer Profile Example](examples/customer_profile_output.json)

## Future Enhancements

- Automated unit testing with pytest
- Continuous integration using GitHub Actions
- Structured application logging
- Configurable API endpoints
- Environment variable management
- Expanded response schema validation
- LLM integration for intelligent data processing

## Data Privacy

All projects use fictional data provided by
JSONPlaceholder. No proprietary employer data,
production credentials, or real customer records
are included.
