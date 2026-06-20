def generate_hylos_query(nl_query: str) -> str:
    text = nl_query.strip()

    if not text:
        return ""

    return f'FIND design IN design_space WHERE intent = "{text}"'