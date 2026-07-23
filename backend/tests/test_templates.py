from syntax.templates import SYNTAX_TEMPLATES


def test_legacy_templates_are_disabled_in_favor_of_typed_hylos_language():
    assert SYNTAX_TEMPLATES == {}
