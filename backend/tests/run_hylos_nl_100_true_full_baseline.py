"""Endpoint-level manual-review corpus for the complete authoritative Hylos surface.

The runner invokes ``backend.main.generate_hylos`` (the POST /hylos/generate
handler).  It temporarily supplies the typed paper/demo catalog to that
handler, but never invokes scientific execution, external services, or CSV
candidate generation.
"""
from __future__ import annotations

import csv
import json
import re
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
PAPER_SCHEMA = {"dataset_name": "paper_demo", "columns": []}


def expected(*, knowledge=(), history=None, targets=(), constraints=(), preferences=(), avoid=(),
             intervention=(), intervention_budget=None, certificates=(), validators=(),
             validation_budget=None, correction=None, explanation=(), count=10) -> str:
    lines = ["DESIGN quantum_dye", "IN SPACE organic_dye_molecules"]
    if knowledge:
        lines.append(f"USING KNOWLEDGE {', '.join(knowledge)}")
    if history:
        lines.append(f"LEARN FROM {history}")
    if targets:
        lines.append(f"TARGET {', '.join(targets)}")
    if constraints:
        lines.append(f"SUBJECT TO {', '.join(constraints)}")
    if preferences:
        lines.append(f"PREFER {', '.join(preferences)}")
    if avoid:
        lines.append(f"AVOID {', '.join(avoid)}")
    if intervention:
        budget = f" budget {intervention_budget}" if intervention_budget is not None else ""
        lines.append(f"IF EMPTY INTERVENE ON {', '.join(intervention)}{budget}")
    if certificates:
        lines.append(f"CERTIFY {', '.join(certificates)}")
    if validators:
        lines.append(f"VALIDATE BY {', '.join(validators)} budget {validation_budget}")
    if correction:
        lines.append(f"CORRECT BY {correction}")
    explain = f" EXPLAIN {', '.join(explanation)}" if explanation else ""
    lines.append(f"RETURN top {count} candidates{explain}")
    return "\n".join(lines)


def make_case(test_id: str, category: str, label: str, text: str, output: str | None,
              layer: str | None = None) -> dict[str, Any]:
    return {
        "test_id": test_id,
        "category": category,
        "clause_count_label": label,
        "natural_language_input": text,
        "expected_hylos_query": output,
        "intended_valid": output is not None,
        "likely_failure_layer": layer,
    }


def clause_kinds(query: str) -> set[str]:
    kinds = set()
    for line in query.splitlines():
        if line.startswith("IN SPACE"):
            kinds.add("IN SPACE")
        elif line.startswith("SUBJECT TO"):
            kinds.add("SUBJECT TO")
        elif line.startswith("IF EMPTY INTERVENE ON"):
            kinds.add("IF EMPTY INTERVENE ON")
        elif line.startswith("VALIDATE BY"):
            kinds.add("VALIDATE BY")
        elif line.startswith("CORRECT BY"):
            kinds.add("CORRECT BY")
        elif line.startswith("RETURN"):
            kinds.add("RETURN EXPLAIN" if " EXPLAIN " in line else "RETURN")
        else:
            kinds.add(line.split(" ", 1)[0])
    return kinds


def full_request(index: int, level: str) -> tuple[str, str]:
    knowledge = ("dye_optics_rules", "chemical_validity_rules") if index % 2 else ("chemical_validity_rules", "dye_optics_rules")
    certificates = ("epsilon_target_fit", "validity", "novelty", "synthesizability") if index % 3 else ("validity", "epsilon_target_fit", "synthesizability")
    validators = (("RDKit", "ASKCOS", "DFT"), ("DFT", "RDKit"), ("ASKCOS", "RDKit", "DFT"))[index % 3]
    target_value = 150000 + (index % 5) * 5000
    targets = ((f"extinction_coefficient >= {target_value}",) if index % 3 else
               (f"extinction_coefficient BETWEEN {target_value} AND {target_value + 30000}",))
    constraints = ("chemical_validity = true", "SCScore <= 3.0") if index % 2 else ("SCScore <= 2.8", "chemical_validity = true")
    preferences = ("aromaticity HIGH", "novelty_to_pubchem HIGH") if index % 2 else ("novelty_to_pubchem HIGH", "aromaticity HIGH")
    common = {
        "knowledge": knowledge, "history": "matflow_dye_corpus", "targets": targets,
        "constraints": constraints, "preferences": preferences, "certificates": certificates,
        "validators": validators, "validation_budget": (0, 20, 100, 250)[index % 4],
        "correction": "closed_loop", "count": (index % 9) + 2,
    }
    if level == "complete":
        common.update({"avoid": ("training_set_duplicates",), "intervention": ("latent_space", "decoder"),
                       "intervention_budget": None if index % 2 else (index % 4) * 10,
                       "explanation": ("motif_contributions",)})
    elif level == "eleven":
        common.update({"explanation": ("motif_contributions",)})
    else:
        common = {key: common[key] for key in ("knowledge", "history", "targets", "constraints", "preferences", "certificates", "validators", "validation_budget", "count")}
        common["explanation"] = ("motif_contributions",)

    output = expected(**common)
    targets_nl = (f"Target extinction_coefficient between {target_value} and {target_value + 30000}." if "BETWEEN" in targets[0]
                  else f"Aim for extinction_coefficient at least {target_value}.")
    constraints_nl = ("Require chemical_validity equal to true and SCScore at most 3.0." if constraints[0].startswith("chemical")
                      else "Require SCScore at most 2.8 and chemical_validity equal to true.")
    preferences_nl = ("Prefer high aromaticity and high novelty_to_pubchem." if preferences[0].startswith("aromaticity")
                      else "Favor high novelty_to_pubchem and high aromaticity.")
    parts = [
        "Design quantum_dye in the organic_dye_molecules space.",
        f"Using knowledge {' and '.join(name.replace('_', ' ') for name in knowledge)}.",
        "Learn from matflow_dye_corpus.", targets_nl, constraints_nl, preferences_nl,
        "Avoid training_set_duplicates." if common.get("avoid") else None,
        (f"If no candidates remain, intervene on latent_space and decoder" +
         (f" budget {common['intervention_budget']}." if common.get("intervention_budget") is not None else ".")) if common.get("intervention") else None,
        f"Certify {', '.join(name.replace('_', ' ') for name in certificates)}.",
        f"Validate by {', '.join(validators)} budget {common['validation_budget']}.",
        "Correct by closed_loop." if common.get("correction") else None,
        f"Return top {common['count']} candidates" + (" and explain motif_contributions." if common.get("explanation") else "."),
    ]
    parts = [part for part in parts if part]
    rotations = (0, 3, 6, 2, 5, 8)
    body = parts[1:]
    rotation = rotations[index % len(rotations)] % len(body)
    text = " ".join([parts[0], *body[rotation:], *body[:rotation]])
    return text, output


def medium_request(index: int) -> tuple[str, str]:
    variants = (
        ("Using knowledge dye_optics_rules and chemical_validity_rules. Learn from matflow_dye_corpus.", dict(knowledge=("dye_optics_rules", "chemical_validity_rules"), history="matflow_dye_corpus")),
        ("If empty, intervene on latent_space and decoder budget 10. Certify validity and novelty.", dict(intervention=("latent_space", "decoder"), intervention_budget=10, certificates=("validity", "novelty"))),
        ("Validate by RDKit and DFT budget 20. Correct by closed_loop.", dict(validators=("RDKit", "DFT"), validation_budget=20, correction="closed_loop")),
        ("Avoid training_set_duplicates.", dict(avoid=("training_set_duplicates",), explanation=("motif_contributions",), count=6)),
        ("Prefer high aromaticity and high novelty_to_pubchem.", dict(targets=("extinction_coefficient >= 160000", "SCScore <= 3.0"), preferences=("aromaticity HIGH", "novelty_to_pubchem HIGH"))),
    )
    text, fields = variants[index % len(variants)]
    fields = {
        **fields,
        "targets": fields.get("targets", (f"extinction_coefficient >= {155000 + (index % 3) * 5000}",)),
        "count": fields.get("count", (index % 7) + 2),
    }
    target_text = (f"Target extinction_coefficient at least {155000 + (index % 3) * 5000}." if len(fields["targets"]) == 1
                   else "Target extinction_coefficient at least 160000 and SCScore at most 3.0.")
    return_text = (f"Return top {fields['count']} candidates and explain motif_contributions." if fields.get("explanation")
                   else f"Return top {fields['count']} candidates.")
    intro = "Design quantum_dye in the organic_dye_molecules space. "
    return intro + target_text + " " + text + " " + return_text, expected(**fields)


def focused_cases() -> list[tuple[str, str, str]]:
    return [
        ("USING KNOWLEDGE", "Generate candidates for design quantum_dye in the organic_dye_molecules space using knowledge dye_optics_rules and chemical_validity_rules, then return top 5 candidates.", expected(knowledge=("dye_optics_rules", "chemical_validity_rules"), count=5)),
        ("LEARN FROM", "Generate candidates for design quantum_dye in the organic_dye_molecules space, learn from matflow_dye_corpus, and return top 6 candidates.", expected(history="matflow_dye_corpus", count=6)),
        ("AVOID", "For design quantum_dye in the organic_dye_molecules space, generate candidates, exclude training_set_duplicates, and return top 7 candidates.", expected(avoid=("training_set_duplicates",), count=7)),
        ("INTERVENE WITHOUT BUDGET", "Generate candidates for design quantum_dye in the organic_dye_molecules space; if empty, intervene on latent_space; return top 8 candidates.", expected(intervention=("latent_space",), count=8)),
        ("INTERVENE WITH BUDGET", "Generate candidates for design quantum_dye in the organic_dye_molecules space; if no candidates remain, intervene on decoder budget 5; return top 9 candidates.", expected(intervention=("decoder",), intervention_budget=5, count=9)),
        ("CERTIFY", "Generate candidates for design quantum_dye in the organic_dye_molecules space, require certificates for epsilon target fit, validity, novelty, and synthesizability, and return top 4 candidates.", expected(certificates=("epsilon_target_fit", "validity", "novelty", "synthesizability"), count=4)),
        ("VALIDATE BUDGET 0", "Generate candidates for design quantum_dye in the organic_dye_molecules space, verify using RDKit and DFT with budget 0, and return top 7 candidates.", expected(validators=("RDKit", "DFT"), validation_budget=0, count=7)),
        ("VALIDATE MULTIPLE", "Generate candidates for design quantum_dye in the organic_dye_molecules space, validate by RDKit, ASKCOS, DFT with budget 100, and return top 8 candidates.", expected(validators=("RDKit", "ASKCOS", "DFT"), validation_budget=100, count=8)),
        ("CORRECT BY", "Generate candidates for design quantum_dye in the organic_dye_molecules space, use closed loop correction, and return top 6 candidates.", expected(correction="closed_loop", count=6)),
        ("RETURN EXPLAIN", "Design quantum_dye in the organic_dye_molecules space. Return top 100 candidates and explain motif contributions.", expected(explanation=("motif_contributions",), count=100)),
    ]


def build_cases() -> list[dict[str, Any]]:
    cases = []
    for index in range(60):
        level = "complete" if index < 20 else "eleven" if index < 40 else "nine"
        text, output = full_request(index, level)
        cases.append(make_case(f"FV{index + 1:03d}", "FULL VALID", f"{len(clause_kinds(output))} CLAUSES", text, output))
    for index in range(15):
        text, output = medium_request(index)
        cases.append(make_case(f"MV{index + 1:03d}", "MEDIUM VALID", f"{len(clause_kinds(output))} CLAUSES", text, output))
    for index, (label, text, output) in enumerate(focused_cases(), 1):
        cases.append(make_case(f"KV{index:03d}", "FOCUSED VALID", label, text, output))

    invalid = (
        ("Using knowledge imaginary_rules", "resource binding"), ("Learn from imaginary_history", "resource binding"),
        ("Avoid imaginary_duplicates", "resource binding"), ("If empty, intervene on imaginary_family", "resource binding"),
        ("Certify imaginary_certificate", "resource binding"), ("Validate by imaginary_validator budget 1", "resource binding"),
        ("Correct by imaginary_policy", "resource binding"), ("Return top 4 candidates and explain imaginary_field", "resource binding"),
        ("Validate by RDKit budget -1", "budget extraction"), ("Validate by RDKit budget 1.5", "budget extraction"),
        ("If empty, intervene on latent_space budget -2", "budget extraction"), ("If empty, intervene on latent_space budget many", "budget extraction"),
        ("Validate by RDKit", "budget extraction"),
        ("DESIGN quantum_dye\nIN SPACE organic_dye_molecules\nVALIDATE BY RDKit budget 1\nRETURN top 0 candidates", "parser"),
        ("Target imaginary_property at least 12", "schema/property binding"),
    )
    for index, (request, layer) in enumerate(invalid, 1):
        text = request if request.startswith("DESIGN ") else f"Design quantum_dye in the organic_dye_molecules space. {request}."
        cases.append(make_case(f"IV{index:03d}", "INVALID", "EXPECTED NULL", text, None, layer))
    return cases


CASES = build_cases()


def display(value: str | None) -> str:
    return value if value is not None else "NULL"


def assert_complete_fixture(case: dict[str, Any]) -> None:
    """Ensure valid NL fixtures request a complete paper design query."""
    text = case["natural_language_input"]
    expected_query = case["expected_hylos_query"]
    lowered = text.casefold()
    if not re.search(r"\b(?:generate|design)\b", lowered):
        raise RuntimeError(f"Valid case lacks generation/design intent: {case['test_id']}")
    if "quantum_dye" not in lowered or "organic_dye_molecules space" not in lowered:
        raise RuntimeError(f"Valid case lacks the paper design and space: {case['test_id']}")
    if not re.search(r"\breturn\s+top\s+[1-9]\d*\s+candidates?\b", lowered):
        raise RuntimeError(f"Valid case lacks an explicit RETURN count: {case['test_id']}")
    clause_requirements = (
        (r"\b(?:using\s+knowledge|apply\s+knowledge\s+from)\b", "USING KNOWLEDGE"),
        (r"\blearn\s+from\b|\bas\s+training\s+history\b", "LEARN FROM"),
        (r"\b(?:avoid|exclude)\b", "AVOID"),
        (r"\bif\s+(?:empty|no\s+candidates\s+remain)\b", "IF EMPTY INTERVENE ON"),
        (r"\b(?:certify|require\s+certificates)\b", "CERTIFY"),
        (r"\b(?:validate\s+by|verify\s+using)\b", "VALIDATE BY"),
        (r"\b(?:correct\s+by|closed\s+loop\s+correction)\b", "CORRECT BY"),
        (r"\bexplain\b", " EXPLAIN "),
    )
    for marker, rendered in clause_requirements:
        if re.search(marker, lowered) and rendered not in expected_query:
            raise RuntimeError(f"Expected query omits an explicitly requested clause: {case['test_id']}")
    clause_markers = (
        ("USING KNOWLEDGE", r"\b(?:using\s+knowledge|apply\s+knowledge\s+from)\b"),
        ("LEARN FROM", r"\blearn\s+from\b|\bas\s+training\s+history\b"),
        ("AVOID", r"\b(?:avoid|exclude)\b"),
        ("IF EMPTY INTERVENE ON", r"\bif\s+(?:empty|no\s+candidates\s+remain)\b"),
        ("CERTIFY", r"\b(?:certify|require\s+certificates)\b"),
        ("VALIDATE BY", r"\b(?:validate\s+by|verify\s+using)\b"),
        ("CORRECT BY", r"\b(?:correct\s+by|closed\s+loop\s+correction)\b"),
    )
    for rendered, marker in clause_markers:
        if rendered in expected_query and not re.search(marker, lowered):
            raise RuntimeError(f"Expected query invents a clause absent from input: {case['test_id']}")
    if " EXPLAIN " in expected_query and not re.search(r"\bexplain\b", lowered):
        raise RuntimeError(f"Expected query invents EXPLAIN: {case['test_id']}")


def validate_corpus(catalog) -> dict[str, Any]:
    counts = Counter(case["category"] for case in CASES)
    if len(CASES) != 100 or len({case["test_id"] for case in CASES}) != 100 or len({case["natural_language_input"] for case in CASES}) != 100:
        raise RuntimeError("Corpus must contain 100 unique IDs and natural-language inputs")
    if counts != {"FULL VALID": 60, "MEDIUM VALID": 15, "FOCUSED VALID": 10, "INVALID": 15}:
        raise RuntimeError(f"Unexpected category distribution: {counts}")
    full = [case for case in CASES if case["category"] == "FULL VALID"]
    for case in CASES:
        if case["category"] == "INVALID" and case["expected_hylos_query"] is not None:
            raise RuntimeError(f"Invalid case {case['test_id']} has an expected query")
        if case["expected_hylos_query"]:
            assert_complete_fixture(case)
            parsed = parse_query(case["expected_hylos_query"], catalog)
            if assert_round_trip(parsed, catalog) != case["expected_hylos_query"]:
                raise RuntimeError(f"Expected query fails round trip: {case['test_id']}")
            case["clause_kinds"] = sorted(clause_kinds(case["expected_hylos_query"]))
        else:
            case["clause_kinds"] = []
    full_counts = [len(case["clause_kinds"]) for case in full]
    complete = sum(count == 13 for count in full_counts)
    if min(full_counts) < 9 or sum(count >= 11 for count in full_counts) < 30 or complete < 15:
        raise RuntimeError("Full-query coverage requirements are not met")
    return {"full_9_plus_clause_cases": sum(count >= 9 for count in full_counts), "full_11_plus_clause_cases": sum(count >= 11 for count in full_counts), "complete_all_compatible_clause_cases": complete}


def print_case(case: dict[str, Any]) -> None:
    print(SEPARATOR)
    print(f"TEST {case['test_id']} — {case['category']} — {case['clause_count_label']}")
    for label, value in (("INPUT", case["natural_language_input"]), ("EXPECTED HYLOS", display(case["expected_hylos_query"])), ("ACTUAL HYLOS", display(case["actual_hylos_query"]))):
        print(f"\n{label}:")
        print(value)
    print(f"\nCONTRACT:\n{'PASS' if case['endpoint_contract_ok'] else 'FAIL'}")
    print(f"\nREFERENCE MATCH:\n{'YES' if case['exact_reference_match'] else 'NO'}")
    print(f"\nSTATUS:\n{case['status']}")
    print(f"\nINTERNAL DIAGNOSTIC:\n{case['internal_diagnostic']}")
    print(SEPARATOR)
    print()


def build_summary(results: list[dict[str, Any]], coverage: dict[str, Any]) -> dict[str, Any]:
    statuses = Counter(case["status"] for case in results)
    kinds = Counter(kind for case in results for kind in case["clause_kinds"])
    distribution = Counter(len(case["clause_kinds"]) for case in results if case["intended_valid"])
    return {
        "total_cases": len(results), "intended_valid_cases": sum(case["intended_valid"] for case in results),
        "expected_null_cases": sum(not case["intended_valid"] for case in results), "manual_review_count": statuses["REVIEW"],
        "exact_reference_match_count": sum(case["exact_reference_match"] for case in results),
        "expected_null_pass_count": statuses["PASS"], "expected_null_fail_count": statuses["FAIL"],
        "endpoint_contract_violations": sum(not case["endpoint_contract_ok"] for case in results),
        "counts_by_category": {category: dict(Counter(case["status"] for case in results if case["category"] == category)) for category in sorted({case["category"] for case in results})},
        "counts_by_clause_kind": dict(sorted(kinds.items())), "clause_count_distribution": dict(sorted(distribution.items())), **coverage,
    }


def report_text(report: dict[str, Any]) -> str:
    summary = report["summary"]
    overview = ["Hylos genuine full-query 100-case endpoint baseline", *[f"{key}: {value}" for key, value in summary.items()], "", "CASES"]
    body = []
    for case in report["cases"]:
        body.extend((SEPARATOR, f"TEST {case['test_id']} — {case['category']} — {case['clause_count_label']}", "INPUT:", case["natural_language_input"], "EXPECTED HYLOS:", display(case["expected_hylos_query"]), "ACTUAL HYLOS:", display(case["actual_hylos_query"]), f"CONTRACT: {'PASS' if case['endpoint_contract_ok'] else 'FAIL'}", f"REFERENCE MATCH: {'YES' if case['exact_reference_match'] else 'NO'}", f"STATUS: {case['status']}", f"INTERNAL DIAGNOSTIC: {case['internal_diagnostic']}", ""))
    mismatches = [case for case in report["cases"] if not case["exact_reference_match"]]
    mismatch_text = ["MISMATCHES"]
    for case in mismatches:
        mismatch_text.extend((SEPARATOR, f"TEST ID: {case['test_id']}", "INPUT:", case["natural_language_input"], "EXPECTED:", display(case["expected_hylos_query"]), "ACTUAL:", display(case["actual_hylos_query"]), f"DIAGNOSTIC: {case['internal_diagnostic']}", f"LIKELY FAILURE LAYER: {case['likely_failure_layer'] or 'unknown'}"))
    return "\n".join(overview + body + mismatch_text + ["", "SUMMARY (REPEATED)", *overview[1:-1]]) + "\n"


def run() -> tuple[Path, Path, Path, dict[str, Any]]:
    user_id = backend_main.get_default_user()["id"]
    dataset = get_single_dataset_by_project(PROJECT_ID, user_id)
    if not dataset["success"]:
        raise RuntimeError(dataset["error"])
    paper_catalog = catalog_from_schema(PAPER_SCHEMA, include_paper_examples=True)
    coverage = validate_corpus(paper_catalog)
    original_factory = backend_main.catalog_from_schema
    # The endpoint remains the system under test; this corpus deliberately
    # supplies its standalone paper/demo catalog instead of merging paper
    # identifiers into the active Dye-Compounds.csv schema.
    backend_main.catalog_from_schema = lambda schema: catalog_from_schema(PAPER_SCHEMA, include_paper_examples=True)
    results = []
    try:
        for definition in CASES:
            before = message_service.get_messages(PROJECT_ID, user_id)["messages"]
            response = backend_main.generate_hylos(backend_main.HylosGenerateRequest(query=definition["natural_language_input"], project_id=PROJECT_ID))
            messages = message_service.get_messages(PROJECT_ID, user_id)["messages"]
            assistant = next((message for message in reversed(messages[len(before):]) if message.get("role") == "assistant"), None)
            contract_ok = set(response) == {"hylos_query"}
            actual = response.get("hylos_query") if contract_ok else None
            matched = contract_ok and actual == definition["expected_hylos_query"]
            if definition["intended_valid"]:
                status, diagnostic = "REVIEW", "Manual review required; exact-reference match is informational only." if matched else (assistant or {}).get("content", "Generated output differs from reference.")
            else:
                status, diagnostic = ("PASS", "Expected null response received.") if matched else ("FAIL", (assistant or {}).get("content", "Expected null but endpoint returned Hylos or violated its contract."))
            result = {**definition, "actual_api_response": response, "actual_hylos_query": actual, "endpoint_contract_ok": contract_ok, "exact_reference_match": matched, "status": status, "internal_diagnostic": diagnostic}
            results.append(result)
            print_case(result)
    finally:
        backend_main.catalog_from_schema = original_factory
    report = {"report_kind": "genuine full-query endpoint-level NL to Hylos baseline", "timestamp": datetime.now().strftime("%Y%m%d_%H%M%S"), "project_id": PROJECT_ID, "execution_path": "backend.main.generate_hylos with temporary include_paper_examples=True catalog", "scientific_execution_performed": False, "summary": build_summary(results, coverage), "cases": results}
    output_dir = BACKEND_ROOT / "test_results"
    output_dir.mkdir(exist_ok=True)
    stamp = report["timestamp"]
    paths = (output_dir / f"hylos_nl_100_true_full_{stamp}.json", output_dir / f"hylos_nl_100_true_full_{stamp}.txt", output_dir / f"hylos_nl_100_true_full_{stamp}.csv")
    paths[0].write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    paths[1].write_text(report_text(report), encoding="utf-8")
    with paths[2].open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=("test_id", "category", "clause_count_label", "natural_language_input", "expected_hylos_query", "actual_hylos_query", "endpoint_contract_ok", "exact_reference_match", "status", "internal_diagnostic", "likely_failure_layer"))
        writer.writeheader()
        writer.writerows({key: case.get(key) for key in writer.fieldnames} for case in results)
    print(f"JSON report: {paths[0]}")
    print(f"Text report: {paths[1]}")
    print(f"CSV report: {paths[2]}")
    print(json.dumps(report["summary"], indent=2))
    return (*paths, report)


if __name__ == "__main__":
    run()
