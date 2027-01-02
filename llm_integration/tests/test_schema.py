import json
import unittest

from pydantic import ValidationError

from incident_schema import MAX_SUMMARY_LENGTH, IncidentClassification


class TestIncidentSchema(unittest.TestCase):

    def test_valid_classification(self):
        data = {
            "category": "phishing",
            "severity": "high",
            "confidence": 0.95,
            "summary": "Employee received a malicious email."
        }

        result = IncidentClassification.model_validate(data)

        self.assertEqual(result.category, "phishing")
        self.assertEqual(result.confidence, 0.95)

    def test_invalid_confidence(self):
        data = {
            "category": "phishing",
            "severity": "high",
            "confidence": 1.75,
            "summary": "Employee received a malicious email."
        }

        with self.assertRaises(ValidationError):
            IncidentClassification.model_validate(data)

    def test_invalid_category(self):
        data = {
            "category": "unknown_category",
            "severity": "high",
            "confidence": 0.95,
            "summary": "Suspicious activity detected."
        }

        with self.assertRaises(ValidationError):
            IncidentClassification.model_validate(data)

    # ------------------------------------------------------------- new --

    BASE = {"category": "phishing", "severity": "low", "confidence": 0.9,
            "summary": "Malicious email."}

    def test_whitespace_only_summary_rejected(self):
        for summary in ["", " ", "   \n\t "]:
            with self.subTest(summary=summary):
                with self.assertRaises(ValidationError):
                    IncidentClassification.model_validate({**self.BASE, "summary": summary})

    def test_summary_is_stripped(self):
        result = IncidentClassification.model_validate(
            {**self.BASE, "summary": "  Malicious email.  "}
        )
        self.assertEqual(result.summary, "Malicious email.")

    def test_summary_length_limit(self):
        ok = IncidentClassification.model_validate(
            {**self.BASE, "summary": "a" * MAX_SUMMARY_LENGTH}
        )
        self.assertEqual(len(ok.summary), MAX_SUMMARY_LENGTH)
        with self.assertRaises(ValidationError):
            IncidentClassification.model_validate(
                {**self.BASE, "summary": "a" * (MAX_SUMMARY_LENGTH + 1)}
            )

    def test_strict_types_and_extra_fields(self):
        bad = [
            {**self.BASE, "confidence": "0.9"},
            {**self.BASE, "confidence": True},
            {**self.BASE, "severity": "HIGH"},
            {**self.BASE, "route": "standard_processing"},
        ]
        for data in bad:
            with self.subTest(data=data):
                with self.assertRaises(ValidationError):
                    IncidentClassification.model_validate_json(json.dumps(data))

    def test_missing_fields_rejected(self):
        for field in self.BASE:
            data = {k: v for k, v in self.BASE.items() if k != field}
            with self.subTest(missing=field):
                with self.assertRaises(ValidationError):
                    IncidentClassification.model_validate(data)

    def test_nan_and_infinity_rejected(self):
        for token in ["NaN", "Infinity", "-Infinity"]:
            raw = ('{"category":"phishing","severity":"low","summary":"x",'
                   f'"confidence":{token}}}')
            with self.subTest(token=token):
                with self.assertRaises(ValidationError):
                    IncidentClassification.model_validate_json(raw)

    def test_confidence_boundaries_accepted(self):
        for value in [0, 0.0, 1, 1.0]:
            with self.subTest(value=value):
                result = IncidentClassification.model_validate({**self.BASE, "confidence": value})
                self.assertEqual(result.confidence, value)


if __name__ == "__main__":
    unittest.main()
