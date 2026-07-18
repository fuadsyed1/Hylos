import json

import pytest

from llm.config import LLMConfig
from llm.converter import convert_with_llm, parse_model_response
from llm.errors import LLMProviderError, LLMResponseError
from syntax.conversion_service import convert_query
from syntax.nl_converter import NLConversionError


SCHEMA = {
    "original_filename": "Generic.csv",
    "dataset_name": "generic",
    "columns": [
        {"name": "Measured Response", "type": "number", "sample_values": []},
        {"name": "Stability_Index", "type": "number", "sample_values": []},
    ],
    "row_count": 0,
}


class FakeProvider:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.prompt = None

    def generate_json(self, prompt):
        self.prompt = prompt
        if self.error:
            raise self.error
        return self.response


def enabled_config():
    return LLMConfig(True, "ollama", "http://local", "", "model", 10, 0)


def test_json_parsing_and_exact_csv_field_preservation():
    provider = FakeProvider(json.dumps({
        "rule": "full_hylos_query",
        "slots": {
            "k": 4,
            "constraint_property": "measured_response",
            "constraint_operator": ">",
            "constraint_value": 3.5,
            "preference_property": "stability index",
            "preference_direction": "highest",
        },
    }))

    parsed = convert_with_llm("request", SCHEMA, provider)

    assert parsed["slots"]["constraint_property"] == "Measured Response"
    assert parsed["slots"]["preference_property"] == "Stability_Index"
    assert parsed["slots"]["constraint_value"] == "3.5"
    assert "Measured Response" in provider.prompt
    assert "Allowed operators" in provider.prompt


def test_malformed_model_response_is_rejected():
    with pytest.raises(LLMResponseError, match="malformed structured JSON"):
        parse_model_response("not json")


def test_model_produced_unknown_field_is_rejected():
    provider = FakeProvider(json.dumps({
        "rule": "hard_constraint",
        "slots": {
            "constraint_property": "Invented Field",
            "constraint_operator": ">",
            "constraint_value": "1",
        },
    }))
    with pytest.raises(NLConversionError, match="Unknown column reference"):
        convert_with_llm("request", SCHEMA, provider)


@pytest.mark.parametrize(
    "provider",
    [
        FakeProvider(error=LLMProviderError("Ollama is not running or reachable")),
        FakeProvider(response="malformed"),
    ],
)
def test_deterministic_fallback_when_llm_fails(provider):
    result = convert_query(
        "Find candidates with Measured Response above 3",
        SCHEMA,
        config=enabled_config(),
        provider=provider,
    )

    assert result.source == "deterministic_fallback"
    assert result.parsed["slots"]["constraint_property"] == "Measured Response"


def test_schema_grounded_alias_mapping_from_llm():
    schema = {
        **SCHEMA,
        "columns": [
            *SCHEMA["columns"],
            {"name": "Rdkit Descriptor Molwt", "type": "number", "sample_values": []},
        ],
    }
    provider = FakeProvider(json.dumps({
        "rule": "full_hylos_query",
        "slots": {
            "k": 10,
            "constraint_property": "Rdkit Descriptor Molwt",
            "constraint_operator": "<",
            "constraint_value": 500,
            "preference_property": "Rdkit Descriptor Molwt",
            "preference_direction": "lowest",
        },
    }))

    parsed = convert_with_llm(
        "Show lightweight compounds ranked from lowest molecular weight",
        schema,
        provider,
    )

    assert parsed["slots"]["constraint_property"] == "Rdkit Descriptor Molwt"
    assert parsed["slots"]["preference_property"] == "Rdkit Descriptor Molwt"


def test_both_converters_fail_with_safe_field_hint():
    provider = FakeProvider(error=LLMProviderError("Ollama is not running or reachable"))
    with pytest.raises(NLConversionError) as exc_info:
        convert_query(
            "perform an unsupported operation",
            SCHEMA,
            config=enabled_config(),
            provider=provider,
        )

    message = str(exc_info.value)
    assert "Ollama is not running" in message
    assert "Measured Response" in message
    assert "Stability_Index" in message
