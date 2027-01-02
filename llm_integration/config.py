"""Configuration loading and validation.

Configuration is loaded *explicitly* by calling ``load_config()``. Nothing is
read from the environment or from a local ``.env`` file when this module is
imported, which keeps imports side-effect free and lets tests supply their own
settings without touching a developer's ``.env``.
"""

import math
import os
from dataclasses import dataclass
from typing import Mapping, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv

DEFAULT_CONNECT_TIMEOUT = 5.0
DEFAULT_READ_TIMEOUT = 120.0


class ConfigurationError(Exception):
    """Raised when required settings are missing or invalid.

    Messages name the setting that is wrong but never echo its value, so a
    misplaced secret is not copied into logs or terminal output.
    """


@dataclass(frozen=True)
class AppConfig:
    base_url: str
    model: str
    connect_timeout: float = DEFAULT_CONNECT_TIMEOUT
    read_timeout: float = DEFAULT_READ_TIMEOUT


def _read_positive_float(env: Mapping[str, str], name: str, default: float) -> float:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ConfigurationError(f"{name} must be a number of seconds.") from None
    if not math.isfinite(value) or value <= 0:
        raise ConfigurationError(f"{name} must be a positive, finite number of seconds.")
    return value


def load_config(
    env: Optional[Mapping[str, str]] = None,
    *,
    load_env_file: bool = True,
) -> AppConfig:
    """Build and validate the application configuration.

    Args:
        env: Mapping of setting names to values. When omitted, the process
            environment is used (after optionally loading ``.env``).
        load_env_file: When ``env`` is omitted, load a local ``.env`` file
            first. Existing environment variables are not overridden.
    """
    if env is None:
        if load_env_file:
            load_dotenv()
        env = os.environ

    base_url = (env.get("OLLAMA_BASE_URL") or "").strip()
    if not base_url:
        raise ConfigurationError(
            "OLLAMA_BASE_URL is not set. Copy .env.example to .env and set it "
            "(for example http://localhost:11434)."
        )
    parsed = urlparse(base_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ConfigurationError(
            "OLLAMA_BASE_URL must be an absolute http:// or https:// URL."
        )

    model = (env.get("OLLAMA_MODEL") or "").strip()
    if not model:
        raise ConfigurationError(
            "OLLAMA_MODEL is not set. Copy .env.example to .env and set it "
            "(for example qwen3:8b)."
        )

    return AppConfig(
        base_url=base_url.rstrip("/"),
        model=model,
        connect_timeout=_read_positive_float(
            env, "OLLAMA_CONNECT_TIMEOUT", DEFAULT_CONNECT_TIMEOUT
        ),
        read_timeout=_read_positive_float(
            env, "OLLAMA_READ_TIMEOUT", DEFAULT_READ_TIMEOUT
        ),
    )
