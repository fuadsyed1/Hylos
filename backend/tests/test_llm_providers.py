import json
from dataclasses import replace
from urllib import error

import pytest

from llm.config import LLMConfig
from llm.errors import LLMProviderError, LLMResponseError, LLMTimeoutError
from llm.factory import create_provider
from llm.ollama import OllamaProvider
from llm.openai_compatible import OpenAICompatibleProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def config(provider="ollama", api_key=""):
    return LLMConfig(True, provider, "http://provider.test/v1", api_key, "model-x", 12, 0)


def test_provider_selection_from_environment(monkeypatch):
    values = {
        "LLM_ENABLED": "true",
        "LLM_PROVIDER": "openai_compatible",
        "LLM_BASE_URL": "https://example.test/v1",
        "LLM_API_KEY": "secret",
        "LLM_MODEL_NAME": "future-model",
        "LLM_TIMEOUT_SECONDS": "45",
        "LLM_TEMPERATURE": "0",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)

    loaded = LLMConfig.from_env()
    provider = create_provider(loaded)

    assert loaded.model_name == "future-model"
    assert loaded.timeout_seconds == 45
    assert isinstance(provider, OpenAICompatibleProvider)


def test_configuration_can_load_ignored_dotenv_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_ENABLED=true\nLLM_PROVIDER=ollama\n"
        "LLM_BASE_URL=http://local.test\nLLM_MODEL_NAME=local-model\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("llm.config.ENV_FILE", env_file)
    for name in (
        "LLM_ENABLED", "LLM_PROVIDER", "LLM_BASE_URL", "LLM_MODEL_NAME",
        "LLM_API_KEY", "LLM_TIMEOUT_SECONDS", "LLM_TEMPERATURE",
    ):
        monkeypatch.delenv(name, raising=False)

    loaded = LLMConfig.from_env()

    assert loaded.enabled is True
    assert loaded.provider == "ollama"
    assert loaded.model_name == "local-model"


def test_ollama_request_construction(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured.update(url=req.full_url, body=json.loads(req.data), timeout=timeout)
        return FakeResponse(b'{"message":{"content":"{\\"rule\\":\\"basic_retrieval\\"}"}}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    output = OllamaProvider(config()).generate_json("prompt text")

    assert captured["url"] == "http://provider.test/v1/api/chat"
    assert captured["body"]["model"] == "model-x"
    assert captured["body"]["format"] == "json"
    assert captured["body"]["think"] is False
    assert captured["body"]["options"]["temperature"] == 0
    assert captured["timeout"] == 12
    assert output == '{"rule":"basic_retrieval"}'


def test_openai_compatible_request_construction(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured.update(
            url=req.full_url,
            body=json.loads(req.data),
            authorization=req.get_header("Authorization"),
        )
        return FakeResponse(b'{"choices":[{"message":{"content":"{}"}}]}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    output = OpenAICompatibleProvider(config("openai_compatible", "token")).generate_json("prompt")

    assert captured["url"] == "http://provider.test/v1/chat/completions"
    assert captured["authorization"] == "Bearer token"
    assert captured["body"]["response_format"] == {"type": "json_object"}
    assert captured["body"]["temperature"] == 0
    assert output == "{}"


def test_openai_compatible_without_response_format(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured.update(url=req.full_url, body=json.loads(req.data))
        return FakeResponse(b'{"choices":[{"message":{"content":"{}"}}]}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    provider_config = replace(
        config("openai_compatible", "token"),
        base_url="http://provider.test",
        chat_completions_path="/v1/chat/completions",
        response_format_mode="none",
    )

    OpenAICompatibleProvider(provider_config).generate_json("prompt")

    assert captured["url"] == "http://provider.test/v1/chat/completions"
    assert "response_format" not in captured["body"]


def test_openai_compatible_custom_auth_and_headers(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured.update(headers=dict(req.header_items()))
        return FakeResponse(
            json.dumps({
                "choices": [{
                    "message": {
                        "content": [{"type": "text", "text": "{}"}],
                    },
                }],
            }).encode("utf-8")
        )

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    provider_config = replace(
        config("openai_compatible", "token"),
        auth_header="X-API-Key",
        auth_scheme="",
        extra_headers={"X-Client": "hylos"},
    )

    output = OpenAICompatibleProvider(provider_config).generate_json("prompt")

    assert captured["headers"]["X-api-key"] == "token"
    assert captured["headers"]["X-client"] == "hylos"
    assert output == "{}"


@pytest.mark.parametrize(
    ("raised", "error_type"),
    [
        (TimeoutError(), LLMTimeoutError),
        (error.URLError("offline"), LLMProviderError),
    ],
)
def test_provider_timeout_and_connection_failures(monkeypatch, raised, error_type):
    def fail(*args, **kwargs):
        raise raised

    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(error_type):
        OllamaProvider(config()).generate_json("prompt")


def test_malformed_provider_envelope(monkeypatch):
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda *args, **kwargs: FakeResponse(b"not-json"),
    )
    with pytest.raises(LLMResponseError, match="malformed JSON"):
        OllamaProvider(config()).generate_json("prompt")
