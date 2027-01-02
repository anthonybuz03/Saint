"""Minimal Ollama client with retries and structured performance metrics.

Reliability notes:
- Timeouts are a (connect, read) pair. The read timeout limits the wait
  *between bytes* from the server; it is NOT a total deadline for a request,
  and with retries the total wall-clock time can exceed any single timeout.
- Retrying inference can duplicate computation: if the server was still
  generating when the client gave up, the model may run the same prompt again.
  Attempts are therefore capped at MAX_ATTEMPTS.
"""

import logging
import math
import time
from dataclasses import asdict, dataclass
from typing import Optional

import requests

from config import AppConfig, load_config
from diagnostics import log_event

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3  # total attempts, including the first one
BACKOFF_BASE_SECONDS = 1.0  # waits 1s, then 2s between attempts
RETRYABLE_STATUS_CODES = frozenset({500, 502, 503, 504})
_NANOSECONDS_PER_SECOND = 1_000_000_000


class LLMResponseError(Exception):
    """The server answered successfully, but the body was unusable."""


@dataclass(frozen=True)
class LLMMetrics:
    """Performance metrics. Every field is optional: ``None`` means the server
    did not report the value or reported something invalid."""

    model: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_duration_seconds: Optional[float] = None
    eval_duration_seconds: Optional[float] = None
    tokens_per_second: Optional[float] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class LLMResult:
    text: str
    metrics: LLMMetrics
    attempts: int = 1


# ---------------------------------------------------------------- parsing ---

def _parse_token_count(value) -> Optional[int]:
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _parse_duration_seconds(value) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value < 0:
        return None
    return value / _NANOSECONDS_PER_SECOND


def parse_metrics(data: dict) -> LLMMetrics:
    """Extract optional metrics. Never raises for missing or bad values."""
    model = data.get("model")
    output_tokens = _parse_token_count(data.get("eval_count"))
    eval_seconds = _parse_duration_seconds(data.get("eval_duration"))

    tokens_per_second = None
    if output_tokens is not None and eval_seconds is not None and eval_seconds > 0:
        tokens_per_second = output_tokens / eval_seconds

    return LLMMetrics(
        model=model if isinstance(model, str) and model.strip() else None,
        input_tokens=_parse_token_count(data.get("prompt_eval_count")),
        output_tokens=output_tokens,
        total_duration_seconds=_parse_duration_seconds(data.get("total_duration")),
        eval_duration_seconds=eval_seconds,
        tokens_per_second=tokens_per_second,
    )


def parse_response_text(data) -> str:
    """Extract the required generated text or raise LLMResponseError."""
    if not isinstance(data, dict):
        raise LLMResponseError("Response body is not a JSON object.")
    text = data.get("response")
    if not isinstance(text, str) or not text.strip():
        raise LLMResponseError("Response body has no generated text.")
    return text


def format_metrics(metrics: LLMMetrics) -> str:
    """Human-readable metrics for the command line."""

    def show(value, fmt="{}", unit=""):
        return "n/a" if value is None else fmt.format(value) + unit

    return "\n".join([
        "--- AI Performance Metrics ---",
        f"Model:         {show(metrics.model)}",
        f"Input tokens:  {show(metrics.input_tokens)}",
        f"Output tokens: {show(metrics.output_tokens)}",
        f"Total time:    {show(metrics.total_duration_seconds, '{:.2f}', ' s')}",
        f"Throughput:    {show(metrics.tokens_per_second, '{:.2f}', ' tokens/s')}",
    ])


# ---------------------------------------------------------------- retries ---

def _is_retryable(error: requests.RequestException) -> bool:
    # ConnectTimeout is both a ConnectionError and a Timeout.
    if isinstance(error, (requests.ConnectionError, requests.Timeout)):
        return True
    if isinstance(error, requests.HTTPError):
        response = error.response
        return response is not None and response.status_code in RETRYABLE_STATUS_CODES
    return False


def _status_code(error) -> Optional[int]:
    response = getattr(error, "response", None)
    return getattr(response, "status_code", None)


def _post_with_retries(url: str, payload: dict, config: AppConfig):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=(config.connect_timeout, config.read_timeout),
            )
            response.raise_for_status()
            return response, attempt
        except requests.RequestException as error:
            retryable = _is_retryable(error)
            if not retryable or attempt == MAX_ATTEMPTS:
                log_event(
                    logger, logging.WARNING, "llm_request_failed",
                    attempt=attempt, retryable=retryable,
                    error_type=type(error).__name__,
                    status_code=_status_code(error),
                )
                raise
            delay = BACKOFF_BASE_SECONDS * (2 ** (attempt - 1))
            log_event(
                logger, logging.WARNING, "llm_request_retry",
                attempt=attempt, next_delay_seconds=delay,
                error_type=type(error).__name__,
                status_code=_status_code(error),
            )
            time.sleep(delay)
    raise AssertionError("unreachable")  # pragma: no cover


# ------------------------------------------------------------- public API ---

def generate_response(
    prompt: str,
    json_mode: bool = False,
    config: Optional[AppConfig] = None,
) -> LLMResult:
    """Send a prompt to Ollama and return the text plus metrics.

    Raises:
        ConfigurationError: settings are missing or invalid.
        requests.RequestException: network/HTTP failure after retries.
        LLMResponseError: the server replied but the body was unusable.
    """
    if config is None:
        config = load_config()

    payload = {
        "model": config.model,
        "prompt": prompt,
        "stream": False,
        # Qwen3-specific: disable the "thinking" trace so only the answer
        # is returned. Other models ignore or reject this flag.
        "think": False,
    }
    if json_mode:
        payload["format"] = "json"

    response, attempts = _post_with_retries(
        f"{config.base_url}/api/generate", payload, config
    )

    # Malformed successful responses are not retried: the same request would
    # most likely produce the same unusable body.
    try:
        data = response.json()
    except ValueError:  # includes requests.JSONDecodeError
        raise LLMResponseError("Response body is not valid JSON.") from None

    text = parse_response_text(data)
    return LLMResult(text=text, metrics=parse_metrics(data), attempts=attempts)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    prompt = "Explain what a cybersecurity incident is in two sentences."
    result = generate_response(prompt)
    print("LLM Response:")
    print(result.text)
    print()
    print(format_metrics(result.metrics))


if __name__ == "__main__":
    main()
