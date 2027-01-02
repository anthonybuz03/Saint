import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from config import (
    DEFAULT_CONNECT_TIMEOUT,
    DEFAULT_READ_TIMEOUT,
    AppConfig,
    ConfigurationError,
    load_config,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

VALID_ENV = {
    "OLLAMA_BASE_URL": "http://localhost:11434/",
    "OLLAMA_MODEL": "qwen3:8b",
}


class TestConfig(unittest.TestCase):

    def test_valid_config_with_defaults(self):
        config = load_config(VALID_ENV)
        self.assertEqual(config, AppConfig(
            base_url="http://localhost:11434",  # trailing slash removed
            model="qwen3:8b",
            connect_timeout=DEFAULT_CONNECT_TIMEOUT,
            read_timeout=DEFAULT_READ_TIMEOUT,
        ))

    def test_custom_timeouts(self):
        config = load_config({**VALID_ENV, "OLLAMA_CONNECT_TIMEOUT": "2.5",
                              "OLLAMA_READ_TIMEOUT": "60"})
        self.assertEqual(config.connect_timeout, 2.5)
        self.assertEqual(config.read_timeout, 60.0)

    def test_missing_required_settings(self):
        for missing in ["OLLAMA_BASE_URL", "OLLAMA_MODEL"]:
            for value in [None, "", "   "]:
                env = dict(VALID_ENV)
                if value is None:
                    del env[missing]
                else:
                    env[missing] = value
                with self.subTest(missing=missing, value=value):
                    with self.assertRaises(ConfigurationError) as ctx:
                        load_config(env)
                    self.assertIn(missing, str(ctx.exception))

    def test_invalid_base_url(self):
        for url in ["localhost:11434", "ftp://localhost", "None", "http://"]:
            with self.subTest(url=url):
                with self.assertRaises(ConfigurationError):
                    load_config({**VALID_ENV, "OLLAMA_BASE_URL": url})

    def test_invalid_timeouts(self):
        for value in ["abc", "0", "-5", "nan", "inf"]:
            with self.subTest(value=value):
                with self.assertRaises(ConfigurationError):
                    load_config({**VALID_ENV, "OLLAMA_READ_TIMEOUT": value})

    def test_error_message_does_not_echo_value(self):
        secret_looking = "http//secret-token-abc123"
        with self.assertRaises(ConfigurationError) as ctx:
            load_config({**VALID_ENV, "OLLAMA_BASE_URL": secret_looking})
        self.assertNotIn("secret-token-abc123", str(ctx.exception))

    @patch("config.load_dotenv")
    def test_explicit_env_never_reads_dotenv(self, mock_load_dotenv):
        load_config(VALID_ENV)
        mock_load_dotenv.assert_not_called()

    @patch.dict("os.environ", VALID_ENV, clear=True)
    @patch("config.load_dotenv")
    def test_default_path_loads_dotenv_only_when_called(self, mock_load_dotenv):
        mock_load_dotenv.assert_not_called()
        load_config()
        mock_load_dotenv.assert_called_once()
        mock_load_dotenv.reset_mock()
        load_config(load_env_file=False)
        mock_load_dotenv.assert_not_called()

    def test_importing_modules_does_not_read_configuration(self):
        # Use a fresh interpreter so the import really happens here. If any
        # module called load_dotenv() at import time, the child exits with 3.
        code = (
            "import dotenv\n"
            "def fail(*a, **k):\n"
            "    raise SystemExit(3)\n"
            "dotenv.load_dotenv = fail\n"
            "import config, llm_client, incident_classifier\n"
        )
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        completed = subprocess.run(
            [sys.executable, "-c", code], cwd=PROJECT_ROOT, env=env,
            capture_output=True, timeout=60,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr.decode())


if __name__ == "__main__":
    unittest.main()
