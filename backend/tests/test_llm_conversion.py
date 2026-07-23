import json

import pytest

from llm.config import LLMConfig
from llm.converter import convert_with_llm, parse_model_response
from llm.errors import LLMProviderError, LLMResponseError
from syntax.conversion_service import convert_query
from syntax.hylos_language import HylosLanguageError


SCHEMA = {
    "dataset_name": "generic",
    "columns": [
        {"name": "Measured Response", "type": "number"},
        {"name": "Stability_Index", "type": "number"},
    ],
}


class FakeProvider:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.prompt = response, error, None

    def generate_json(self, prompt):
        self.prompt = prompt
        if self.error:
            raise self.error
        return self.response


def enabled_config():
    return LLMConfig(True, "ollama", "http://local", "", "model", 10, 0)


def structured_query(**overrides):
    query = {
        "design": "candidates",
        "design_space": "generic",
        "return_count": 4,
        "constraints": [{
            "kind": "numeric", "property": "measured_response",
            "operator": ">=", "value": "3.5",
        }],
        "preferences": [{
            "property": "stability index", "direction": "HIGH",
        }],
    }
    query.update(overrides)
    return {"status": "ok", "query": query}


def test_llm_structured_output_is_bound_to_the_same_typed_ir():
    provider = FakeProvider(json.dumps(structured_query()))

    query = convert_with_llm("request", SCHEMA, provider)

    assert query.constraints[0].property.name == "Measured Response"
    assert query.preferences[0].property.name == "Stability_Index"
    assert query.constraints[0].operator.value == ">="
    assert "Do not generate Hylos text" in provider.prompt


def test_malformed_or_extra_llm_output_is_rejected():
    with pytest.raises(LLMResponseError, match="malformed structured JSON"):
        parse_model_response('{"status":"ok","query":{},"extra":true}')


def test_model_produced_unknown_field_is_rejected():
    provider = FakeProvider(json.dumps(structured_query(constraints=[{
        "kind": "numeric", "property": "Invented Field", "operator": ">=", "value": "1",
    }])))
    with pytest.raises(HylosLanguageError, match="Unknown property"):
        convert_with_llm("request", SCHEMA, provider)


@pytest.mark.parametrize("provider", [
    FakeProvider(error=LLMProviderError("Ollama is not running or reachable")),
    FakeProvider(response="malformed"),
])
def test_deterministic_fallback_still_uses_typed_ir(provider):
    result = convert_query(
        "Find candidates and require Measured Response at least 3",
        SCHEMA,
        config=enabled_config(),
        provider=provider,
    )

    assert result.source == "deterministic_fallback"
    assert result.query.constraints[0].property.name == "Measured Response"


def test_llm_strict_operator_is_rejected():
    provider = FakeProvider(json.dumps(structured_query(constraints=[{
        "kind": "numeric", "property": "Measured Response", "operator": ">", "value": "3",
    }])))
    with pytest.raises(HylosLanguageError, match="Unsupported TARGET operator"):
        convert_with_llm("request", SCHEMA, provider)
