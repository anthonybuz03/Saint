"""Direct tests for llm_client. requests.post and time.sleep are mocked, so
no network traffic happens and retries do not actually wait."""

import json
import math
import unittest
from unittest.mock import MagicMock, patch

import requests

from config import AppConfig
from llm_client import (
    MAX_ATTEMPTS,
    LLMMetrics,
    LLMResponseError,
    format_metrics,
    generate_response,
    parse_metrics,
)

CONFIG = AppConfig(base_url="http://ollama.test", model="test-model",
                   connect_timeout=3.0, read_timeout=30.0)
LOGGER = "llm_client"

FULL_BODY = {
    "model": "test-model",
    "response": '{"ok": true}',
    "prompt_eval_count": 40,
    "eval_count": 20,
    "total_duration": 4_000_000_000,
    "eval_duration": 2_000_000_000,
}


def fake_response(body=FULL_BODY, status=200, json_error=False):
    response = MagicMock()
    response.status_code = status
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(
            f"{status} error", response=response
        )
    else:
        response.raise_for_status.return_value = None
    if json_error:
        response.json.side_effect = requests.exceptions.JSONDecodeError("bad", "", 0)
    else:
        response.json.return_value = body
    return response


@patch("llm_client.time.sleep")
@patch("llm_client.requests.post")
class TestGenerateResponse(unittest.TestCase):

    def test_success_returns_text_and_metrics(self, mock_post, mock_sleep):
        mock_post.return_value = fake_response()

        result = generate_response("hello", config=CONFIG)

        self.assertEqual(result.text, '{"ok": true}')
        self.assertEqual(result.attempts, 1)
        self.assertEqual(result.metrics, LLMMetrics(
            model="test-model", input_tokens=40, output_tokens=20,
            total_duration_seconds=4.0, eval_duration_seconds=2.0,
            tokens_per_second=10.0,
        ))
        mock_sleep.assert_not_called()

    def test_request_payload_and_timeouts(self, mock_post, _sleep):
        mock_post.return_value = fake_response()

        generate_response("hello", json_mode=True, config=CONFIG)

        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "http://ollama.test/api/generate")
        self.assertEqual(kwargs["timeout"], (3.0, 30.0))
        self.assertEqual(kwargs["json"], {
            "model": "test-model", "prompt": "hello", "stream": False,
            "think": False, "format": "json",
        })

    def test_json_mode_off_omits_format(self, mock_post, _sleep):
        mock_post.return_value = fake_response()
        generate_response("hello", config=CONFIG)
        self.assertNotIn("format", mock_post.call_args.kwargs["json"])

    def test_missing_metrics_do_not_crash(self, mock_post, _sleep):
        mock_post.return_value = fake_response({"response": "text only"})

        result = generate_response("hello", config=CONFIG)

        self.assertEqual(result.text, "text only")
        self.assertEqual(result.metrics, LLMMetrics())

    def test_no_print_output(self, mock_post, _sleep):
        mock_post.return_value = fake_response()
        with patch("builtins.print") as mock_print:
            generate_response("hello", config=CONFIG)
        mock_print.assert_not_called()

    # ----------------------------------------------- malformed responses --

    def test_missing_or_invalid_response_text(self, mock_post, mock_sleep):
        bodies = [
            {k: v for k, v in FULL_BODY.items() if k != "response"},
            {**FULL_BODY, "response": None},
            {**FULL_BODY, "response": ""},
            {**FULL_BODY, "response": "   "},
            {**FULL_BODY, "response": 123},
            ["not", "an", "object"],
            "just a string",
        ]
        for body in bodies:
            with self.subTest(body=body):
                mock_post.reset_mock()
                mock_post.return_value = fake_response(body)
                with self.assertRaises(LLMResponseError):
                    generate_response("hello", config=CONFIG)
                mock_post.assert_called_once()  # never retried
        mock_sleep.assert_not_called()

    def test_non_json_body_not_retried(self, mock_post, mock_sleep):
        mock_post.return_value = fake_response(json_error=True)
        with self.assertRaises(LLMResponseError):
            generate_response("hello", config=CONFIG)
        mock_post.assert_called_once()
        mock_sleep.assert_not_called()

    # --------------------------------------------------------- retries --

    def test_retries_transient_errors_then_succeeds(self, mock_post, mock_sleep):
        mock_post.side_effect = [
            requests.ConnectionError("refused"),
            fake_response(status=503),
            fake_response(),
        ]
        with self.assertLogs(LOGGER, level="WARNING") as logs:
            result = generate_response("hello", config=CONFIG)

        self.assertEqual(result.attempts, 3)
        self.assertEqual(mock_post.call_count, 3)
        self.assertEqual([c.args[0] for c in mock_sleep.call_args_list], [1.0, 2.0])
        self.assertEqual(len(logs.output), 2)
        self.assertIn("llm_request_retry", logs.output[0])

    def test_retry_exhaustion_raises_last_error(self, mock_post, mock_sleep):
        mock_post.side_effect = requests.ReadTimeout("slow")
        with self.assertLogs(LOGGER, level="WARNING") as logs:
            with self.assertRaises(requests.ReadTimeout):
                generate_response("hello", config=CONFIG)

        self.assertEqual(MAX_ATTEMPTS, 3)
        self.assertEqual(mock_post.call_count, 3)
        self.assertEqual(mock_sleep.call_count, 2)
        self.assertIn("llm_request_failed", logs.output[-1])

    def test_each_retryable_error_type(self, mock_post, mock_sleep):
        retryable = [
            requests.ConnectionError(),
            requests.ConnectTimeout(),
            requests.ReadTimeout(),
            fake_response(status=500),
            fake_response(status=502),
            fake_response(status=503),
            fake_response(status=504),
        ]
        for first in retryable:
            with self.subTest(first=first):
                mock_post.reset_mock()
                mock_post.side_effect = [first, fake_response()]
                with self.assertLogs(LOGGER, level="WARNING"):
                    result = generate_response("hello", config=CONFIG)
                self.assertEqual(result.attempts, 2)

    def test_non_retryable_http_errors(self, mock_post, mock_sleep):
        for status in [400, 401, 403, 404, 422, 501]:
            with self.subTest(status=status):
                mock_post.reset_mock()
                mock_post.side_effect = None
                mock_post.return_value = fake_response(status=status)
                with self.assertLogs(LOGGER, level="WARNING"):
                    with self.assertRaises(requests.HTTPError):
                        generate_response("hello", config=CONFIG)
                mock_post.assert_called_once()
        mock_sleep.assert_not_called()

    def test_other_request_exceptions_not_retried(self, mock_post, mock_sleep):
        mock_post.side_effect = requests.exceptions.InvalidURL("bad url")
        with self.assertLogs(LOGGER, level="WARNING"):
            with self.assertRaises(requests.exceptions.InvalidURL):
                generate_response("hello", config=CONFIG)
        mock_post.assert_called_once()
        mock_sleep.assert_not_called()

    def test_retry_logs_exclude_prompt_and_error_text(self, mock_post, _sleep):
        mock_post.side_effect = requests.ConnectionError("SECRET-DETAIL")
        with self.assertLogs(LOGGER, level="WARNING") as logs:
            with self.assertRaises(requests.ConnectionError):
                generate_response("PROMPT-CONTENT", config=CONFIG)
        joined = "\n".join(logs.output)
        self.assertNotIn("SECRET-DETAIL", joined)
        self.assertNotIn("PROMPT-CONTENT", joined)

    def test_loads_config_when_not_supplied(self, mock_post, _sleep):
        mock_post.return_value = fake_response()
        with patch("llm_client.load_config", return_value=CONFIG) as mock_load:
            generate_response("hello")
        mock_load.assert_called_once()


class TestParseMetrics(unittest.TestCase):

    def test_invalid_values_become_none(self):
        metrics = parse_metrics({
            "model": "",
            "prompt_eval_count": -1,
            "eval_count": "20",
            "total_duration": None,
            "eval_duration": float("nan"),
        })
        self.assertEqual(metrics, LLMMetrics())

    def test_booleans_are_not_numbers(self):
        metrics = parse_metrics({"eval_count": True, "eval_duration": True,
                                 "prompt_eval_count": False})
        self.assertIsNone(metrics.output_tokens)
        self.assertIsNone(metrics.eval_duration_seconds)
        self.assertIsNone(metrics.input_tokens)

    def test_zero_duration_gives_no_throughput(self):
        metrics = parse_metrics({"eval_count": 20, "eval_duration": 0})
        self.assertEqual(metrics.eval_duration_seconds, 0.0)
        self.assertIsNone(metrics.tokens_per_second)

    def test_negative_and_infinite_durations_rejected(self):
        for value in [-1, -1e9, float("inf"), float("-inf")]:
            with self.subTest(value=value):
                metrics = parse_metrics({"eval_count": 20, "eval_duration": value,
                                         "total_duration": value})
                self.assertIsNone(metrics.eval_duration_seconds)
                self.assertIsNone(metrics.total_duration_seconds)
                self.assertIsNone(metrics.tokens_per_second)

    def test_throughput_requires_tokens(self):
        metrics = parse_metrics({"eval_duration": 1_000_000_000})
        self.assertIsNone(metrics.tokens_per_second)

    def test_zero_tokens_is_valid(self):
        metrics = parse_metrics({"eval_count": 0, "eval_duration": 1_000_000_000})
        self.assertEqual(metrics.tokens_per_second, 0.0)

    def test_float_durations_accepted(self):
        metrics = parse_metrics({"eval_count": 5, "eval_duration": 5e8})
        self.assertTrue(math.isclose(metrics.tokens_per_second, 10.0))

    def test_to_dict_is_json_serialisable(self):
        json.dumps(parse_metrics(FULL_BODY).to_dict())


class TestFormatMetrics(unittest.TestCase):

    def test_missing_values_shown_as_na(self):
        text = format_metrics(LLMMetrics())
        self.assertIn("Throughput:    n/a", text)
        self.assertIn("Model:         n/a", text)

    def test_values_formatted(self):
        text = format_metrics(parse_metrics(FULL_BODY))
        self.assertIn("Total time:    4.00 s", text)
        self.assertIn("Throughput:    10.00 tokens/s", text)


class TestClassifierIntegrationWithClient(unittest.TestCase):
    """Runs the real classifier + real client with only requests.post mocked,
    to check the layers agree on types and exceptions."""

    @patch("llm_client.time.sleep")
    @patch("llm_client.requests.post")
    def test_end_to_end_with_missing_metrics(self, mock_post, _sleep):
        from incident_classifier import classify_incident
        model_json = json.dumps({"category": "phishing", "severity": "low",
                                 "confidence": 0.9, "summary": "Phish."})
        mock_post.return_value = fake_response({"response": model_json})

        result = classify_incident("Suspicious email.", config=CONFIG)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["route"], "standard_processing")
        self.assertIsNone(result["metrics"]["tokens_per_second"])

    @patch("llm_client.time.sleep")
    @patch("llm_client.requests.post")
    def test_end_to_end_retry_exhaustion(self, mock_post, _sleep):
        from incident_classifier import classify_incident
        mock_post.side_effect = requests.ConnectionError()

        with self.assertLogs(level="WARNING"):
            result = classify_incident("Suspicious email.", config=CONFIG)

        self.assertEqual(result["status"], "api_failed")
        self.assertEqual(result["route"], "human_review")
        self.assertEqual(mock_post.call_count, 3)

    @patch("llm_client.requests.post")
    def test_end_to_end_missing_response_text(self, mock_post):
        from incident_classifier import classify_incident
        mock_post.return_value = fake_response({"model": "m"})

        with self.assertLogs(level="WARNING"):
            result = classify_incident("Suspicious email.", config=CONFIG)

        self.assertEqual(result["status"], "api_failed")


if __name__ == "__main__":
    unittest.main()
