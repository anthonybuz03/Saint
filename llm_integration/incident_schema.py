from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

MAX_SUMMARY_LENGTH = 500


class IncidentClassification(BaseModel):

    model_config = ConfigDict(
        extra="forbid",       # unknown keys are rejected
        strict=True,          # no type coercion, e.g. "0.9" is not a float
        allow_inf_nan=False,  # reject NaN / Infinity
    )

    category: Literal[
        "data_breach",
        "vulnerability",
        "ransomware",
        "phishing",
        "other"
    ]

    severity: Literal[
        "low",
        "medium",
        "high",
        "critical"
    ]

    confidence: float = Field(
        ge=0.0,
        le=1.0
    )

    # Leading/trailing whitespace is stripped BEFORE the length checks, so a
    # whitespace-only summary fails min_length=1.
    summary: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=MAX_SUMMARY_LENGTH,
        ),
    ]
