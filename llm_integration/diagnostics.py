"""Safe structured diagnostic logging.

Log lines look like ``event=classification_failed status=api_failed
error_type=ConnectTimeout``. Callers must only pass *metadata* (event names,
exception class names, counts, lengths, status codes, schema field names).

Never pass raw prompts, incident text, raw model output, secrets, or exception
messages: exception messages can embed request details or input values.
"""

import logging

_MAX_VALUE_LENGTH = 120
_SAFE_SCALARS = (int, float, bool, type(None))


def _format_value(value):
    if isinstance(value, _SAFE_SCALARS):
        return str(value)
    text = str(value)
    # Keep each field short and on one line so a log entry cannot be used to
    # smuggle large or multi-line content.
    text = " ".join(text.split())
    if len(text) > _MAX_VALUE_LENGTH:
        text = text[:_MAX_VALUE_LENGTH] + "..."
    return text


def log_event(logger: logging.Logger, level: int, event: str, **fields) -> None:
    parts = [f"event={event}"]
    for key in sorted(fields):
        parts.append(f"{key}={_format_value(fields[key])}")
    logger.log(level, " ".join(parts))
