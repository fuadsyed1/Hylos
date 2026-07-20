import csv
from pathlib import Path


class CSVExecutionError(ValueError):
    pass


NUMERIC_TYPES = {"integer", "number"}


def _unquote(value):
    text = str(value).strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
        return text[1:-1]
    return text


def _coerce(value, column_type):
    value = _unquote(value)
    if column_type in NUMERIC_TYPES:
        try:
            return float(value)
        except (TypeError, ValueError) as error:
            raise CSVExecutionError(f"Invalid numeric value for query: {value}") from error
    if column_type == "boolean":
        normalized = value.casefold()
        if normalized in {"true", "1", "yes"}:
            return True
        if normalized in {"false", "0", "no"}:
            return False
        raise CSVExecutionError(f"Invalid boolean value for query: {value}")
    return value.casefold()


def _matches(left, operator, right):
    return {
        ">": left > right,
        ">=": left >= right,
        "<": left < right,
        "<=": left <= right,
        "=": left == right,
    }.get(operator, False)


def _row_matches(row, conditions, column_types):
    for condition in conditions:
        property_name = condition["property"]
        column_type = column_types[property_name]
        raw_value = row.get(property_name, "")
        try:
            left = _coerce(raw_value, column_type)
            right = _coerce(condition["value"], column_type)
        except CSVExecutionError:
            return False
        if not _matches(left, condition["operator"], right):
            return False
    return True


def _sort_key(row, property_name, column_type):
    try:
        return _coerce(row.get(property_name, ""), column_type)
    except CSVExecutionError:
        return float("-inf") if column_type in NUMERIC_TYPES else ""


def execute_hylos_query(query, dataset):
    """Execute a validated semantic HylosQuery against one uploaded CSV."""
    schema = dataset.get("schema_json") or {}
    columns = schema.get("columns") or []
    column_names = [column["name"] for column in columns]
    column_types = {column["name"]: column["type"] for column in columns}
    source_path = Path(dataset.get("file_path") or "")

    if not source_path.is_file():
        raise CSVExecutionError("Uploaded dataset file is missing")

    conditions = [*query.targets, *query.constraints]
    for condition in conditions:
        if condition["property"] not in column_types:
            raise CSVExecutionError(f"Query references an unknown column: {condition['property']}")

    with source_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = [
            {column: row.get(column, "") for column in column_names}
            for row in reader
            if _row_matches(row, conditions, column_types)
        ]

    matched_count = len(rows)
    query_columns = [condition["property"] for condition in conditions]

    if query.preferences:
        preference = query.preferences[0]
        property_name = preference["property"]
        if property_name not in column_types:
            raise CSVExecutionError(f"Query references an unknown column: {property_name}")
        query_columns.append(property_name)
        rows.sort(
            key=lambda row: _sort_key(row, property_name, column_types[property_name]),
            reverse=preference.get("direction") == "highest",
        )

    returned_rows = rows[: query.k]
    return {
        "columns": column_names,
        "rows": returned_rows,
        "matched_count": matched_count,
        "returned_count": len(returned_rows),
        "query_columns": list(dict.fromkeys(query_columns)),
    }
