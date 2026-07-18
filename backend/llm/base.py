import json
import socket
from abc import ABC, abstractmethod
from urllib import error, request

from llm.errors import LLMProviderError, LLMResponseError, LLMTimeoutError


class LLMProvider(ABC):
    @abstractmethod
    def generate_json(self, prompt: str) -> str:
        raise NotImplementedError


def post_json(url, payload, headers, timeout, provider_name):
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=body, headers=headers, method="POST")

    try:
        with request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except (TimeoutError, socket.timeout) as exc:
        raise LLMTimeoutError(f"{provider_name} request timed out") from exc
    except error.HTTPError as exc:
        if exc.code == 404:
            raise LLMProviderError(f"{provider_name} model is unavailable") from exc
        raise LLMProviderError(f"{provider_name} request failed") from exc
    except error.URLError as exc:
        raise LLMProviderError(f"{provider_name} is not running or reachable") from exc

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LLMResponseError(f"{provider_name} returned malformed JSON") from exc

    if not isinstance(result, dict):
        raise LLMResponseError(f"{provider_name} returned an invalid response")
    return result
