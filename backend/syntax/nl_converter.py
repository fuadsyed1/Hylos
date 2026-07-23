"""Compatibility entry points for natural-language conversion.

The language rules live in :mod:`syntax.hylos_language`; this module keeps the
old import path without maintaining a second grammar.
"""
from syntax.hylos_language import (
    HylosLanguageError,
    catalog_from_schema,
    natural_language_to_query,
    normalize_identifier,
)


DEFAULT_TOP_K = 10
NLConversionError = HylosLanguageError


def normalize_field_reference(value: str) -> str:
    return normalize_identifier(value)


def convert_nl_to_typed_query(nl_query: str, schema: dict):
    return natural_language_to_query(nl_query, catalog_from_schema(schema))


def convert_nl_to_hylos_input(nl_query: str, schema: dict):
    """Deprecated structured adapter; callers should use the typed query.

    It intentionally returns only official, typed fields rather than the
    legacy rule/template names.
    """
    query = convert_nl_to_typed_query(nl_query, schema)
    return {"query": query}


def normalize_structured_hylos_input(*_args, **_kwargs):
    raise NLConversionError(
        "Legacy rule/slot LLM payloads are unsupported; use the typed Hylos schema"
    )
