# Testing and Validation

## Testing Overview

This project was manually tested using normal execution,
negative testing, fault injection, data integrity checks,
and stage-level failure recovery.

The objective was to verify that invalid outputs are
prevented from propagating through the pipeline.

## Test Results

| ID | Test Scenario | Expected Result | Status |
|---|---|---|---|
| T01 | Normal pipeline execution | All six stages pass validation | PASS |
| T02 | Agent 4 changes severity | Severity mismatch detected | PASS |
| T03 | Confidence returned as a string | Invalid confidence type | PASS |
| T04 | Confidence exceeds 1.0 | Confidence out of range | PASS |
| T05 | Confidence returned as a boolean | Invalid confidence type | PASS |
| T06 | Unsupported recommendation | Invalid recommendation | PASS |
| T07 | Valid recommendation violates policy | Recommendation violates business rules | PASS |
| T08 | Agent 6 modifies confidence | Confidence mismatch detected | PASS |
| T09 | Agent 4 fails once and recovers | Retry succeeds without restarting earlier stages | PASS |
| T10 | Agent 4 fails all three attempts | Pipeline stops before Agent 5 | PASS |
| T11 | Fault injection removed | Normal pipeline execution restored | PASS |

## Failure Recovery Testing

### Transient Failure

Agent 4 was configured to return malformed JSON on
its first attempt.

Observed behavior:

- Agents 1–3 executed once.
- Agent 4 failed its first validation.
- The retry function waited one second.
- Agent 4 succeeded on its second attempt.
- Agents 5 and 6 completed successfully.
- The final incident report was generated.

### Persistent Failure

Agent 4 was configured to return malformed JSON
on all three attempts.

Observed behavior:

- Agents 1–3 executed once.
- Agent 4 attempted execution three times.
- Exponential backoff waited one and two seconds.
- Total programmed waiting time was three seconds.
- No additional delay occurred after the final failure.
- Agents 5 and 6 did not execute.
- No final incident report was generated.

Final error:

    Pipeline stopped: Agent 4 failed after 3 attempts

## Validation Layers

The pipeline demonstrates:

- JSON parsing validation
- Data structure validation
- Strict data type validation
- Numerical range validation
- Allowed-value validation
- Cross-stage data integrity validation
- Business-rule validation

## Data Integrity

Previously validated fields are compared against
downstream outputs to detect unauthorized or
unexpected modifications.

For example, Agent 6 cannot change a previously
validated confidence score from 0.85 to 0.95,
even though both values are valid floating-point
numbers within the permitted range.

## Testing Limitations

- Testing was performed manually using fictional data.
- Fault injection was implemented temporarily.
- Automated regression tests are not yet implemented.
- Confidence scores are heuristic rather than calibrated.
- Intermediate state is not persisted across restarts.
- Retry recovery is demonstrated on Agent 4.
- Live LLM behavior has not been evaluated.

## Future Testing Improvements

- Automated testing with pytest
- Parameterized boundary-value tests
- Mock LLM API responses
- Prompt injection evaluation
- Regression testing
- Persistent checkpoint recovery testing
- Performance and latency benchmarking

## Conclusion

The tested scenarios demonstrate controlled failure
handling, deterministic validation, data integrity
protection, and stage-level recovery within a local
simulated agent pipeline.
