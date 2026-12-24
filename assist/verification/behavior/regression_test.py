"""Trasforma i controesempi in un test pytest che fissa il
comportamento di partenza."""

import ast

from assist.verification.behavior.models import (
    ComparisonReport,
    Counterexample,
)

_HELPER_IMPORTS = {
    "_dt": "import datetime as _dt",
    "_dec": "import decimal as _dec",
    "_path": "import pathlib as _path",
}


def render_regression_test(
    report: ComparisonReport,
    import_name: str,
) -> str:
    """Sorgente del test, o stringa vuota se nessun controesempio si
    puo' scrivere come asserzione."""

    tests: list[str] = []
    names: set[str] = set()
    needs_pytest = False

    for function in report.functions:
        for example in function.counterexamples:
            body = _body(example)

            if not body:
                continue

            slug = function.qualname.replace(".", "_").strip("_").lower()
            tests.append(f"def test_{slug}_{len(tests) + 1}():\n{body}\n")
            names |= _free_names(example)
            needs_pytest |= "pytest." in body

    if not tests:
        return ""

    helpers = [line for key, line in _HELPER_IMPORTS.items() if key in names]
    imported = ", ".join(sorted(names - set(_HELPER_IMPORTS)))
    header = [
        '"""Comportamento di '
        f"{report.before_label}, registrato da `assist prove`.\n\n"
        "Tieni questi test se il comportamento doveva restare uguale;\n"
        'aggiornali se il cambiamento era voluto."""\n',
        *helpers,
        *(["import pytest\n"] if needs_pytest else []),
        f"from {import_name} import {imported}",
    ]

    return "\n".join(header) + "\n\n\n" + "\n\n".join(tests)


def _body(example: Counterexample) -> str:
    setup, call = example.case.render_parts()
    assertion = _assertion(example, call)

    if not assertion:
        return ""

    return "\n".join(f"    {line}" for line in [*setup, assertion])


def _assertion(example: Counterexample, call: str) -> str:
    outcome = example.before_outcome

    if example.case.qualname.endswith(".__init__"):
        return ""

    if outcome.kind == "raise":
        # Le eccezioni definite dal progetto non sono in `builtins`.
        if outcome.value not in dir(__import__("builtins")):
            return ""
        return f"with pytest.raises({outcome.value}):\n        {call}"

    if outcome.kind != "value" or not outcome.literal:
        return ""

    if example.description not in ("risultato diverso", "esito diverso"):
        return ""

    if isinstance(ast.literal_eval(outcome.message), float):
        return f"assert {call} == pytest.approx({outcome.message})"

    operator = "is" if outcome.message in ("None", "True", "False") else "=="
    return f"assert {call} {operator} {outcome.message}"


def _free_names(example: Counterexample) -> set[str]:
    builtin_names = set(dir(__import__("builtins")))
    return {
        node.id
        for node in ast.walk(ast.parse(example.case.render()))
        if isinstance(node, ast.Name)
        and isinstance(node.ctx, ast.Load)
        and node.id not in builtin_names | {"obj"}
    }
