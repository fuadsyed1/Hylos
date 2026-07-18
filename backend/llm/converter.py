import json
import re

from pydantic import ValidationError

from llm.errors import LLMResponseError
from llm.models import ModelConversion
from llm.prompt import build_conversion_prompt
from syntax.nl_converter import NLConversionError, normalize_structured_hylos_input


def parse_model_response(raw: str) -> ModelConversion:
    if not isinstance(raw, str) or not raw.strip():
        raise LLMResponseError("LLM returned empty output")

    cleaned = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)

    try:
        payload = json.loads(cleaned)
        return ModelConversion.model_validate(payload)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise LLMResponseError("LLM returned malformed structured JSON") from exc


def convert_with_llm(nl_query: str, schema: dict, provider):
    parsed = parse_model_response(
        provider.generate_json(build_conversion_prompt(nl_query, schema))
    )
    if parsed.status == "clarification":
        raise NLConversionError(parsed.message)
    return normalize_structured_hylos_input(
        parsed.rule,
        parsed.slots.model_dump(),
        schema,
    )
