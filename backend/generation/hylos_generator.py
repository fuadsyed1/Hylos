"""Compatibility name for the authoritative typed Hylos renderer."""
from syntax.hylos_language import HylosCatalog, HylosQuery, render_query


def generate_hylos(query, catalog=None):
    if not isinstance(query, HylosQuery) or not isinstance(catalog, HylosCatalog):
        raise ValueError("generate_hylos requires typed HylosQuery and HylosCatalog")
    return render_query(query, catalog)
