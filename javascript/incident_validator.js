function validateIncident(data) {
    console.log("Validating incident...");

    if (typeof data.incident_id !== "string") {
        throw new Error("Invalid incident ID");
    }

    const allowedSeverities = [
        "low",
        "medium",
        "high",
        "critical"
    ];

    if (!allowedSeverities.includes(data.severity)) {
        throw new Error("Invalid severity");
    }

    if (typeof data.confidence !== "number") {
        throw new Error("Invalid confidence type");
    }

    if (!Number.isFinite(data.confidence) ||
        data.confidence < 0 ||
        data.confidence > 1) {
        throw new Error("Confidence out of range");
    }

    return data;
}

const incident = {
    incident_id: "INC-001",
    severity: "high",
    confidence: 0.85
};

try {
    const validatedIncident = validateIncident(incident);

    console.log("Validation successful.");
    console.log(validatedIncident);

} catch (error) {
    console.log("Validation failed:", error.message);
}