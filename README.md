# Hylos

## Task 1: Natural Language → canonical Hylos

Task 1 implements only the deterministic translation of a natural-language design
request into canonical Hylos. It does **not** execute a design study. In particular,
translation does not invoke RDKit, ASKCOS, DFT, external services, CSV candidate
generation, or any scientific workflow.

The public generation endpoint is output-only. Its response is always exactly one
field:

```json
{"hylos_query": "..."}
```

or, when the request cannot be resolved and validated:

```json
{"hylos_query": null}
```

Internal parsing and validation diagnostics are intentionally not exposed through
this API contract.

### Supported Hylos clauses

A complete generated query requires these clauses:

- `DESIGN`
- `IN SPACE`
- `RETURN`

The translator also supports these optional clauses:

- `USING KNOWLEDGE`
- `LEARN FROM`
- `TARGET`
- `SUBJECT TO`
- `PREFER`
- `AVOID`
- `IF EMPTY INTERVENE ON`
- `CERTIFY`
- `VALIDATE BY`
- `CORRECT BY`
- `EXPLAIN`

Canonical rendering always emits clauses in this order:

```text
DESIGN
IN SPACE
USING KNOWLEDGE
LEARN FROM
TARGET
SUBJECT TO
PREFER
AVOID
IF EMPTY INTERVENE ON
CERTIFY
VALIDATE BY ... budget ...
CORRECT BY
RETURN top k candidates EXPLAIN ...
```

### Typed binding and catalogs

The conversion path binds design spaces and properties to the active project's typed
dataset schema. Numeric, boolean, and categorical expressions are validated against
the property sort before a query is rendered; unresolved, ambiguous, or ill-typed
identifiers produce `hylos_query: null`.

Project 21 uses its real `dye_compounds` schema and column names. It is not modified
to resemble the paper example.

The language also has typed, generation-only resource catalogs for knowledge sources,
history, avoidance items, descriptor families, certificates, validators, correction
policies, and explanation fields. Registered identifiers may be parsed, validated,
rendered, and round-tripped, but referencing them does not execute their associated
workflow.

The authoritative paper/demo design space and properties are deliberately isolated:
they are available only through `catalog_from_schema(...,
include_paper_examples=True)`. This keeps the paper example testable without
polluting a live project dataset schema.

### Regression checks

Run from the repository root with the project virtual environment:

```powershell
venv\Scripts\python.exe -m pytest backend/tests
venv\Scripts\python.exe backend/tests/run_hylos_nl_50_baseline.py
venv\Scripts\python.exe backend/tests/run_hylos_nl_100_full_baseline.py
venv\Scripts\python.exe backend/tests/run_hylos_nl_100_true_full_baseline.py
```

Corpus reports are generated under `backend/test_results/` and intentionally ignored
by Git. The current Task 1 baseline is:

- backend suite: 174 passed
- 50-case endpoint corpus: 50/50 exact matches
- catalog-limited 100-case endpoint corpus: 100/100 exact matches
- true full-query 100-case endpoint corpus: 100/100 exact matches

All three corpora also check the output-only endpoint contract.
