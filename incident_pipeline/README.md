# Cybersecurity Incident Processing Pipeline

## Overview

A Python-based simulation of a six-stage agent pipeline designed to classify cybersecurity incidents, validate structured outputs, assess evidence, calculate confidence scores, and generate escalation recommendations.

This personal engineering project demonstrates agent orchestration, deterministic validation, fault isolation, and controlled failure recovery.

## Architecture

```mermaid
flowchart TD
    A[Incident Report] --> B[Agent 1: Extraction]
    B --> V1[Validator 1]
    V1 --> C[Agent 2: Classification]
    C --> V2[Validator 2]
    V2 --> D[Agent 3: Severity Assessment]
    D --> V3[Validator 3]
    V3 --> E[Agent 4: Evidence Evaluation]
    E --> V4[Validator 4]
    V4 -->|Validation failure: bounded retry| E
    V4 -->|Valid| F[Agent 5: Confidence Scoring]
    F --> V5[Validator 5]
    V5 --> G[Agent 6: Escalation Recommendation]
    G --> V6[Validator 6]
    V6 --> H[Final Incident Report]
```

## Engineering Features

- Six sequential simulated agents with dedicated validators
- JSON serialization and deserialization
- Data type and allowed-value validation
- Cross-stage data integrity checks
- Deterministic business-rule enforcement
- Stage-level retry logic demonstrated on Agent 4
- Maximum retry limits and exponential backoff
- Failure isolation and fail-fast execution
- Human-review recommendation routing

## Escalation Policy

| Severity | Confidence | Recommendation |
|---|---|---|
| High or critical | 0.80 or above | escalate |
| Other cases | 0.50 or above | human_review |
| Any | Below 0.50 | insufficient_evidence |

## Example Output

```json
{
    "incident_id": "INC-001",
    "incident_type": "data_breach",
    "severity": "high",
    "evidence_status": "confirmed_access",
    "scope_known": false,
    "confidence": 0.85,
    "recommendation": "escalate"
}
```

## Running the Project

Requires Python 3. No external packages or API credentials are required for this simulation.

From the repository root:

```bash
python incident_pipeline/incident_pipeline.py
```

## Testing

Manual fault-injection tests demonstrated rejection of invalid JSON, invalid confidence types, out-of-range scores, unauthorized recommendations, business-rule violations, and cross-stage data mismatches.

Agent 4 was also tested with transient and persistent validation failures to demonstrate bounded retries and downstream execution protection.

## Current Limitations

- Agents are deterministic Python functions rather than live LLM integrations.
- Confidence scores are heuristic, not calibrated probabilities.
- Retry protection is currently demonstrated on Agent 4.
- Intermediate state is held in memory.
- Escalation recommendations do not trigger external notifications.
- Testing is currently manual.

## Future Enhancements

- LLM API integration with structured outputs
- Persistent checkpoints and workflow recovery
- Automated unit and integration tests
- Structured logging and observability
- Prompt versioning and evaluation datasets
- Database integration and human-review interface

## Project Scope

Personal educational prototype using fictional incident data to demonstrate reliable agent-oriented workflow design. Not a production cybersecurity system.
