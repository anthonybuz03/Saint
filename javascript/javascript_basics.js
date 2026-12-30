
const incidentId = "INC-001";
const severity = "high";
let confidence = 0.85;

const incident = {
    incident_id: incidentId,
    severity: severity,
    confidence: confidence
};

console.log(incident);
console.log(typeof incident);
console.log(typeof confidence);

const jsonOutput = JSON.stringify(incident);

console.log(jsonOutput);
console.log(typeof jsonOutput);

const parsedData = JSON.parse(jsonOutput);

console.log(typeof parsedData);
