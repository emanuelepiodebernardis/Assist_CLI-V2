"""Misura `assist prove`: quanti cambiamenti trova, quanti falsi allarmi.

1. Corpus: i 20 casi di `benchmark/corpus`, versione corretta contro
   versione con il bug.
2. Riscritture equivalenti di moduli della libreria standard: ogni
   "differenza" segnalata e' un falso allarme.
3. Errori inseriti a caso negli stessi moduli. Quelli non trovati
   comprendono anche alterazioni che non cambiano il comportamento:
   la percentuale e' quindi una stima per difetto.

Uso: ``python benchmark/run_prove.py`` (scrive `prove_results.md`).
"""

from __future__ import annotations

import ast
import importlib
import platform
import random
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from assist.verification.behavior import (  # noqa: E402
    BehaviorComparator,
    ComparisonReport,
)
from assist.verification.mutation import MutationEngine  # noqa: E402
from assist.verification.project_layout import ProjectLayout  # noqa: E402
from assist.verification.sandbox import SandboxRunner  # noqa: E402

CORPUS = Path(__file__).resolve().parent / "corpus"
RESULTS = Path(__file__).resolve().parent / "prove_results.md"
# Esclusi bisect e heapq (a runtime li sostituisce la versione in C: il
# sorgente Python non viene eseguito) e calendar (circa 30 s a confronto).
MODULES = (
    "colorsys",
    "difflib",
    "fnmatch",
    "graphlib",
    "html",
    "ntpath",
    "posixpath",
    "shlex",
    "string",
    "textwrap",
)
MUTANTS_PER_MODULE = 4
SEED = 20
LAYOUT = ProjectLayout(module_path="subject.py", import_name="subject")

# Riga con il bug -> riga corretta, dalla descrizione di ogni caso.
FIXES = {
    "01": ("eta > eta_minima:", "eta >= eta_minima:"),
    "02": ("LUNGHEZZA_MINIMA = 7", "LUNGHEZZA_MINIMA = 8"),
    "03": ("carrello_pieno or", "carrello_pieno and"),
    "04": ("        pass", "        return 0.0"),
    "05": ("[:n - 1]", "[:n]"),
    "06": ("        self.dati.keys()", "        self.dati.pop(chiave, None)"),
    "07": ("prezzo_netto - (", "prezzo_netto + ("),
    "08": ("limite: int = 3", "limite: int = 5"),
    "09": ("(pagina + 1) *", "(pagina - 1) *"),
    "10": ("corrente <= max", "corrente < max"),
    "11": ("limite_minuto or sotto", "limite_minuto and sotto"),
    "12": ("[:n - 1]", "[:n]"),
    "13": ("        self.storico.copy()", '        self.storico.append("spedito")'),
    "14": ("GIORNI_GRAZIA = 2", "GIORNI_GRAZIA = 3"),
    "15": ("        pass", "        return 0.0"),
    "16": ("punteggio_base - bonus", "punteggio_base + bonus"),
    "17": ("e_admin and", "e_admin or"),
    "18": ("punteggio_a >= punteggio_b", "punteggio_a > punteggio_b"),
    "19": ("    indirizzo.upper()", "    indirizzo = indirizzo.strip()"),
    "20": ("soglia_anni: int = 3", "soglia_anni: int = 5"),
}


class EquivalentRewrite(ast.NodeTransformer):
    """Cambia la forma del codice, non cio' che fa: inverte gli
    if/else e passa i valori di ritorno da una variabile."""

    def visit_If(self, node: ast.If) -> ast.If:
        self.generic_visit(node)

        if not node.orelse:
            return node

        test = ast.UnaryOp(op=ast.Not(), operand=node.test)
        return ast.If(test=test, body=node.orelse, orelse=node.body)

    def visit_Return(self, node: ast.Return) -> list[ast.stmt] | ast.Return:
        if node.value is None:
            return node

        name = "_prove_result"
        return [
            ast.Assign(
                targets=[ast.Name(id=name, ctx=ast.Store())],
                value=node.value,
            ),
            ast.Return(value=ast.Name(id=name, ctx=ast.Load())),
        ]


def rewrite(source: str) -> str:
    tree = EquivalentRewrite().visit(ast.parse(source))
    return ast.unparse(ast.fix_missing_locations(tree))


def compare(before: str, after: str) -> ComparisonReport:
    comparator = BehaviorComparator(
        SandboxRunner(timeout_seconds=60), max_probes=0
    )
    return comparator.compare(before, after, LAYOUT)


def stdlib_source(name: str) -> str:
    path = importlib.import_module(name).__file__ or ""
    return Path(path).read_text(encoding="utf-8")


def corpus_pair(case: Path) -> tuple[str, str]:
    buggy = (case / "target.py").read_text(encoding="utf-8")
    wrong, right = FIXES[case.name.split("_")[1]]

    if buggy.count(wrong) != 1:
        raise ValueError(f"{case.name}: riga con il bug non trovata")

    return buggy.replace(wrong, right), buggy


def mutants() -> list[tuple[str, str, str]]:
    chosen = []
    picker = random.Random(SEED)

    for name in MODULES:
        source = stdlib_source(name)
        engine = MutationEngine(max_mutants=10_000)
        found = engine.generate_mutants(source)

        for mutant, mutated in picker.sample(
            found, min(MUTANTS_PER_MODULE, len(found))
        ):
            label = f"{name}:{mutant.lineno} {mutant.description}"
            chosen.append((label, source, mutated))

    return chosen


def main() -> None:
    started = time.monotonic()
    cases = sorted(path for path in CORPUS.iterdir() if path.is_dir())
    pairs = [corpus_pair(case) for case in cases]
    originals = [stdlib_source(name) for name in MODULES]
    altered = mutants()

    # Ogni confronto usa gia' piu' processi: due alla volta bastano.
    with ThreadPoolExecutor(2) as pool:
        corpus_jobs = [pool.submit(compare, *pair) for pair in pairs]
        same_jobs = [
            pool.submit(compare, source, rewrite(source))
            for source in originals
        ]
        mutant_jobs = [
            pool.submit(compare, before, after)
            for _, before, after in altered
        ]

    corpus = [job.result() for job in corpus_jobs]
    rewrites = [job.result() for job in same_jobs]
    mutated = [job.result() for job in mutant_jobs]
    functions = [f for report in rewrites for f in report.functions]
    by_status = Counter(f.status for f in functions)
    by_mutant = Counter(report.status for report in mutated)
    found = sum(report.status == "different" for report in corpus)

    lines = [
        "# Risultati di `assist prove`",
        "",
        f"Python {platform.python_version()} su {platform.system()}, "
        f"{time.monotonic() - started:.0f} s. "
        "Rigenera con `python benchmark/run_prove.py`.",
        "",
        "| Prova | Risultato |",
        "|---|---|",
        f"| Bug del corpus trovati | {found} su {len(corpus)} |",
        "| Falsi allarmi su funzioni riscritte senza cambiarle | "
        f"{by_status['different']} su "
        f"{by_status['different'] + by_status['same']} confrontate |",
        f"| Funzioni riscritte che non sa confrontare | "
        f"{by_status['inconclusive']} su {len(functions)} |",
        "| Errori inseriti nella libreria standard | "
        f"{by_mutant['different']} trovati, {by_mutant['same']} non visti, "
        f"{by_mutant['inconclusive']} senza esito, su {len(mutated)} |",
        "",
        "## Dettaglio",
        "",
    ]
    lines += [
        f"- Corpus, non trovato: {case.name} ({report.status})"
        for case, report in zip(cases, corpus, strict=True)
        if report.status != "different"
    ]
    lines += [
        f"- Falso allarme: {name}.{f.qualname}: "
        f"`{f.counterexamples[0].case.render()[:120]}` "
        f"{f.counterexamples[0].before[:120]} / "
        f"{f.counterexamples[0].after[:120]}"
        for name, report in zip(MODULES, rewrites, strict=True)
        for f in report.functions
        if f.status == "different"
    ]
    lines += [
        f"- Errore inserito, {report.status}: `{label}`"
        for (label, _, _), report in zip(altered, mutated, strict=True)
        if report.status != "different"
    ]
    reasons = Counter(
        f.reason for f in functions if f.status == "inconclusive"
    )
    lines += [
        f"- Non confrontate, {count}: {reason}"
        for reason, count in reasons.most_common()
    ]
    text = "\n".join(lines) + "\n"
    RESULTS.write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(errors="replace")
    print(text)


if __name__ == "__main__":
    main()
