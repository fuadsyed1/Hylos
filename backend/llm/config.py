import json
import os
from dataclasses import dataclass
from pathlib import Path

from llm.errors import LLMConfigurationError


TRUE_VALUES = {"1", "true", "yes", "on"}
SUPPORTED_PROVIDERS = {"ollama", "openai_compatible"}
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def _load_env_file():
    if not ENV_FILE.is_file():
        return
    for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        if name:
            os.environ.setdefault(name, value.strip().strip('"\''))


@dataclass(frozen=True)
class LLMConfig:
    enabled: bool
    provider: str
    base_url: str
    api_key: str
    model_name: str
    timeout_seconds: float
    temperature: float
    chat_completions_path: str = "/chat/completions"
    response_format_mode: str = "json_object"
    auth_header: str = "Authorization"
    auth_scheme: str = "Bearer"
    extra_headers: dict | None = None

    @classmethod
    def from_env(cls):
        _load_env_file()
        try:
            extra_headers = json.loads(os.getenv("LLM_EXTRA_HEADERS_JSON", "{}"))
            if not isinstance(extra_headers, dict) or not all(
                isinstance(name, str) and isinstance(value, str)
                for name, value in extra_headers.items()
            ):
                raise ValueError("LLM_EXTRA_HEADERS_JSON must contain string headers")

            config = cls(
                enabled=os.getenv("LLM_ENABLED", "false").casefold() in TRUE_VALUES,
                provider=os.getenv("LLM_PROVIDER", "").strip().casefold(),
                base_url=os.getenv("LLM_BASE_URL", "").strip(),
                api_key=os.getenv("LLM_API_KEY", "").strip(),
                model_name=os.getenv("LLM_MODEL_NAME", "").strip(),
                timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "120")),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
                chat_completions_path=os.getenv(
                    "LLM_CHAT_COMPLETIONS_PATH", "/chat/completions"
                ).strip(),
                response_format_mode=os.getenv(
                    "LLM_RESPONSE_FORMAT_MODE", "json_object"
                ).strip().casefold(),
                auth_header=os.getenv("LLM_AUTH_HEADER", "Authorization").strip(),
                auth_scheme=os.getenv("LLM_AUTH_SCHEME", "Bearer").strip(),
                extra_headers=extra_headers,
            )
        except (ValueError, json.JSONDecodeError) as exc:
            raise LLMConfigurationError("Invalid numeric or JSON LLM configuration") from exc

        if config.enabled:
            if config.provider not in SUPPORTED_PROVIDERS:
                raise LLMConfigurationError("Unsupported LLM_PROVIDER")
            if not config.base_url or not config.model_name:
                raise LLMConfigurationError("LLM_BASE_URL and LLM_MODEL_NAME are required")
            if config.timeout_seconds <= 0:
                raise LLMConfigurationError("LLM_TIMEOUT_SECONDS must be positive")
            if config.response_format_mode not in {"json_object", "none"}:
                raise LLMConfigurationError(
                    "LLM_RESPONSE_FORMAT_MODE must be json_object or none"
                )
            if config.api_key and not config.auth_header:
                raise LLMConfigurationError("LLM_AUTH_HEADER is required with an API key")

        return config
