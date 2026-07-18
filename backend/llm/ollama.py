from llm.base import LLMProvider, post_json
from llm.errors import LLMResponseError


class OllamaProvider(LLMProvider):
    def __init__(self, config):
        self.config = config

    def generate_json(self, prompt: str) -> str:
        result = post_json(
            f"{self.config.base_url.rstrip('/')}/api/chat",
            {
                "model": self.config.model_name,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "format": "json",
                "think": False,
                "options": {"temperature": self.config.temperature},
            },
            {"Content-Type": "application/json"},
            self.config.timeout_seconds,
            "Ollama",
        )
        content = (result.get("message") or {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise LLMResponseError("Ollama returned empty output")
        return content
