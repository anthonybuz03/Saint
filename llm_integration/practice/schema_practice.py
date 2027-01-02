# Learning exercise: validating a classification with Pydantic.
# Run from the project root as a module so incident_schema can be imported:
#     python -m practice.schema_practice

from incident_schema import IncidentClassification
from pydantic import ValidationError

test_data = {
    "category": "phishing",
    "severity": "high",
    "confidence": 0.95,
    "summary": "Employee received a malicious email."
}

try:
    result = IncidentClassification.model_validate(test_data)

    print("Validation successful")
    print(result.model_dump_json(indent=4))

except ValidationError as error:
    print("Validation failed")
    print(error)
    print("Human review required")