import unittest

from incident_router import CONFIDENCE_THRESHOLD, route_incident


class TestIncidentRouter(unittest.TestCase):

    def test_high_severity(self):
        classification = {
            "confidence": 0.95,
            "severity": "high"
        }

        result = route_incident(classification)

        self.assertEqual(result, "escalate")

    def test_low_confidence(self):
        # Updated for the documented policy change: the original case used
        # severity "critical", which now routes to urgent_human_review, and a
        # protected category would now escalate. This keeps the original
        # intent: low confidence on a non-protected, non-critical incident
        # goes to human review.
        classification = {
            "category": "phishing",
            "confidence": 0.50,
            "severity": "high"
        }

        result = route_incident(classification)

        self.assertEqual(result, "human_review")

    def test_standard_processing(self):
        classification = {
            "confidence": 0.95,
            "severity": "low"
        }

        result = route_incident(classification)

        self.assertEqual(result, "standard_processing")

    # ------------------------------------------------- threshold boundary --

    def test_threshold_is_0_85(self):
        self.assertEqual(CONFIDENCE_THRESHOLD, 0.85)

    def test_exactly_threshold_is_confident(self):
        result = route_incident(
            {"category": "phishing", "confidence": 0.85, "severity": "low"}
        )
        self.assertEqual(result, "standard_processing")

    def test_just_below_threshold_needs_review(self):
        result = route_incident(
            {"category": "phishing", "confidence": 0.8499, "severity": "low"}
        )
        self.assertEqual(result, "human_review")

    # ------------------------------------------------ protected categories --

    def test_protected_categories_never_standard_processing(self):
        for category in ["ransomware", "data_breach"]:
            for severity in ["low", "medium", "high", "critical"]:
                for confidence in [0.0, 0.5, 0.85, 1.0]:
                    with self.subTest(category=category, severity=severity,
                                      confidence=confidence):
                        result = route_incident({
                            "category": category,
                            "severity": severity,
                            "confidence": confidence,
                        })
                        self.assertEqual(result, "escalate")

    # ---------------------------------------------------- critical severity --

    def test_critical_low_confidence_is_urgent_review(self):
        result = route_incident(
            {"category": "vulnerability", "confidence": 0.50, "severity": "critical"}
        )
        self.assertEqual(result, "urgent_human_review")

    def test_critical_high_confidence_escalates(self):
        result = route_incident(
            {"category": "vulnerability", "confidence": 0.90, "severity": "critical"}
        )
        self.assertEqual(result, "escalate")

    def test_other_low_confidence_keeps_human_review(self):
        for category in ["vulnerability", "phishing", "other"]:
            for severity in ["low", "medium", "high"]:
                with self.subTest(category=category, severity=severity):
                    result = route_incident({
                        "category": category, "severity": severity,
                        "confidence": 0.3,
                    })
                    self.assertEqual(result, "human_review")

    def test_medium_confident_non_protected_is_standard(self):
        result = route_incident(
            {"category": "phishing", "confidence": 0.9, "severity": "medium"}
        )
        self.assertEqual(result, "standard_processing")

    # --------------------------------------------------- malformed inputs --

    def test_missing_or_invalid_fields_go_to_human_review(self):
        bad = [
            {},
            {"severity": "high"},
            {"confidence": 0.9},
            {"confidence": "0.9", "severity": "high"},
            {"confidence": True, "severity": "high"},
            {"confidence": float("nan"), "severity": "high"},
            {"confidence": 1.5, "severity": "high"},
            {"confidence": 0.9, "severity": "extreme"},
        ]
        for classification in bad:
            with self.subTest(classification=classification):
                self.assertEqual(route_incident(classification), "human_review")


if __name__ == "__main__":
    unittest.main()
