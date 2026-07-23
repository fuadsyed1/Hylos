import json
import re

from llm.errors import LLMResponseError
from llm.prompt import build_conversion_prompt
from syntax.hylos_language import (
    HylosLanguageError,
    catalog_from_schema,
    query_from_structured,
)


def parse_model_response(raw: str) -> dict:
    if not isinstance(raw, str) or not raw.strip():
        raise LLMResponseError("LLM returned empty output")

    cleaned = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMResponseError("LLM returned malformed structured JSON") from exc
    if not isinstance(payload, dict) or set(payload) - {"status", "query"}:
        raise LLMResponseError("LLM returned malformed structured JSON")
    if payload.get("status") == "unsupported" and set(payload) == {"status"}:
        return payload
    if payload.get("status") != "ok" or not isinstance(payload.get("query"), dict) or set(payload) != {"status", "query"}:
        raise LLMResponseError("LLM returned malformed structured JSON")
    return payload


def convert_with_llm(nl_query: str, schema: dict, provider):
    parsed = parse_model_response(
        provider.generate_json(build_conversion_prompt(nl_query, schema))
    )
    if parsed["status"] == "unsupported":
        raise HylosLanguageError("LLM could not safely map the request")
    return query_from_structured(parsed["query"], catalog_from_schema(schema))
