from syntax.hylos_language import HylosQuery, HylosCatalog, render_query


def render_syntax(query, catalog=None):
    """Compatibility facade for the authoritative typed renderer."""
    if not isinstance(query, HylosQuery) or not isinstance(catalog, HylosCatalog):
        return {
            "success": False,
            "error": "Legacy templates are disabled; provide typed HylosQuery and HylosCatalog",
            "query": None,
        }
    try:
        return {"success": True, "error": None, "query": render_query(query, catalog)}
    except ValueError as error:
        return {"success": False, "error": str(error), "query": None}
