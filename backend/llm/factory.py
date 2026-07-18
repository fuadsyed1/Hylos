from llm.errors import LLMConfigurationError
from llm.ollama import OllamaProvider
from llm.openai_compatible import OpenAICompatibleProvider


def create_provider(config):
    if config.provider == "ollama":
        return OllamaProvider(config)
    if config.provider == "openai_compatible":
        return OpenAICompatibleProvider(config)
    raise LLMConfigurationError("Unsupported LLM_PROVIDER")
