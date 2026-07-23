from dataclasses import dataclass

from llm.config import LLMConfig
from llm.converter import convert_with_llm
from llm.errors import LLMError
from llm.factory import create_provider
from syntax.hylos_language import (
    HylosLanguageError,
    HylosQuery,
    catalog_from_schema,
    natural_language_to_query,
)


@dataclass(frozen=True)
class ConversionResult:
    query: HylosQuery
    source: str


def _field_hint(schema):
    names = [column["name"] for column in schema.get("columns", [])]
    preview = ", ".join(names[:12])
    if len(names) > 12:
        preview += ", ..."
    return preview


def convert_query(nl_query, schema, config=None, provider=None):
    llm_error = None
    llm_attempted = False

    try:
        config = config or LLMConfig.from_env()
    except LLMError as error:
        config = None
        llm_error = str(error)

    if config and config.enabled:
        llm_attempted = True
        try:
            active_provider = provider or create_provider(config)
            return ConversionResult(
                query=convert_with_llm(nl_query, schema, active_provider),
                source="llm",
            )
        except (LLMError, HylosLanguageError) as error:
            llm_error = str(error)

    try:
        return ConversionResult(
            query=natural_language_to_query(nl_query, catalog_from_schema(schema)),
            source=("deterministic_fallback" if llm_attempted else "deterministic"),
        )
    except HylosLanguageError as error:
        hint = _field_hint(schema)
        base = (
            "I could not map that request safely to the uploaded dataset. "
            f"Mention one of these fields: {hint}."
        )
        details = llm_error or str(error)
        raise HylosLanguageError(f"{details}. {base}") from error
