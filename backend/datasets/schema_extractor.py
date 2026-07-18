import csv
import math
import re
from pathlib import Path


DEFAULT_SAMPLE_SIZE = 5
BOOLEAN_VALUES = {"true", "false", "yes", "no"}


class CSVSchemaError(ValueError):
    """Raised when an uploaded file cannot produce a valid CSV schema."""


def normalize_dataset_name(filename: str) -> str:
    stem = Path(filename).stem.casefold()
    normalized = re.sub(r"[^\w]+", "_", stem, flags=re.UNICODE).strip("_")
    return normalized or "dataset"


def _infer_value_type(value: str):
    value = value.strip()

    if not value:
        return None

    if value.casefold() in BOOLEAN_VALUES:
        return "boolean"

    try:
        int(value)
        return "integer"
    except ValueError:
        pass

    try:
        number = float(value)
        if math.isfinite(number):
            return "number"
    except ValueError:
        pass

    return "string"


def _merge_types(current_type, value_type):
    if value_type is None:
        return current_type

    if current_type is None or current_type == value_type:
        return value_type

    if {current_type, value_type} <= {"integer", "number"}:
        return "number"

    return "string"


def extract_csv_schema(
    file_path,
    original_filename=None,
    sample_size=DEFAULT_SAMPLE_SIZE,
):
    path = Path(file_path)
    filename = Path(original_filename or path.name).name

    if Path(filename).suffix.casefold() != ".csv":
        raise CSVSchemaError("Only CSV files are supported")

    if sample_size < 0:
        raise ValueError("sample_size must be non-negative")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.reader(csv_file, strict=True)

            try:
                headers = next(reader)
            except StopIteration as exc:
                raise CSVSchemaError("CSV file is empty") from exc

            if not headers or any(not header.strip() for header in headers):
                raise CSVSchemaError("CSV file is missing one or more headers")

            duplicates = sorted({header for header in headers if headers.count(header) > 1})
            if duplicates:
                raise CSVSchemaError(
                    f"CSV file contains duplicate headers: {', '.join(duplicates)}"
                )

            inferred_types = [None] * len(headers)
            sample_values = [[] for _ in headers]
            row_count = 0

            for row_number, row in enumerate(reader, start=2):
                if not row:
                    continue

                if len(row) != len(headers):
                    raise CSVSchemaError(
                        f"Malformed CSV row {row_number}: expected {len(headers)} "
                        f"columns, found {len(row)}"
                    )

                row_count += 1

                for index, value in enumerate(row):
                    inferred_types[index] = _merge_types(
                        inferred_types[index],
                        _infer_value_type(value),
                    )

                    if value.strip() and len(sample_values[index]) < sample_size:
                        sample_values[index].append(value)

    except UnicodeDecodeError as exc:
        raise CSVSchemaError("CSV file must be UTF-8 encoded") from exc
    except csv.Error as exc:
        raise CSVSchemaError(f"Malformed CSV file: {exc}") from exc
    except OSError as exc:
        raise CSVSchemaError(f"Unable to read CSV file: {exc}") from exc

    return {
        "original_filename": filename,
        "dataset_name": normalize_dataset_name(filename),
        "columns": [
            {
                "name": header,
                "type": inferred_types[index] or "string",
                "sample_values": sample_values[index],
            }
            for index, header in enumerate(headers)
        ],
        "row_count": row_count,
    }
