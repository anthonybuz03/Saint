"""Deterministic routing rules applied AFTER schema validation.

About confidence: the "confidence" value is a number the model writes into
its own answer. It is NOT a calibrated probability (0.9 does not mean "right
90% of the time"), and it can be influenced by the input text. The threshold
is therefore a coarse filter, and the safeguards below do not depend on it.

Routes:
- "escalate"              : urgent handling by the incident response team.
- "urgent_human_review"   : critical but uncertain; a human must look first,
                            with urgent priority.
- "human_review"          : uncertain; a human decides.
- "standard_processing"   : confident, non-urgent, non-protected incidents.

Rule order (first match wins):
1. Missing or invalid confidence/severity            -> human_review
2. Protected category (ransomware, data_breach)      -> escalate
   Deliberate policy: these never enter standard_processing, regardless of
   confidence or severity, because a false "low" is too costly.
3. Critical severity with low confidence             -> urgent_human_review
4. Other low confidence (< CONFIDENCE_THRESHOLD)     -> human_review
5. High or critical severity                         -> escalate
6. Everything else                                   -> standard_processing
"""

import math

CONFIDENCE_THRESHOLD = 0.85  # confidence exactly 0.85 counts as confident
PROTECTED_CATEGORIES = frozenset({"ransomware", "data_breach"})
ESCALATION_SEVERITIES = frozenset({"high", "critical"})
VALID_SEVERITIES = frozenset({"low", "medium", "high", "critical"})


def _valid_confidence(value) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and 0.0 <= value <= 1.0
    )


def route_incident(classification) -> str:
    confidence = classification.get("confidence")
    severity = classification.get("severity")
    category = classification.get("category")

    if not _valid_confidence(confidence) or severity not in VALID_SEVERITIES:
        return "human_review"

    if category in PROTECTED_CATEGORIES:
        return "escalate"

    if confidence < CONFIDENCE_THRESHOLD:
        if severity == "critical":
            return "urgent_human_review"
        return "human_review"

    if severity in ESCALATION_SEVERITIES:
        return "escalate"

    return "standard_processing"
