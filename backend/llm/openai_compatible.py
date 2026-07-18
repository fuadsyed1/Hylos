from llm.base import LLMProvider, post_json
from llm.errors import LLMResponseError


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, config):
        self.config = config

    def generate_json(self, prompt: str) -> str:
        headers = {
            "Content-Type": "application/json",
            **(self.config.extra_headers or {}),
        }
        if self.config.api_key:
            auth_value = " ".join(
                part for part in (self.config.auth_scheme, self.config.api_key) if part
            )
            headers[self.config.auth_header] = auth_value

        path = self.config.chat_completions_path
        url = self.config.base_url.rstrip("/")
        if path:
            url += "/" + path.strip("/")

        payload = {
            "model": self.config.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.config.temperature,
            "stream": False,
        }
        if self.config.response_format_mode == "json_object":
            payload["response_format"] = {"type": "json_object"}

        result = post_json(
            url,
            payload,
            headers,
            self.config.timeout_seconds,
            "OpenAI-compatible provider",
        )
        choices = result.get("choices") or []
        content = choices[0].get("message", {}).get("content") if choices else None
        if isinstance(content, list):
            content = "".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and isinstance(block.get("text"), str)
            )
        if not isinstance(content, str) or not content.strip():
            raise LLMResponseError("OpenAI-compatible provider returned empty output")
        return content
