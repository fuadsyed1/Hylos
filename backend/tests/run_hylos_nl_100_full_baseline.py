"""Manual-review, endpoint-level NL -> Hylos corpus for project 21.

The runner deliberately invokes ``backend.main.generate_hylos`` (the handler
backing POST /hylos/generate) rather than calling conversion helpers.  Parser
helpers are used only to validate *expected* corpus fixtures before execution.
"""
from __future__ import annotations

import csv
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
from syntax.hylos_language import assert_round_trip, catalog_from_schema, parse_query


PROJECT_ID = 21
SEPARATOR = "=" * 70


def expected(*, knowledge=(), targets=(), constraints=(), preferences=(), validators=(), validation_budget=None, explanation=(), count=10) -> str:
    lines = ["DESIGN candidates", "IN SPACE dye_compounds"]
    if knowledge:
        lines.append(f"USING KNOWLEDGE {', '.join(knowledge)}")
    if targets:
        lines.append(f"TARGET {', '.join(targets)}")
    if constraints:
        lines.append(f"SUBJECT TO {', '.join(constraints)}")
    if preferences:
        lines.append(f"PREFER {', '.join(preferences)}")
    if validators:
        lines.append(f"VALIDATE BY {', '.join(validators)} budget {validation_budget}")
    explain = f" EXPLAIN {', '.join(explanation)}" if explanation else ""
    lines.append(f"RETURN top {count} candidates{explain}")
    return "\n".join(lines)


def make_case(test_id: str, category: str, clause_label: str, text: str, expected_query: str | None, *, failure_layer: str | None = None) -> dict[str, Any]:
    return {
        "test_id": test_id,
        "category": category,
        "clause_count_label": clause_label,
        "natural_language_input": text,
        "expected_hylos_query": expected_query,
        "intended_valid": expected_query is not None,
        "likely_failure_layer": failure_layer,
    }


def build_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    target_forms = (
        ("Target Epsilon at least {value}", "Epsilon >= {value}"),
        ("Aim for Epsilon no less than {value}", "Epsilon >= {value}"),
        ("Design for Epsilon at most {value}", "Epsilon <= {value}"),
        ("Seek Epsilon equal to {value}", "Epsilon = {value}"),
        ("Set the desired Epsilon between {value} and {upper}", "Epsilon BETWEEN {value} AND {upper}"),
    )
    hard_forms = (
        ("Require C Atom Count at most {limit}", "C Atom Count <= {limit}"),
        ("Candidates must have Total Atoms no more than {limit}", "Total Atoms <= {limit}"),
        ("Only allow C Atom Count at most {limit}", "C Atom Count <= {limit}"),
        ("Constrain Total Atoms to at most {limit}", "Total Atoms <= {limit}"),
        ("Subject to C Atom Count no more than {limit}", "C Atom Count <= {limit}"),
    )
    preference_forms = (
        ("Prefer higher Epsilon", "Epsilon HIGH"),
        ("Favor low C Atom Count", "C Atom Count LOW"),
        ("Maximize Epsilon", "Epsilon HIGH"),
        ("Minimize Total Atoms", "Total Atoms LOW"),
        ("Prefer Total Atoms near {near}", "Total Atoms NEAR {near}"),
    )
    order_forms = (
        "Generate dye compounds. {target}. {hard}. {preference}. Return top {count} candidates.",
        "For dye compounds, {preference}; {target}; then {hard}. Please return the top {count} candidates.",
        "Return top {count} candidates from dye compounds. {hard}. {target}. {preference}.",
        "I am designing dye compounds: {target}, while candidates must satisfy this request: {hard}; also, {preference}. Return top {count}.",
        "{hard}. {preference}. Generate dye compounds and {target}. Return the top {count}.",
    )
    for index in range(50):
        value = 40000 + index * 1000
        upper = value + 25000
        limit = 20 + (index % 5) * 5
        near = 30 + (index % 5) * 2
        target_text, target_expected = target_forms[index % len(target_forms)]
        hard_text, hard_expected = hard_forms[index % len(hard_forms)]
        preference_text, preference_expected = preference_forms[index % len(preference_forms)]
        text = order_forms[index % len(order_forms)].format(
            target=target_text.format(value=value, upper=upper),
            hard=hard_text.format(limit=limit),
            preference=preference_text.format(near=near),
            count=(index % 9) + 2,
        )
        cases.append(make_case(
            f"F{index + 1:03d}", "FULL VALID", "6 CLAUSES (CATALOG-LIMITED)", text,
            expected(targets=(target_expected.format(value=value, upper=upper),), constraints=(hard_expected.format(limit=limit),), preferences=(preference_expected.format(near=near),), count=(index % 9) + 2),
        ))

    medium_definitions = (
        ("Generate dye compounds. Target Epsilon at least 50000 and Total Atoms at most 45. Return top 4.", expected(targets=("Epsilon >= 50000", "Total Atoms <= 45"), count=4)),
        ("Require Epsilon at least 50000 and C Atom Count at most 20; prefer lower Total Atoms. Generate dye compounds and return top 5.", expected(constraints=("Epsilon >= 50000", "C Atom Count <= 20"), preferences=("Total Atoms LOW",), count=5)),
        ("Generate dye compounds. Target Epsilon between 50000 and 80000. Prefer higher Epsilon and minimize C Atom Count. Return top 3.", expected(targets=("Epsilon BETWEEN 50000 AND 80000",), preferences=("Epsilon HIGH", "C Atom Count LOW"), count=3)),
        ("For dye compounds, require Smiles in {c1ccc2ccccc2c1, C[Si](C)(C)c1cccc2ccccc12}, target Epsilon at least 50000, and return top 2.", expected(targets=("Epsilon >= 50000",), constraints=("Smiles IN {c1ccc2ccccc2c1, C[Si](C)(C)c1cccc2ccccc12}",), count=2)),
        ("Prefer Total Atoms near 35, require Total Atoms at most 45, and target Epsilon equal to 50000 for dye compounds. Return top 6.", expected(targets=("Epsilon = 50000",), constraints=("Total Atoms <= 45",), preferences=("Total Atoms NEAR 35",), count=6)),
        ("Generate dye compounds; aim for Epsilon no less than 60000, require C Atom Count at most 25, and favor low C Atom Count. Return top 7.", expected(targets=("Epsilon >= 60000",), constraints=("C Atom Count <= 25",), preferences=("C Atom Count LOW",), count=7)),
        ("Target Total Atoms at most 40 and Epsilon at least 55000. Candidates must have C Atom Count no more than 20. Return top 5 dye compounds.", expected(targets=("Total Atoms <= 40", "Epsilon >= 55000"), constraints=("C Atom Count <= 20",), count=5)),
        ("Generate dye compounds. Require Epsilon BETWEEN 50000 and 80000, then prefer high Epsilon. Return top 4.", expected(constraints=("Epsilon BETWEEN 50000 AND 80000",), preferences=("Epsilon HIGH",), count=4)),
        ("Design dye compounds with Epsilon at most 90000 as a target; only allow Total Atoms at most 45; minimize Total Atoms; return top 8.", expected(targets=("Epsilon <= 90000",), constraints=("Total Atoms <= 45",), preferences=("Total Atoms LOW",), count=8)),
        ("Return the top 3 candidates. Generate dye compounds, seek Epsilon equal to 60000, and require C Atom Count at most 18.", expected(targets=("Epsilon = 60000",), constraints=("C Atom Count <= 18",), count=3)),
        ("Generate dye compounds. Prefer Epsilon near 65000. Target Epsilon between 50000 and 80000. Require Total Atoms at most 40. Return top 5.", expected(targets=("Epsilon BETWEEN 50000 AND 80000",), constraints=("Total Atoms <= 40",), preferences=("Epsilon NEAR 65000",), count=5)),
        ("Candidates must have C Atom Count at most 22 and Total Atoms at most 42. Generate dye compounds and prefer higher Epsilon. Return top 4.", expected(constraints=("C Atom Count <= 22", "Total Atoms <= 42"), preferences=("Epsilon HIGH",), count=4)),
        ("Generate dye compounds. Design for Epsilon at least 70000, target Total Atoms at most 38, and prefer lower C Atom Count. Return top 2.", expected(targets=("Epsilon >= 70000", "Total Atoms <= 38"), preferences=("C Atom Count LOW",), count=2)),
        ("For dye compounds, subject to Epsilon at least 50000; target C Atom Count at most 20; favor low Total Atoms. Return top 6.", expected(targets=("C Atom Count <= 20",), constraints=("Epsilon >= 50000",), preferences=("Total Atoms LOW",), count=6)),
        ("Generate dye compounds, target Epsilon at least 51000, and require Smiles in {c1ccc2ccccc2c1}. Return top 5.", expected(targets=("Epsilon >= 51000",), constraints=("Smiles IN {c1ccc2ccccc2c1}",), count=5)),
        ("Minimize C Atom Count. Require C Atom Count at most 24. Aim for Epsilon at least 62000 in generated dye compounds. Return top 3.", expected(targets=("Epsilon >= 62000",), constraints=("C Atom Count <= 24",), preferences=("C Atom Count LOW",), count=3)),
        ("Generate dye compounds. Target Epsilon BETWEEN 45000 and 85000 and require Epsilon at most 80000. Return top 5.", expected(targets=("Epsilon BETWEEN 45000 AND 85000",), constraints=("Epsilon <= 80000",), count=5)),
        ("Prefer higher Epsilon and lower Total Atoms. Generate dye compounds with target Epsilon at least 50000. Return top 9.", expected(targets=("Epsilon >= 50000",), preferences=("Epsilon HIGH", "Total Atoms LOW"), count=9)),
        ("Generate dye compounds. Require Total Atoms between 20 and 45, target Epsilon at least 58000, and return top 4.", expected(targets=("Epsilon >= 58000",), constraints=("Total Atoms BETWEEN 20 AND 45",), count=4)),
        ("The study should generate dye compounds, seek Epsilon equal to 55000, require C Atom Count no more than 19, and prefer Epsilon near 55000. Return top 2.", expected(targets=("Epsilon = 55000",), constraints=("C Atom Count <= 19",), preferences=("Epsilon NEAR 55000",), count=2)),
    )
    for index, (text, output) in enumerate(medium_definitions, 51):
        cases.append(make_case(f"M{index - 50:03d}", "MEDIUM VALID", "3-5 OPTIONAL CLAUSES (CATALOG-LIMITED)", text, output))

    focused = (
        ("TARGET =", "Generate dye compounds. Target Epsilon equal to 50000 and return top 5.", expected(targets=("Epsilon = 50000",), count=5)),
        ("TARGET >=", "Generate dye compounds. Target Epsilon at least 50000 and return top 5.", expected(targets=("Epsilon >= 50000",), count=5)),
        ("TARGET <=", "Generate dye compounds. Target Epsilon at most 80000 and return top 5.", expected(targets=("Epsilon <= 80000",), count=5)),
        ("TARGET BETWEEN", "Generate dye compounds. Target Epsilon between 50000 and 80000 and return top 5.", expected(targets=("Epsilon BETWEEN 50000 AND 80000",), count=5)),
        ("SUBJECT TO MEMBERSHIP", "Generate dye compounds. Require Smiles in {c1ccc2ccccc2c1, C[Si](C)(C)c1cccc2ccccc12} and return top 5.", expected(constraints=("Smiles IN {c1ccc2ccccc2c1, C[Si](C)(C)c1cccc2ccccc12}",), count=5)),
        ("PREFER HIGH", "Generate dye compounds. Prefer high Epsilon and return top 5.", expected(preferences=("Epsilon HIGH",), count=5)),
        ("PREFER LOW", "Generate dye compounds. Prefer low Epsilon and return top 5.", expected(preferences=("Epsilon LOW",), count=5)),
        ("PREFER NEAR", "Generate dye compounds. Prefer Epsilon near 50000 and return top 5.", expected(preferences=("Epsilon NEAR 50000",), count=5)),
        ("VALIDATE BY BUDGET 0", "Generate dye compounds. Target Epsilon at least 50000, validate by RDKit budget 0, and return top 5.", expected(targets=("Epsilon >= 50000",), validators=("RDKit",), validation_budget=0, count=5)),
        ("RETURN EXPLAIN", "Generate dye compounds. Target Epsilon at least 50000, explain motif_contributions, and return top 5.", expected(targets=("Epsilon >= 50000",), explanation=("motif_contributions",), count=5)),
    )
    for index, (label, text, output) in enumerate(focused, 1):
        cases.append(make_case(f"K{index:03d}", "FOCUSED", label, text, output, failure_layer="resource binding" if output is None else None))

    invalid = (
        ("Tell me a joke about dye molecules.", "intent classification"),
        ("Epsilon at least 50000.", "intent classification"),
        ("Generate dye compounds. Target Magic Glow at least 50000 and return top 5.", "schema binding"),
        ("Generate candidates in the imaginary quantum_dye space and return top 5.", "schema binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, using knowledge imaginary_rules, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, learn from imaginary_history, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, avoid imaginary_duplicates, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, if empty intervene on imaginary_family budget 1, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, certify imaginary_certificate, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, validate by imaginary_validator budget 1, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, correct by imaginary_policy, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, explain imaginary_field, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon > 50000 and return top 5.", "expression extraction"),
        ("Generate dye compounds. Prefer Epsilon and return top 5.", "intent classification"),
        ("Generate dye compounds. Require Smiles in {c1ccc2ccccc2c1,} and return top 5.", "expression extraction"),
        ("Generate dye compounds. Require Epsilon at least 50000 and Epsilon at most 1000. Return top 5.", "semantic validation"),
        ("Generate dye compounds. Target Epsilon at least 50000, validate by RDKit budget -1, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000, if empty intervene on latent_space budget -1, and return top 5.", "resource binding"),
        ("Generate dye compounds. Target Epsilon at least 50000 and return top 2.5.", "expression extraction"),
        ("DESIGN candidates\nIN SPACE dye_compounds\nTARGET Epsilon >= 50000\nRETURN top 0 candidates", "parser"),
    )
    for index, (text, layer) in enumerate(invalid, 1):
        cases.append(make_case(f"I{index:03d}", "INVALID", "EXPECTED NULL", text, None, failure_layer=layer))
    return cases


CASES = build_cases()


def display(value: str | None) -> str:
    return value if value is not None else "NULL"


def validate_corpus(catalog) -> dict[str, Any]:
    if len(CASES) != 100:
        raise RuntimeError(f"Expected exactly 100 cases, found {len(CASES)}")
    if len({case['test_id'] for case in CASES}) != 100:
        raise RuntimeError("Test IDs are not unique")
    if len({case['natural_language_input'] for case in CASES}) != 100:
        raise RuntimeError("Natural-language inputs are not unique")
    valid_full = [case for case in CASES if case['category'] == 'FULL VALID']
    for case in CASES:
        if case['category'] == 'INVALID' and case['expected_hylos_query'] is not None:
            raise RuntimeError(f"Invalid case {case['test_id']} has a non-null expected query")
        if case['expected_hylos_query'] is not None:
            parsed = parse_query(case['expected_hylos_query'], catalog)
            if assert_round_trip(parsed, catalog) != case['expected_hylos_query']:
                raise RuntimeError(f"Expected query does not round-trip: {case['test_id']}")
            case['clause_count'] = len(case['expected_hylos_query'].splitlines())
        else:
            case['clause_count'] = 0
    if any(case['clause_count'] < 6 for case in valid_full):
        raise RuntimeError("A full valid case has fewer than six clause kinds")
    return {
        "full_at_least_nine_clause_kinds": sum(case['clause_count'] >= 9 for case in valid_full),
        "complete_all_compatible_clause_queries": 0,
        "catalog_limited_max_valid_clause_kinds": 6,
    }


def last_assistant(messages: list[dict[str, Any]], start: int) -> dict[str, Any] | None:
    candidates = [message for message in messages[start:] if message.get("role") == "assistant"]
    return candidates[-1] if candidates else None


def print_case(case: dict[str, Any]) -> None:
    print(SEPARATOR)
    print(f"TEST {case['test_id']} - {case['category']} - {case['clause_count_label']}")
    print("\nINPUT:")
    print(case['natural_language_input'])
    print("\nEXPECTED HYLOS:")
    print(display(case['expected_hylos_query']))
    print("\nACTUAL HYLOS:")
    print(display(case['actual_hylos_query']))
    print("\nCONTRACT:")
    print("PASS" if case['endpoint_contract_ok'] else "FAIL")
    print("\nREFERENCE MATCH:")
    print("YES" if case['exact_reference_match'] else "NO")
    print("\nSTATUS:")
    print(case['status'])
    print("\nINTERNAL DIAGNOSTIC:")
    print(case['internal_diagnostic'])
    print(SEPARATOR)
    print()


def summary(results: list[dict[str, Any]], catalog_summary: dict[str, Any]) -> dict[str, Any]:
    status_counts = Counter(case['status'] for case in results)
    category_counts = {name: dict(Counter(case['status'] for case in results if case['category'] == name)) for name in sorted({case['category'] for case in results})}
    clause_counts = Counter(case['clause_count'] for case in results if case['intended_valid'])
    official_clause_counts = Counter()
    for case in results:
        if case['expected_hylos_query']:
            for line in case['expected_hylos_query'].splitlines():
                if line.startswith('IN SPACE'):
                    kind = 'IN SPACE'
                elif line.startswith('SUBJECT TO'):
                    kind = 'SUBJECT TO'
                elif line.startswith('IF EMPTY INTERVENE ON'):
                    kind = 'IF EMPTY INTERVENE ON'
                elif line.startswith('VALIDATE BY'):
                    kind = 'VALIDATE BY'
                elif line.startswith('CORRECT BY'):
                    kind = 'CORRECT BY'
                else:
                    kind = line.split(' ', 1)[0]
                official_clause_counts[kind] += 1
    return {
        "total_cases": len(results),
        "intended_valid_cases": sum(case['intended_valid'] for case in results),
        "expected_null_cases": sum(not case['intended_valid'] for case in results),
        "manual_review_count": status_counts['REVIEW'],
        "exact_reference_match_count": sum(case['exact_reference_match'] for case in results),
        "expected_null_pass_count": status_counts['PASS'],
        "expected_null_fail_count": status_counts['FAIL'],
        "endpoint_contract_violations": sum(not case['endpoint_contract_ok'] for case in results),
        "counts_by_category": category_counts,
        "counts_by_clause_count": dict(sorted(clause_counts.items())),
        "counts_by_official_clause": dict(sorted(official_clause_counts.items())),
        **catalog_summary,
    }


def report_text(report: dict[str, Any]) -> str:
    summary_data = report['summary']
    header = [
        "Hylos 100-case endpoint-level NL -> Hylos manual-review baseline",
        f"Project: {PROJECT_ID}; active dataset: dye_compounds",
        f"Total cases: {summary_data['total_cases']}",
        f"Intended-valid: {summary_data['intended_valid_cases']}; expected-null: {summary_data['expected_null_cases']}",
        f"Manual-review cases: {summary_data['manual_review_count']}; reference matches: {summary_data['exact_reference_match_count']}",
        f"Expected-null pass/fail: {summary_data['expected_null_pass_count']}/{summary_data['expected_null_fail_count']}",
        f"Endpoint-contract violations: {summary_data['endpoint_contract_violations']}",
        f"Catalog-limited maximum valid clause kinds: {summary_data['catalog_limited_max_valid_clause_kinds']}",
        f"Full valid cases with >=9 clause kinds: {summary_data['full_at_least_nine_clause_kinds']}",
        f"Complete all-compatible-clause queries: {summary_data['complete_all_compatible_clause_queries']}",
        f"Category counts: {json.dumps(summary_data['counts_by_category'], sort_keys=True)}",
        f"Official clause counts: {json.dumps(summary_data['counts_by_official_clause'], sort_keys=True)}",
        f"Clause-count distribution: {json.dumps(summary_data['counts_by_clause_count'], sort_keys=True)}",
        "Catalog coverage gap: all non-dataset typed-resource registries are empty; resource clauses are represented only by expected-null cases.",
        "",
        "CASES",
    ]
    body = []
    for case in report['cases']:
        body.extend((
            SEPARATOR,
            f"TEST {case['test_id']} - {case['category']} - {case['clause_count_label']}",
            "INPUT:", case['natural_language_input'], "EXPECTED HYLOS:", display(case['expected_hylos_query']),
            "ACTUAL HYLOS:", display(case['actual_hylos_query']),
            f"CONTRACT: {'PASS' if case['endpoint_contract_ok'] else 'FAIL'}",
            f"REFERENCE MATCH: {'YES' if case['exact_reference_match'] else 'NO'}",
            f"STATUS: {case['status']}", f"INTERNAL DIAGNOSTIC: {case['internal_diagnostic']}", "",
        ))
    mismatches = [case for case in report['cases'] if not case['exact_reference_match']]
    mismatch_lines = ["MISMATCHES"]
    for case in mismatches:
        mismatch_lines.extend((SEPARATOR, f"{case['test_id']} ({case['likely_failure_layer'] or 'unknown'})", "INPUT:", case['natural_language_input'], "EXPECTED:", display(case['expected_hylos_query']), "ACTUAL:", display(case['actual_hylos_query']), f"DIAGNOSTIC: {case['internal_diagnostic']}"))
    footer = ["", "SUMMARY (REPEATED)", *header[2:14]]
    return "\n".join(header + body + mismatch_lines + footer) + "\n"


def run() -> tuple[Path, Path, Path, dict[str, Any]]:
    user_id = backend_main.get_default_user()['id']
    dataset_result = get_single_dataset_by_project(PROJECT_ID, user_id)
    if not dataset_result['success']:
        raise RuntimeError(dataset_result['error'])
    schema = dataset_result['dataset']['schema_json']
    catalog = catalog_from_schema(schema)
    catalog_summary = validate_corpus(catalog)
    registry_coverage = {
        'knowledge_sources': catalog.knowledge_sources.entries, 'history_sources': catalog.history_sources.entries,
        'avoidance_items': catalog.avoidance_items.entries, 'descriptor_families': catalog.descriptor_families.entries,
        'certificates': catalog.certificates.entries, 'validators': catalog.validators.entries,
        'correction_policies': catalog.correction_policies.entries, 'explanation_fields': catalog.explanation_fields.entries,
    }
    results = []
    for definition in CASES:
        before = message_service.get_messages(PROJECT_ID, user_id)['messages']
        response = backend_main.generate_hylos(backend_main.HylosGenerateRequest(query=definition['natural_language_input'], project_id=PROJECT_ID))
        assistant = last_assistant(message_service.get_messages(PROJECT_ID, user_id)['messages'], len(before))
        contract_ok = set(response) == {'hylos_query'}
        actual = response.get('hylos_query') if contract_ok else None
        matched = contract_ok and actual == definition['expected_hylos_query']
        if definition['intended_valid']:
            status = 'REVIEW'
            diagnostic = 'Manual review required; exact-reference match is informational only.' if matched else (assistant['content'] if assistant and assistant.get('message_type') == 'error' else 'Generated output differs from reference.')
        else:
            status = 'PASS' if matched else 'FAIL'
            diagnostic = 'Expected null response received.' if matched else (assistant['content'] if assistant and assistant.get('message_type') == 'error' else 'Expected null but endpoint returned Hylos or violated its contract.')
        result = {**definition, 'actual_api_response': response, 'actual_hylos_query': actual, 'endpoint_contract_ok': contract_ok, 'exact_reference_match': matched, 'status': status, 'internal_diagnostic': diagnostic}
        results.append(result)
        print_case(result)
    report = {
        'report_kind': '100-case endpoint-level natural-language to Hylos manual-review baseline',
        'timestamp': datetime.now().strftime('%Y%m%d_%H%M%S'), 'project_id': PROJECT_ID,
        'execution_path': 'backend.main.generate_hylos (handler backing POST /hylos/generate)',
        'scientific_execution_performed': False, 'dataset': {'id': dataset_result['dataset']['id'], 'name': dataset_result['dataset']['name'], 'dataset_name': schema['dataset_name']},
        'typed_resource_catalogs': registry_coverage, 'summary': summary(results, catalog_summary), 'cases': results,
    }
    output_dir = BACKEND_ROOT / 'test_results'
    output_dir.mkdir(exist_ok=True)
    stamp = report['timestamp']
    json_path = output_dir / f'hylos_nl_100_full_{stamp}.json'
    text_path = output_dir / f'hylos_nl_100_full_{stamp}.txt'
    csv_path = output_dir / f'hylos_nl_100_full_{stamp}.csv'
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    text_path.write_text(report_text(report), encoding='utf-8')
    with csv_path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=('test_id', 'category', 'clause_count_label', 'natural_language_input', 'expected_hylos_query', 'actual_hylos_query', 'endpoint_contract_ok', 'exact_reference_match', 'status', 'internal_diagnostic', 'likely_failure_layer'))
        writer.writeheader()
        for case in results:
            writer.writerow({key: case.get(key) for key in writer.fieldnames})
    print(f'JSON report: {json_path}')
    print(f'Text report: {text_path}')
    print(f'CSV report: {csv_path}')
    print(json.dumps(report['summary'], indent=2))
    return json_path, text_path, csv_path, report


if __name__ == '__main__':
    run()
