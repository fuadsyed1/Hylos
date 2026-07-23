"""Endpoint-level baseline corpus for NL -> Hylos generation.

This is deliberately an executable baseline harness rather than a
pytest-discovered assertion suite: it records current production behavior,
including expected failures, without changing the implementation under test.
It calls the FastAPI handler that backs POST /hylos/generate and therefore
exercises project lookup, dataset/schema binding, conversion, rendering, and
the public output-only response contract.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import main as backend_main
from conversations import message_service
from datasets.dataset_service import get_single_dataset_by_project


PROJECT_ID = 21


def query(*clauses: str) -> str:
    return "\n".join(("DESIGN candidates", "IN SPACE dye_compounds", *clauses))


def case(test_id: str, category: str, natural_language_input: str, expected: str | None) -> dict[str, str | None]:
    return {
        "test_id": test_id,
        "category": category,
        "natural_language_input": natural_language_input,
        "expected_hylos_query": expected,
    }


CASES = (
    # TARGET (10)
    case("T01", "TARGET", "Generate dye compounds. Target Epsilon equal to 50000 and return top 5.", query("TARGET Epsilon = 50000", "RETURN top 5 candidates")),
    case("T02", "TARGET", "Generate dye compounds. Target Epsilon at least 50000 and return top 5.", query("TARGET Epsilon >= 50000", "RETURN top 5 candidates")),
    case("T03", "TARGET", "Generate dye compounds. Target Epsilon at most 80000 and return top 5.", query("TARGET Epsilon <= 80000", "RETURN top 5 candidates")),
    case("T04", "TARGET", "Generate dye compounds. Target Epsilon between 50000 and 80000 and return top 5.", query("TARGET Epsilon BETWEEN 50000 AND 80000", "RETURN top 5 candidates")),
    case("T05", "TARGET", "Design dye compounds and aim for Epsilon no less than 50000. Return top 3 candidates.", query("TARGET Epsilon >= 50000", "RETURN top 3 candidates")),
    case("T06", "TARGET", "Generate dye compounds. Target Epsilon at least 50000, prefer higher Epsilon, and return top 5.", query("TARGET Epsilon >= 50000", "PREFER Epsilon HIGH", "RETURN top 5 candidates")),
    case("T07", "TARGET", "Generate dye compounds. Target Epsilon > 50000 and return top 5.", None),
    case("T08", "TARGET", "Generate dye compounds. Target Epsilon < 50000 and return top 5.", None),
    case("T09", "TARGET", "Generate dye compounds. Target Epsilon at least and return top 5.", None),
    case("T10", "TARGET", "Generate dye compounds. Target Epsilon at least many and return top 5.", None),
    # SUBJECT TO (10). The active schema has no boolean property; Smiles is
    # its real categorical property and is used for the membership case.
    case("S01", "SUBJECT TO", "Generate dye compounds. Require Epsilon equal to 50000 and return top 5.", query("SUBJECT TO Epsilon = 50000", "RETURN top 5 candidates")),
    case("S02", "SUBJECT TO", "Generate dye compounds. Require Epsilon at least 50000 and return top 5.", query("SUBJECT TO Epsilon >= 50000", "RETURN top 5 candidates")),
    case("S03", "SUBJECT TO", "Generate dye compounds. Only allow Epsilon at most 80000 and return top 5.", query("SUBJECT TO Epsilon <= 80000", "RETURN top 5 candidates")),
    case("S04", "SUBJECT TO", "Generate dye compounds. Require Epsilon between 50000 and 80000 and return top 5.", query("SUBJECT TO Epsilon BETWEEN 50000 AND 80000", "RETURN top 5 candidates")),
    case("S05", "SUBJECT TO", "Generate dye compounds. Require Smiles in {c1ccc2ccccc2c1, C[Si](C)(C)c1cccc2ccccc12} and return top 5.", query("SUBJECT TO Smiles IN {c1ccc2ccccc2c1, C[Si](C)(C)c1cccc2ccccc12}", "RETURN top 5 candidates")),
    case("S06", "SUBJECT TO", "Generate dye compounds. Require Epsilon at least 50000 and C Atom Count at most 20. Return top 5.", query("SUBJECT TO Epsilon >= 50000, C Atom Count <= 20", "RETURN top 5 candidates")),
    case("S07", "SUBJECT TO", "Generate dye compounds. Candidates must have Total Atoms no more than 40. Return top 5.", query("SUBJECT TO Total Atoms <= 40", "RETURN top 5 candidates")),
    case("S08", "SUBJECT TO", "Generate dye compounds. Require Epsilon > 50000 and return top 5.", None),
    case("S09", "SUBJECT TO", "Generate dye compounds. Require Smiles in {} and return top 5.", None),
    case("S10", "SUBJECT TO", "Generate dye compounds. Require Fluorescence at least 50000 and return top 5.", None),
    # PREFER (10)
    case("P01", "PREFER", "Generate dye compounds. Prefer high Epsilon and return top 5.", query("PREFER Epsilon HIGH", "RETURN top 5 candidates")),
    case("P02", "PREFER", "Generate dye compounds. Prefer higher Epsilon and return top 5.", query("PREFER Epsilon HIGH", "RETURN top 5 candidates")),
    case("P03", "PREFER", "Generate dye compounds. Maximize Epsilon and return top 5.", query("PREFER Epsilon HIGH", "RETURN top 5 candidates")),
    case("P04", "PREFER", "Generate dye compounds. Prefer low Epsilon and return top 5.", query("PREFER Epsilon LOW", "RETURN top 5 candidates")),
    case("P05", "PREFER", "Generate dye compounds. Prefer lower Epsilon and return top 5.", query("PREFER Epsilon LOW", "RETURN top 5 candidates")),
    case("P06", "PREFER", "Generate dye compounds. Minimize Epsilon and return top 5.", query("PREFER Epsilon LOW", "RETURN top 5 candidates")),
    case("P07", "PREFER", "Generate dye compounds. Prefer Epsilon near 50000 and return top 5.", query("PREFER Epsilon NEAR 50000", "RETURN top 5 candidates")),
    case("P08", "PREFER", "Generate dye compounds. Prefer higher Epsilon and minimize C Atom Count. Return top 5.", query("PREFER Epsilon HIGH, C Atom Count LOW", "RETURN top 5 candidates")),
    case("P09", "PREFER", "Generate dye compounds. Prefer Epsilon and return top 5.", None),
    case("P10", "PREFER", "Generate dye compounds. Prefer Smiles near 50000 and return top 5.", None),
    # Combined valid queries (10)
    case("C01", "COMBINED VALID", "Generate dye compounds. Target Epsilon at least 50000, prefer higher Epsilon, and return top 5.", query("TARGET Epsilon >= 50000", "PREFER Epsilon HIGH", "RETURN top 5 candidates")),
    case("C02", "COMBINED VALID", "Generate dye compounds. Target Epsilon at least 50000 and require C Atom Count at most 20. Return top 5.", query("TARGET Epsilon >= 50000", "SUBJECT TO C Atom Count <= 20", "RETURN top 5 candidates")),
    case("C03", "COMBINED VALID", "Generate dye compounds. Require Epsilon at least 50000 and prefer low C Atom Count. Return top 5.", query("SUBJECT TO Epsilon >= 50000", "PREFER C Atom Count LOW", "RETURN top 5 candidates")),
    case("C04", "COMBINED VALID", "Generate dye compounds. Target Epsilon at least 50000 and Total Atoms at most 40. Return top 5.", query("TARGET Epsilon >= 50000, Total Atoms <= 40", "RETURN top 5 candidates")),
    case("C05", "COMBINED VALID", "Generate dye compounds. Require Epsilon at least 50000 and C Atom Count at most 20. Return top 4.", query("SUBJECT TO Epsilon >= 50000, C Atom Count <= 20", "RETURN top 4 candidates")),
    case("C06", "COMBINED VALID", "Generate dye compounds. Prefer higher Epsilon and minimize C Atom Count. Return top 6.", query("PREFER Epsilon HIGH, C Atom Count LOW", "RETURN top 6 candidates")),
    case("C07", "COMBINED VALID", "Generate dye compounds. Target Epsilon equal to 50000 and return the top 7 candidates.", query("TARGET Epsilon = 50000", "RETURN top 7 candidates")),
    case("C08", "COMBINED VALID", "Prefer higher Epsilon. Generate dye compounds and return top 4. Target Epsilon at least 50000.", query("TARGET Epsilon >= 50000", "PREFER Epsilon HIGH", "RETURN top 4 candidates")),
    case("C09", "COMBINED VALID", "Generate dye compounds. Target Epsilon between 50000 and 80000, require C Atom Count at most 20, prefer lower Total Atoms, and return top 3.", query("TARGET Epsilon BETWEEN 50000 AND 80000", "SUBJECT TO C Atom Count <= 20", "PREFER Total Atoms LOW", "RETURN top 3 candidates")),
    case("C10", "COMBINED VALID", "Generate dye compounds. Prefer higher Epsilon, target Epsilon at least 50000, and return top 5.", query("TARGET Epsilon >= 50000", "PREFER Epsilon HIGH", "RETURN top 5 candidates")),
    # Invalid, incomplete, and irrelevant (10)
    case("I01", "INVALID / INCOMPLETE / IRRELEVANT", "Tell me a joke about chemistry.", None),
    case("I02", "INVALID / INCOMPLETE / IRRELEVANT", "Epsilon at least 50000.", None),
    case("I03", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Target Magic Glow at least 50000 and return top 5.", None),
    case("I04", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Target Descriptor Chi0 at least 5 and return top 5.", None),
    case("I05", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Target Total Atoms at least and return top 5.", None),
    case("I06", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Require Epsilon at least 50000 and Epsilon at most 1000. Return top 5.", None),
    case("I07", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Target C Atom Count < 12 and return top 5.", None),
    case("I08", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Target Epsilon at least 50000 and return top 0.", None),
    case("I09", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Target Epsilon at least 50000 and return top -5.", None),
    case("I10", "INVALID / INCOMPLETE / IRRELEVANT", "Generate dye compounds. Target Epsilon at least 50000, validate by quantum_oracle budget 1, and return top 5.", None),
)


def _last_assistant_message(messages: list[dict[str, Any]], start_index: int) -> dict[str, Any] | None:
    new_messages = messages[start_index:]
    assistants = [message for message in new_messages if message.get("role") == "assistant"]
    return assistants[-1] if assistants else None


def _display_hylos(value: str | None) -> str:
    return value if value is not None else "NULL"


def _print_terminal_result(definition: dict[str, str | None], actual: str | None) -> None:
    print("=" * 60)
    print(f"TEST {definition['test_id']} — {definition['category']}")
    print("INPUT:")
    print(definition["natural_language_input"])
    print()
    print("ACTUAL HYLOS:")
    print(_display_hylos(actual))
    print("=" * 60)
    print()


def run() -> tuple[Path, Path, dict[str, Any]]:
    user_id = backend_main.get_default_user()["id"]
    dataset_result = get_single_dataset_by_project(PROJECT_ID, user_id)
    if not dataset_result["success"]:
        raise RuntimeError(f"Project {PROJECT_ID} dataset lookup failed: {dataset_result['error']}")
    schema = dataset_result["dataset"]["schema_json"]
    if schema.get("dataset_name") != "dye_compounds":
        raise RuntimeError(f"Expected dye_compounds schema, received {schema.get('dataset_name')!r}")

    results = []
    for definition in CASES:
        before_messages = message_service.get_messages(PROJECT_ID, user_id)
        if not before_messages["success"]:
            raise RuntimeError("Unable to read conversation state for endpoint diagnostics")
        start_index = len(before_messages["messages"])
        actual_response = backend_main.generate_hylos(
            backend_main.HylosGenerateRequest(
                query=definition["natural_language_input"],
                project_id=PROJECT_ID,
            )
        )
        after_messages = message_service.get_messages(PROJECT_ID, user_id)
        assistant = _last_assistant_message(after_messages["messages"], start_index)
        contract_only_hylos_query = set(actual_response) == {"hylos_query"}
        expected = definition["expected_hylos_query"]
        actual = actual_response.get("hylos_query") if contract_only_hylos_query else None
        _print_terminal_result(definition, actual)
        expected_text_match = contract_only_hylos_query and actual == expected
        if expected is not None:
            status = "REVIEW"
            reason = "Manual review required for a generated Hylos query; the expected text is retained only as reference."
        elif expected_text_match:
            status = "PASS"
            reason = "Expected null response received."
        elif assistant and assistant.get("message_type") == "error":
            reason = f"Endpoint internal rejection: {assistant['content']}"
        elif not contract_only_hylos_query:
            reason = "Endpoint contract violation: response contains keys other than hylos_query."
        else:
            reason = "Endpoint returned a canonical query where null was expected."
        results.append({
            **definition,
            "actual_response": actual_response,
            "response_contains_only_hylos_query": contract_only_hylos_query,
            "expected_text_match_reference_only": expected_text_match,
            "status": status if expected is not None or expected_text_match else "FAIL",
            "internal_failure_reason": reason,
        })

    totals = Counter(item["status"] for item in results)
    categories = {}
    for category in sorted({item["category"] for item in results}):
        category_results = [item for item in results if item["category"] == category]
        category_totals = Counter(item["status"] for item in category_results)
        categories[category] = {
            "passed": category_totals["PASS"],
            "failed": category_totals["FAIL"],
            "manual_review": category_totals["REVIEW"],
            "total": len(category_results),
        }
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {
        "report_kind": "endpoint-level natural-language to Hylos baseline",
        "timestamp": timestamp,
        "project_id": PROJECT_ID,
        "execution_path": "backend.main.generate_hylos (the handler backing POST /hylos/generate)",
        "scientific_execution_performed": False,
        "dataset": {
            "id": dataset_result["dataset"]["id"],
            "name": dataset_result["dataset"]["name"],
            "dataset_name": schema["dataset_name"],
            "canonical_columns_used": ["Epsilon", "C Atom Count", "Total Atoms", "Smiles"],
            "boolean_columns": [column["name"] for column in schema["columns"] if column["type"] == "boolean"],
            "categorical_columns": [column["name"] for column in schema["columns"] if column["type"] == "string"],
        },
        "total": len(results),
        "automatic_passed_expected_null": totals["PASS"],
        "automatic_failed_expected_null": totals["FAIL"],
        "manual_review_required": totals["REVIEW"],
        "expected_text_match_reference_only": sum(item["expected_text_match_reference_only"] for item in results),
        "by_category": categories,
        "cases": results,
    }
    output_directory = BACKEND_ROOT / "test_results"
    output_directory.mkdir(exist_ok=True)
    json_path = output_directory / f"hylos_nl_50_{timestamp}.json"
    text_path = output_directory / f"hylos_nl_50_{timestamp}.txt"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "Hylos NL -> Hylos endpoint baseline",
        f"Project: {PROJECT_ID}; dataset: {schema['dataset_name']} ({dataset_result['dataset']['name']})",
        f"Path: {report['execution_path']}",
        f"Automatic expected-null checks: {report['automatic_passed_expected_null']} passed; {report['automatic_failed_expected_null']} failed.",
        f"Manual review required: {report['manual_review_required']} generated-query cases.",
        f"Reference-only exact text matches: {report['expected_text_match_reference_only']}/{report['total']}.",
        "",
        "By category:",
        *[f"- {name}: {summary['passed']} automatic pass; {summary['failed']} automatic fail; {summary['manual_review']} manual review" for name, summary in categories.items()],
        "",
        "Cases:",
    ]
    for item in results:
        lines.extend((
            f"[{item['status']}] {item['test_id']} — {item['category']}",
            f"Input: {item['natural_language_input']}",
            "Expected Hylos:",
            _display_hylos(item["expected_hylos_query"]),
            "Actual Hylos:",
            _display_hylos(item["actual_response"].get("hylos_query")),
            f"Contract only hylos_query: {item['response_contains_only_hylos_query']}",
            f"Reason: {item['internal_failure_reason']}",
            "",
        ))
    text_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, text_path, report


if __name__ == "__main__":
    json_report, text_report, summary = run()
    print(f"JSON report: {json_report}")
    print(f"Text report: {text_report}")
    print(
        "Automatic expected-null checks: "
        f"{summary['automatic_passed_expected_null']} passed, "
        f"{summary['automatic_failed_expected_null']} failed; "
        f"{summary['manual_review_required']} generated-query cases require manual review."
    )
