"""Removed unsafe direct natural-language-to-text generator.

Use ``syntax.hylos_language.natural_language_to_query`` followed by
``assert_round_trip`` instead.
"""


def generate_hylos_query(_nl_query: str) -> str:
    raise RuntimeError("Direct Hylos text generation is disabled; use the typed language pipeline")
