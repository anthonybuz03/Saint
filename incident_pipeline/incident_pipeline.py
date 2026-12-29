import json
import time


def extraction_agent(incident):
    print("Agent 1: Extracting incident information...")

    extracted_data = {
        "incident_id": incident.get("incident_id"),
        "company": incident.get("company"),
        "unauthorized_access": (
            "unauthorized access" in incident.get("report", "").lower()
        )
    }
    return json.dumps(extracted_data)

def validate_extraction(raw_output):
    print("Validator 1: Validating extraction output...")

    try:
        data = json.loads(raw_output)

    except json.JSONDecodeError:
        raise ValueError("Invalid JSON output")

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    incident_id = data.get("incident_id")
    company = data.get("company")
    unauthorized_access = data.get("unauthorized_access")

    if not isinstance(incident_id, str) or not incident_id.strip():
        raise ValueError("Invalid incident_id")

    if not isinstance(company, str) or not company.strip():
        raise ValueError("Invalid company")

    if not isinstance(unauthorized_access, bool):
        raise ValueError("Invalid unauthorized_access")

    return data


def classification_agent(extracted_data):
    print("Agent 2: Classifying incident...")

    if extracted_data.get("unauthorized_access"):
        incident_type = "data_breach"
    else:
        incident_type = "unknown"

    classification = {
        "incident_id": extracted_data.get("incident_id"),
        "incident_type": incident_type
    }

    return json.dumps(classification)


def validate_classification(raw_output, expected_incident_id):
    print("Validator 2: Validating classification output...")

    try:
        data = json.loads(raw_output)

    except json.JSONDecodeError:
        raise ValueError("Invalid JSON output")

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    incident_id = data.get("incident_id")
    incident_type = data.get("incident_type")

    if not isinstance(incident_id, str) or not incident_id.strip():
        raise ValueError("Invalid incident_id")

    if incident_id != expected_incident_id:
        raise ValueError("Incident ID mismatch")


    allowed_types = [
        "data_breach",
        "extortion",
        "vulnerability",
        "direct_hack",
        "supply_chain",
        "unknown"
    ]

    if incident_type not in allowed_types:
        raise ValueError("Invalid incident_type")

    return data


def severity_agent(classified_data):
    print("Agent 3: Assessing incident severity...")

    incident_type = classified_data.get("incident_type")

    severity_mapping = {
        "extortion": "critical",
        "data_breach": "high",
        "direct_hack": "high",
        "supply_chain": "high",
        "vulnerability": "medium",
        "unknown": "unknown"
    }

    severity = severity_mapping.get(incident_type, "unknown")

    severity_data = {
        "incident_id": classified_data.get("incident_id"),
        "incident_type": incident_type,
        "severity": severity
    }

    return json.dumps(severity_data)

def validate_severity(raw_output, expected_classification):
    print("Validator 3: Validating severity output...")

    try:
        data = json.loads(raw_output)

    except json.JSONDecodeError:
        raise ValueError("Invalid severity JSON")

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    incident_id = data.get("incident_id")
    incident_type = data.get("incident_type")
    severity = data.get("severity")

    allowed_severities = [
        "low",
        "medium",
        "high",
        "critical",
        "unknown"
    ]

    if incident_id != expected_classification.get("incident_id"):
        raise ValueError("Incident ID mismatch")

    if incident_type != expected_classification.get("incident_type"):
        raise ValueError("Incident type mismatch")

    if severity not in allowed_severities:
        raise ValueError("Invalid severity")

    return data


def evidence_agent(severity_data, original_report):

    print("Agent 4: Evaluating incident evidence...")

    report = original_report.get("report", "").lower()

    if "has been confirmed" in report:
        evidence_status = "confirmed_access"
    else:
        evidence_status = "unconfirmed"

    scope_known = (
        "under investigation" not in report
        and "full extent is known" in report
    )

    evidence_data = {
        "incident_id": severity_data.get("incident_id"),
        "incident_type": severity_data.get("incident_type"),
        "severity": severity_data.get("severity"),
        "evidence_status": evidence_status,
        "scope_known": scope_known
    }

    return json.dumps(evidence_data)


def validate_evidence(raw_output, expected_severity):
    print("Validator 4: Validating evidence output...")

    try:
        data = json.loads(raw_output)

    except json.JSONDecodeError:
        raise ValueError("Invalid evidence JSON")

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    incident_id = data.get("incident_id")
    incident_type = data.get("incident_type")
    severity = data.get("severity")
    evidence_status = data.get("evidence_status")
    scope_known = data.get("scope_known")

    if incident_id != expected_severity.get("incident_id"):
        raise ValueError("Incident ID mismatch")

    if incident_type != expected_severity.get("incident_type"):
        raise ValueError("Incident type mismatch")

    if severity != expected_severity.get("severity"):
        raise ValueError("Severity mismatch")

    allowed_evidence = [
        "confirmed_access",
        "unconfirmed"
    ]

    if evidence_status not in allowed_evidence:
        raise ValueError("Invalid evidence status")

    if not isinstance(scope_known, bool):
        raise ValueError("Invalid scope_known")

    return data


def confidence_agent(evidence_data):
    print("Agent 5: Calculating confidence score...")

    evidence_status = evidence_data.get("evidence_status")
    scope_known = evidence_data.get("scope_known")

    if evidence_status == "confirmed_access":
        if scope_known:
            confidence = 0.95
        else:
            confidence = 0.85
    else:
        if scope_known:
            confidence = 0.60
        else:
            confidence = 0.40

    confidence_data = {
        "incident_id": evidence_data.get("incident_id"),
        "incident_type": evidence_data.get("incident_type"),
        "severity": evidence_data.get("severity"),
        "evidence_status": evidence_status,
        "scope_known": scope_known,
        "confidence": confidence
    }

    return json.dumps(confidence_data)


def validate_confidence(raw_output, expected_evidence):
    print("Validator 5: Validating confidence output...")

    try:
        data = json.loads(raw_output)

    except json.JSONDecodeError:
        raise ValueError("Invalid confidence JSON")

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    confidence = data.get("confidence")

    fields_to_check = [
        "incident_id",
        "incident_type",
        "severity",
        "evidence_status",
        "scope_known"
    ]

    for field in fields_to_check:
        if (
            type(data.get(field)) is not type(expected_evidence.get(field))
            or data.get(field) != expected_evidence.get(field)
        ):
            raise ValueError(f"{field} mismatch")

    if type(confidence) not in (int, float):
        raise ValueError("Invalid confidence type")

    if not 0 <= confidence <= 1:
        raise ValueError("Confidence out of range")

    return data


def escalation_agent(confidence_data):
    print("Agent 6: Determining escalation recommendation...")

    severity = confidence_data.get("severity")
    confidence = confidence_data.get("confidence")

    if severity in ["high", "critical"] and confidence >= 0.80:
        recommendation = "escalate"

    elif confidence >= 0.50:
        recommendation = "human_review"

    else:
        recommendation = "insufficient_evidence"

    escalation_data = {
        "incident_id": confidence_data.get("incident_id"),
        "incident_type": confidence_data.get("incident_type"),
        "severity": severity,
        "evidence_status": confidence_data.get("evidence_status"),
        "scope_known": confidence_data.get("scope_known"),
        "confidence": confidence,
        "recommendation": recommendation
    }

    return json.dumps(escalation_data)


def validate_escalation(raw_output, expected_confidence):
    print("Validator 6: Validating escalation output...")

    try:
        data = json.loads(raw_output)

    except json.JSONDecodeError:
        raise ValueError("Invalid escalation JSON")

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")

    recommendation = data.get("recommendation")

    fields_to_check = [
        "incident_id",
        "incident_type",
        "severity",
        "evidence_status",
        "scope_known",
        "confidence"
    ]

    for field in fields_to_check:
        if (
            type(data.get(field)) is not type(expected_confidence.get(field))
            or data.get(field) != expected_confidence.get(field)
        ):
            raise ValueError(f"{field} mismatch")

    allowed_recommendations = [
        "escalate",
        "human_review",
        "insufficient_evidence"
    ]

    if recommendation not in allowed_recommendations:
        raise ValueError("Invalid recommendation")

    severity = expected_confidence.get("severity")
    confidence = expected_confidence.get("confidence")

    if severity in ["high", "critical"] and confidence >= 0.80:
        expected_recommendation = "escalate"

    elif confidence >= 0.50:
        expected_recommendation = "human_review"

    else:
        expected_recommendation = "insufficient_evidence"

    if recommendation != expected_recommendation:
        raise ValueError("Recommendation violates business rules")

    return data

def run_stage_with_retry(
    stage_name,
    agent_function,
    validator_function,
    max_attempts=3
):
    for attempt in range(1, max_attempts + 1):

        print(f"\n{stage_name} - Attempt {attempt}")

        try:
            raw_output = agent_function()

            validated_output = validator_function(
                raw_output
            )

            print(f"{stage_name} successful.")

            return validated_output

        except ValueError as error:

            print(f"Validation failed: {error}")

            if attempt == max_attempts:
                raise ValueError(
                    f"{stage_name} failed after "
                    f"{max_attempts} attempts"
                ) from error

            delay = 2 ** (attempt - 1)

            print(f"Retrying in {delay} seconds...")

            time.sleep(delay)

incident_report = {
    "incident_id": "INC-001",
    "company": "Acme Technologies",
    "report": (
        "Unauthorized access to the customer database "
        "has been confirmed. The full extent of the "
        "incident remains under investigation."
    )
}

try:
    agent_1_output = extraction_agent(incident_report)

    validated_data = validate_extraction(agent_1_output)

    print("Validation 1 successful.")

    agent_2_output = classification_agent(validated_data)

    validated_classification = validate_classification(
        agent_2_output,
        validated_data.get("incident_id")
    )

    print("Validation 2 successful.")
    print(json.dumps(validated_classification, indent=4))

    agent_3_output = severity_agent(validated_classification)

    validated_severity = validate_severity(
        agent_3_output,
        validated_classification
    )

    print("Validation 3 successful.")
    print(json.dumps(validated_severity, indent=4))

    validated_evidence = run_stage_with_retry(
    "Agent 4",
    lambda: evidence_agent(
        validated_severity,
        incident_report
    ),
    lambda raw_output: validate_evidence(
        raw_output,
        validated_severity
    )
)

    print("Validation 4 successful.")
    print(json.dumps(validated_evidence, indent=4))

    agent_5_output = confidence_agent(validated_evidence)

    validated_confidence = validate_confidence(
        agent_5_output,
        validated_evidence
    )

    print("Validation 5 successful.")
    print(json.dumps(validated_confidence, indent=4))

   
    agent_6_output = escalation_agent(validated_confidence)

    validated_escalation = validate_escalation(
        agent_6_output,
        validated_confidence
    )

    print("Validation 6 successful.")

    print("\n--- FINAL INCIDENT REPORT ---")
    print(json.dumps(validated_escalation, indent=4))

    print("\nPipeline completed successfully.")


except ValueError as error:
    print("Pipeline stopped:", error)

