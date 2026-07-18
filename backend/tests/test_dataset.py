import json
import sqlite3

import pytest

from datasets import dataset_service
from datasets.schema_extractor import CSVSchemaError, extract_csv_schema


def write_csv(tmp_path, content, filename="Arbitrary Measurements.csv"):
    csv_path = tmp_path / filename
    csv_path.write_text(content, encoding="utf-8", newline="")
    return csv_path


def create_dataset_database(database_path):
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE datasets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                schema_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def patch_dataset_service(monkeypatch, database_path, destination_folder):
    monkeypatch.setattr(
        dataset_service,
        "get_project_by_id",
        lambda project_id, user_id: {
            "id": project_id,
            "user_id": user_id,
            "original_datasets_path": str(destination_folder),
        },
    )

    def get_test_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(dataset_service, "get_connection", get_test_connection)


def test_extracts_ordered_schema_and_infers_types(tmp_path):
    csv_path = write_csv(
        tmp_path,
        "Specimen Code,Yield %,Approved?,Operator Note,Empty Field\n"
        "101,12.5,true,alpha,\n"
        "102,14,NO,beta,\n",
    )

    schema = extract_csv_schema(csv_path)

    assert schema == {
        "original_filename": "Arbitrary Measurements.csv",
        "dataset_name": "arbitrary_measurements",
        "columns": [
            {
                "name": "Specimen Code",
                "type": "integer",
                "sample_values": ["101", "102"],
            },
            {
                "name": "Yield %",
                "type": "number",
                "sample_values": ["12.5", "14"],
            },
            {
                "name": "Approved?",
                "type": "boolean",
                "sample_values": ["true", "NO"],
            },
            {
                "name": "Operator Note",
                "type": "string",
                "sample_values": ["alpha", "beta"],
            },
            {
                "name": "Empty Field",
                "type": "string",
                "sample_values": [],
            },
        ],
        "row_count": 2,
    }


def test_limits_sample_values_but_counts_every_row(tmp_path):
    csv_path = write_csv(
        tmp_path,
        "Unusual Reading\n1\n2\n3\n4\n",
        filename="readings.csv",
    )

    schema = extract_csv_schema(csv_path, sample_size=2)

    assert schema["row_count"] == 4
    assert schema["columns"][0]["sample_values"] == ["1", "2"]


@pytest.mark.parametrize(
    ("filename", "content", "error_pattern"),
    [
        ("measurements.txt", "A,B\n1,2\n", "Only CSV files"),
        ("empty.csv", "", "empty"),
        ("missing.csv", ",Reading\n1,2\n", "missing one or more headers"),
        ("duplicate.csv", "Reading,Reading\n1,2\n", "duplicate headers"),
        ("uneven.csv", "A,B\n1,2,3\n", "Malformed CSV row 2"),
        ("quotes.csv", 'A,B\n"unterminated,2\n', "Malformed CSV file"),
    ],
)
def test_rejects_invalid_csv_files(tmp_path, filename, content, error_pattern):
    csv_path = write_csv(tmp_path, content, filename=filename)

    with pytest.raises(CSVSchemaError, match=error_pattern):
        extract_csv_schema(csv_path)


def test_register_dataset_stores_schema_and_rejects_second_upload(
    tmp_path,
    monkeypatch,
):
    database_path = tmp_path / "datasets.db"
    destination_folder = tmp_path / "stored_datasets"

    create_dataset_database(database_path)
    patch_dataset_service(
        monkeypatch,
        database_path,
        destination_folder,
    )

    first_csv = write_csv(
        tmp_path,
        "Batch Label,Measured Response\nA-1,3.25\nA-2,4.5\n",
        filename="Novel Batch Data.csv",
    )
    second_csv = write_csv(
        tmp_path,
        "Different Property\n99\n",
        filename="Second Data.csv",
    )

    created = dataset_service.register_dataset(7, 11, str(first_csv))
    rejected = dataset_service.register_dataset(7, 11, str(second_csv))

    assert created["success"] is True
    assert created["dataset"]["schema_json"]["dataset_name"] == "novel_batch_data"
    assert rejected == {
        "success": False,
        "error": "This project already has a dataset. Only one dataset is supported.",
    }

    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            "SELECT schema_json FROM datasets WHERE project_id = ?",
            (7,),
        ).fetchall()

    assert len(rows) == 1
    stored_schema = json.loads(rows[0][0])
    assert stored_schema == created["dataset"]["schema_json"]
    assert stored_schema["columns"] == [
        {
            "name": "Batch Label",
            "type": "string",
            "sample_values": ["A-1", "A-2"],
        },
        {
            "name": "Measured Response",
            "type": "number",
            "sample_values": ["3.25", "4.5"],
        },
    ]


def test_loads_project_single_dataset_with_parsed_schema(tmp_path, monkeypatch):
    database_path = tmp_path / "single.db"
    destination_folder = tmp_path / "stored"
    create_dataset_database(database_path)
    patch_dataset_service(monkeypatch, database_path, destination_folder)

    csv_path = write_csv(
        tmp_path,
        "External Key,Response_Value\nA,2.5\nB,7.25\n",
        filename="Experiment Results.csv",
    )
    created = dataset_service.register_dataset(21, 34, str(csv_path))

    loaded = dataset_service.get_single_dataset_by_project(21, 34)

    assert created["success"] is True
    assert loaded["success"] is True
    assert loaded["dataset"]["id"] == created["dataset"]["id"]
    assert loaded["dataset"]["schema_json"]["dataset_name"] == "experiment_results"
    assert [
        column["name"]
        for column in loaded["dataset"]["schema_json"]["columns"]
    ] == ["External Key", "Response_Value"]


@pytest.mark.parametrize(
    ("stored_schemas", "expected_error"),
    [
        ([], "No uploaded dataset found for this project"),
        (
            [
                {"dataset_name": "one", "columns": [{"name": "A"}]},
                {"dataset_name": "two", "columns": [{"name": "B"}]},
            ],
            "More than one dataset exists for this project; exactly one is required",
        ),
        ([None], "Dataset schema_json is missing"),
        (["{not-json"], "Dataset schema_json is malformed"),
        ([{"dataset_name": "empty", "columns": []}], "Dataset schema has no columns"),
        (
            [{"dataset_name": "incomplete", "columns": [{"name": "A"}]}],
            "Dataset schema_json is malformed",
        ),
    ],
)
def test_single_dataset_loader_returns_clear_schema_errors(
    tmp_path,
    monkeypatch,
    stored_schemas,
    expected_error,
):
    database_path = tmp_path / "invalid.db"
    destination_folder = tmp_path / "stored"
    create_dataset_database(database_path)
    patch_dataset_service(monkeypatch, database_path, destination_folder)

    with sqlite3.connect(database_path) as connection:
        for index, schema in enumerate(stored_schemas):
            if isinstance(schema, dict):
                raw_schema = json.dumps(schema)
            else:
                raw_schema = schema
            connection.execute(
                """
                INSERT INTO datasets (project_id, name, file_path, schema_json)
                VALUES (?, ?, ?, ?)
                """,
                (55, f"dataset_{index}.csv", f"file_{index}.csv", raw_schema),
            )

    loaded = dataset_service.get_single_dataset_by_project(55, 89)

    assert loaded == {
        "success": False,
        "error": expected_error,
    }
