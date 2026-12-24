"""Confronto di comportamento: cosa deve scoprire, cosa non deve
segnalare e quando deve ammettere di non sapere."""

import pytest

from assist.verification.behavior import BehaviorComparator, ComparisonReport
from assist.verification.behavior.regression_test import (
    render_regression_test,
)
from assist.verification.behavior.report import render_report
from assist.verification.project_layout import ProjectLayout
from assist.verification.sandbox import SandboxRunner

LAYOUT = ProjectLayout(module_path="mod.py", import_name="mod")


def compare(before: str, after: str, probes: int = 0) -> ComparisonReport:
    comparator = BehaviorComparator(
        SandboxRunner(timeout_seconds=60), max_probes=probes
    )
    return comparator.compare(before, after, LAYOUT)


CHANGED = {
    "confine": (
        "def f(n: int) -> bool:\n    return n >= 37\n",
        "def f(n: int) -> bool:\n    return n > 37\n",
    ),
    "default": (
        "def f(n: int, k: int = 2) -> int:\n    return n * k\n",
        "def f(n: int, k: int = 3) -> int:\n    return n * k\n",
    ),
    "tipo_eccezione": (
        "def f(d: dict) -> int:\n    return d['id']\n",
        "def f(d: dict) -> int:\n    return d.get('id')\n",
    ),
    "argomento_modificato": (
        "def f(x: list[int]) -> list[int]:\n    return sorted(x)\n",
        "def f(x: list[int]) -> list[int]:\n    x.sort()\n    return x\n",
    ),
    "stampa": (
        "def f(n: int) -> None:\n    print(n)\n",
        "def f(n: int) -> None:\n    print(n + 0, '')\n",
    ),
    "costante_di_modulo": (
        "LIMIT = 10\ndef f(n: int) -> bool:\n    return n < LIMIT\n",
        "LIMIT = 11\ndef f(n: int) -> bool:\n    return n < LIMIT\n",
    ),
    "funzione_ausiliaria": (
        "def _h(n):\n    return n + 1\ndef f(n: int) -> int:\n"
        "    return _h(n)\n",
        "def _h(n):\n    return n + 2\ndef f(n: int) -> int:\n"
        "    return _h(n)\n",
    ),
    "bool_al_posto_di_int": (
        "def f(n: int) -> int:\n    return 1 if n else 0\n",
        "def f(n: int) -> int:\n    return bool(n)\n",
    ),
    "ciclo_infinito": (
        "def f(n: int) -> int:\n    return n\n",
        "def f(n: int) -> int:\n    while n == 7:\n        pass\n"
        "    return n\n",
    ),
    "effetto_esterno": (
        "def f(n: int) -> int:\n    return n\n",
        "def f(n: int) -> int:\n    open('x', 'w').close()\n    return n\n",
    ),
    "non_si_importa": (
        "def f(n: int) -> int:\n    return n\n",
        "import modulo_inesistente\ndef f(n: int) -> int:\n    return n\n",
    ),
    "solo_su_oggetto_gia_usato": (
        "class C:\n    def __init__(self):\n        self.x = []\n"
        "    def add(self, n: int):\n        self.x.append(n)\n"
        "    def total(self) -> int:\n        return sum(self.x)\n",
        "class C:\n    def __init__(self):\n        self.x = []\n"
        "    def add(self, n: int):\n        self.x.append(n)\n"
        "    def total(self) -> int:\n        return sum(self.x[1:])\n",
    ),
    "costruttore": (
        "class C:\n    def __init__(self, n: int):\n        self.n = n\n",
        "class C:\n    def __init__(self, n: int):\n        self.n = -n\n",
    ),
}


@pytest.mark.parametrize("name", CHANGED)
def test_detects_change(name: str) -> None:
    assert compare(*CHANGED[name]).status == "different"


EQUIVALENT = {
    "ciclo_in_comprensione": (
        "def f(x: list[int]) -> list[int]:\n    out = []\n"
        "    for i in x:\n        if i > 3:\n            out.append(i)\n"
        "    return out\n",
        "def f(x: list[int]) -> list[int]:\n"
        "    return [i for i in x if i > 3]\n",
    ),
    "arrotondamento": (
        "def f(a: float, b: float) -> float:\n    return a * 1.1 + b * 1.1\n",
        "def f(a: float, b: float) -> float:\n    return (a + b) * 1.1\n",
    ),
    "eccezione_su_tipo_sbagliato": (
        "def f(items, sep):\n    return sep.join([i for i in items])\n",
        "def f(items, sep):\n    return sep.join(items)\n",
    ),
    "oggetti_senza_repr": (
        "class A:\n    pass\ndef f(n: int):\n    return A()\n",
        "class A:\n    pass\ndef f(n: int):\n    a = A()\n    return a\n",
    ),
    "random_con_seme": (
        "import random\ndef f(n: int) -> float:\n"
        "    return random.random() + n\n",
        "import random\ndef f(n: int) -> float:\n"
        "    r = random.random()\n    return r + n\n",
    ),
}


@pytest.mark.parametrize("name", EQUIVALENT)
def test_no_false_alarm(name: str) -> None:
    report = compare(*EQUIVALENT[name])
    assert report.status == "same", render_report(report)


INCONCLUSIVE = {
    "scrive_su_disco": (
        "def f(p: str) -> None:\n    open(p, 'w').write('a')\n",
        "def f(p: str) -> None:\n    open(p, 'w').write('b')\n",
    ),
    "tipo_sconosciuto": (
        "def f(s: Session) -> int:\n    return 1\n",
        "def f(s: Session) -> int:\n    return 2\n",
    ),
    "asincrona": (
        "async def f(n: int) -> int:\n    return 1\n",
        "async def f(n: int) -> int:\n    return 2\n",
    ),
    "non_deterministica": (
        "import time\ndef f(n: int) -> int:\n"
        "    return time.perf_counter_ns()\n",
        "import time\ndef f(n: int) -> int:\n"
        "    return time.perf_counter_ns() + 1\n",
    ),
}


@pytest.mark.parametrize("name", INCONCLUSIVE)
def test_admits_not_knowing(name: str) -> None:
    before, after = INCONCLUSIVE[name]
    before = "from __future__ import annotations\n" + before
    after = "from __future__ import annotations\n" + after

    report = compare(before, after)

    assert report.status == "inconclusive"
    assert report.functions[0].reason


def test_guard_leaves_files_alone(tmp_path) -> None:
    victim = tmp_path / "prezioso.txt"
    victim.write_text("dati", encoding="utf-8")
    code = (
        "import os\ndef f(n: int) -> int:\n"
        f"    os.remove({str(victim)!r})\n    return {{}}\n"
    )

    report = compare(code.format(1), code.format(2))

    assert victim.read_text(encoding="utf-8") == "dati"
    assert report.status == "inconclusive"


def test_only_affected_functions_are_run() -> None:
    before = "def a(n: int):\n    return n\n\ndef b(n: int):\n    return n\n"
    after = '"""Doc."""\n' + before.replace(
        "def b(n: int):\n    return n", "def b(n: int):\n    return n + 0"
    )

    report = compare(before, after)

    assert report.unchanged == ["a"]
    assert [f.qualname for f in report.functions] == ["b"]


def test_removed_parameter_breaks_callers() -> None:
    report = compare(
        "def f(a: int, b: int = 1):\n    return a\n",
        "def f(a: int):\n    return a\n",
    )

    assert report.status == "different"
    assert "`b` rimosso" in report.api_changes[0]


def test_counterexample_is_minimal_and_becomes_a_valid_test() -> None:
    before, after = (
        "def f(x: list[int]) -> int:\n    return sum(i for i in x if i > 50)\n",
        "def f(x: list[int]) -> int:\n    return sum(i for i in x if i > 51)\n",
    )
    report = compare(before, after)

    assert report.functions[0].counterexamples[0].case.args == ["[51]"]

    test = {"test_mod.py": render_regression_test(report, "mod")}
    sandbox = SandboxRunner(timeout_seconds=60)
    assert sandbox.run_pytest(files={"mod.py": before, **test}).ok
    assert sandbox.run_pytest(files={"mod.py": after, **test}).exit_code == 1


def test_weak_inputs_are_declared() -> None:
    """Un errore raggiungibile solo con un input improbabile deve
    risultare come prova debole, non come conferma."""

    before = (
        "def f(s: str) -> int:\n"
        "    if len(s) == 41 + len(s[:1]) * 7:\n"
        "        return 5 - 3 * len(s)\n    return 0\n"
    )
    report = compare(before, before.replace("return 0", "return 0 * 1"), 8)
    result = report.functions[0]

    assert result.status == "same"
    assert result.probes_detected < result.probes_total
