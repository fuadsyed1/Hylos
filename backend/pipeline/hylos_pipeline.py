"""Typed generation-only Hylos pipeline.

Execution is deliberately outside this module.  A successful result means the
query is valid, canonically rendered, and parser round-trip safe.
"""
from syntax.hylos_language import HylosCatalog, HylosLanguageError, HylosQuery, assert_round_trip


def run_hylos_pipeline(query, catalog):
    if not isinstance(query, HylosQuery) or not isinstance(catalog, HylosCatalog):
        return {
            "success": False,
            "query": None,
            "hylos": None,
            "error": "Typed HylosQuery and HylosCatalog are required",
        }
    try:
        return {"success": True, "query": query, "hylos": assert_round_trip(query, catalog), "error": None}
    except HylosLanguageError as error:
        return {"success": False, "query": query, "hylos": None, "error": str(error)}
