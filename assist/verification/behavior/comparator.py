"""Confronta due versioni di un modulo eseguendole sugli stessi input.

Non dimostra l'equivalenza: trova differenze, oppure dichiara quanti
input ha provato senza trovarne e quanto quegli input sono sensibili.
"""

import ast
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from assist.verification.behavior.inputs import InputGenerator, UnsupportedType
from assist.verification.behavior.models import (
    Case,
    ComparisonReport,
    ComparisonStatus,
    Counterexample,
    FunctionComparison,
    FunctionSpec,
    Outcome,
)
from assist.verification.behavior.runner import CaseRunner, VersionRun
from assist.verification.behavior.source_model import (
    SourceModel,
    affected_functions,
)
from assist.verification.mutation import MutationEngine
from assist.verification.project_layout import ProjectLayout
from assist.verification.sandbox import SandboxRunner

MAX_COUNTEREXAMPLES = 3
MAX_WORKERS = 4
SHRINK_ROUNDS = 4
FLOAT_TOLERANCE = 1e-9

# Eccezioni tipiche di un argomento del tipo sbagliato.
_TYPE_CONFUSION = {"TypeError", "AttributeError"}

_FLOAT = re.compile(r"-?\d+\.\d+(?:e[+-]?\d+)?|-?\d+e[+-]?\d+")


class BehaviorComparator:
    def __init__(
        self,
        sandbox: SandboxRunner,
        inputs_per_function: int = 200,
        max_probes: int = 12,
        seed: int = 0,
    ) -> None:
        self.sandbox = sandbox
        self.inputs_per_function = inputs_per_function
        self.max_probes = max_probes
        self.seed = seed

    def compare(
        self,
        before: str,
        after: str,
        layout: ProjectLayout,
        before_label: str = "prima",
        after_label: str = "dopo",
    ) -> ComparisonReport:
        """Confronta i due sorgenti e produce la ricevuta.

        Solleva `SyntaxError` se uno dei due non e' Python valido.
        """

        old, new = SourceModel.parse(before), SourceModel.parse(after)
        affected = affected_functions(old, new)
        report = ComparisonReport(
            target_file=layout.module_path,
            before_label=before_label,
            after_label=after_label,
            status="same",
            notes=list(layout.notes),
        )
        report.api_changes, additions = _api_changes(old, new)
        report.notes += additions
        shared = [name for name in old.functions if name in new.functions]
        report.unchanged = [name for name in shared if name not in affected]

        runner = CaseRunner(self.sandbox, layout)
        new_error = runner.import_error(after) if before != after else ""

        if new_error:
            old_error = runner.import_error(before)
            report.status = "inconclusive" if old_error else "different"
            report.notes.append(
                f"Non si carica nessuna delle due versioni: {old_error}"
                if old_error
                else f"La nuova versione non si carica piu': {new_error}"
            )
            return report

        plans: dict[str, list[Case]] = {}
        guessed = {
            name
            for name in shared
            if any(
                not param.types
                for param in [
                    *old.functions[name].ctor_params,
                    *old.functions[name].params,
                ]
            )
        }

        for name in shared:
            if name not in affected:
                continue

            planned = self._plan(name, old, new)

            if isinstance(planned, FunctionComparison):
                report.functions.append(planned)
            else:
                plans[name] = planned

        report.functions += self._compare_all(
            runner, before, after, plans, guessed
        )
        self._measure_sensitivity(runner, before, old, plans, report)
        report.status = _overall_status(report)

        return report

    def _plan(
        self,
        name: str,
        old: SourceModel,
        new: SourceModel,
    ) -> list[Case] | FunctionComparison:
        """I casi da eseguire, o il motivo per cui non si puo'."""

        spec, new_spec = old.functions[name], new.functions[name]
        reason = spec.unsupported or new_spec.unsupported

        if not reason and _required(spec) != _required(new_spec):
            reason = "la firma e' cambiata: gli stessi input non valgono"

        if reason:
            return _not_compared(name, reason)

        reachable = _reachable(name, old, new)
        generator = InputGenerator(
            constants=[
                text
                for model in (old, new)
                for item in reachable
                for text in model.constants.get(item, [])
            ],
            dict_keys=list(
                dict.fromkeys(
                    key
                    for model in (old, new)
                    for item in reachable
                    for key in model.keys.get(item, [])
                )
            ),
            classes=old.classes,
            seed=self.seed,
        )

        # Con tipi ignoti gran parte dei tentativi e' un TypeError: se ne
        # generano di piu', poi `_compare_all` tiene i piu' utili.
        untyped = sum(
            not p.types for p in [*spec.ctor_params, *spec.params]
        )
        count = self.inputs_per_function * min(1 + untyped, 3)

        try:
            return generator.cases(spec, count, _siblings(spec, old, new))
        except UnsupportedType as exc:
            return _not_compared(
                name, f"non so costruire un valore di tipo '{exc}'"
            )

    def _compare_all(
        self,
        runner: CaseRunner,
        before: str,
        after: str,
        plans: dict[str, list[Case]],
        guessed: set[str],
    ) -> list[FunctionComparison]:
        pilot = self._run_all(runner, before, plans)
        pilot_cases = dict(plans)

        for name, cases in plans.items():
            if not pilot[name].error:
                plans[name] = _most_informative(
                    cases, pilot[name], self.inputs_per_function
                )

        old_runs = self._run_all(runner, before, plans)
        new_runs = self._run_all(runner, after, plans)

        def compare_one(name: str) -> FunctionComparison:
            return self._compare_function(
                runner,
                before,
                after,
                plans,
                name,
                name in guessed,
                (pilot[name], old_runs[name], new_runs[name]),
                pilot_cases[name],
            )

        with ThreadPoolExecutor(MAX_WORKERS) as pool:
            return list(pool.map(compare_one, plans))

    def _run_all(
        self,
        runner: CaseRunner,
        source: str,
        plans: dict[str, list[Case]],
    ) -> dict[str, VersionRun]:
        """Divide le funzioni tra pochi processi paralleli."""

        names = list(plans)
        chunks = [
            {name: plans[name] for name in names[offset::MAX_WORKERS]}
            for offset in range(min(MAX_WORKERS, len(names)))
        ]

        with ThreadPoolExecutor(MAX_WORKERS) as pool:
            results = pool.map(
                lambda chunk: runner.run_many(source, chunk), chunks
            )
            return {
                name: run for result in results for name, run in result.items()
            }

    def _compare_function(
        self,
        runner: CaseRunner,
        before: str,
        after: str,
        plans: dict[str, list[Case]],
        name: str,
        types_guessed: bool,
        runs: tuple[VersionRun, VersionRun, VersionRun],
        pilot_cases: list[Case],
    ) -> FunctionComparison:
        pilot, old_run, new_run = runs

        if pilot.error or old_run.error:
            reason = pilot.error or old_run.error
            return _not_compared(
                name, f"la versione di partenza non si carica: {reason}"
            )

        cases = plans[name]
        # Il primo giro serve anche da controprova: un esito che cambia
        # da solo tra due esecuzioni non dice nulla sulla modifica.
        rendered = {
            case.render(): pilot.outcomes.get(index)
            for index, case in enumerate(pilot_cases)
        }
        old_again = {
            index: rendered.get(case.render())
            for index, case in enumerate(cases)
        }
        stable = [
            index
            for index in old_run.outcomes
            if index in new_run.outcomes
            and old_run.outcomes[index] == old_again.get(index)
        ]
        usable = [
            index
            for index in stable
            if not (
                old_run.outcomes[index].kind == "blocked"
                and new_run.outcomes[index].kind == "blocked"
            )
            and "error"
            not in (old_run.outcomes[index].kind, new_run.outcomes[index].kind)
            # Tipi tirati a indovinare: se gia' l'originale rifiuta
            # l'argomento, l'input non e' tra quelli previsti.
            and not (types_guessed and _rejects_type(old_run.outcomes[index]))
        ]
        different = [
            index
            for index in usable
            if _difference(old_run.outcomes[index], new_run.outcomes[index])
        ]
        result = FunctionComparison(
            qualname=name,
            status="same",
            inputs_run=len(usable),
            informative_inputs=sum(
                old_run.outcomes[i].kind == "value"
                or new_run.outcomes[i].kind == "value"
                for i in usable
            ),
        )
        plans[name] = [cases[index] for index in usable]

        if different:
            self._explain(
                runner, before, after, [cases[i] for i in different], result
            )

        if result.status == "same":
            _downgrade_if_uninformative(result, cases, old_run, stable)

        return result

    def _explain(
        self,
        runner: CaseRunner,
        before: str,
        after: str,
        cases: list[Case],
        result: FunctionComparison,
    ) -> None:
        """Riconferma le differenze e le riduce all'input piu' piccolo."""

        def differing(candidates: list[Case]) -> list[Counterexample]:
            return _confirmed(runner, before, after, candidates)

        candidates = sorted(cases, key=lambda case: case.size)
        found = differing(candidates)

        if not found:
            result.reason = "differenze non riproducibili, scartate"
            return

        result.status = "different"
        result.differences = len(found)
        smallest = _shrink(found[0], differing)
        examples = [smallest, *found[1:]]
        result.counterexamples = _distinct(examples)[:MAX_COUNTEREXAMPLES]

    def _measure_sensitivity(
        self,
        runner: CaseRunner,
        before: str,
        old: SourceModel,
        plans: dict[str, list[Case]],
        report: ComparisonReport,
    ) -> None:
        """Altera apposta il codice di partenza e conta quante volte gli
        stessi input se ne accorgono."""

        compared = [
            result
            for result in report.functions
            if result.status == "same" and plans.get(result.qualname)
        ]

        if not compared or self.max_probes == 0:
            return

        budget = max(2, self.max_probes // len(compared))
        jobs = [
            (result, mutated)
            for result in compared[: self.max_probes]
            for mutated in self._probes(before, old, result, budget)
        ]

        def notices(job: tuple[FunctionComparison, str]) -> bool:
            result, mutated = job
            cases = plans[result.qualname]
            reference = references[result.qualname]
            return _run_differs(reference, runner.run(mutated, cases))

        with ThreadPoolExecutor(MAX_WORKERS) as pool:
            names = [result.qualname for result, _ in jobs]
            unique = list(dict.fromkeys(names))
            references = runner.run_many(
                before, {name: plans[name] for name in unique}
            )
            detected = list(pool.map(notices, jobs))

        for (result, _), noticed in zip(jobs, detected, strict=True):
            result.probes_total += 1
            result.probes_detected += noticed

    def _probes(
        self,
        source: str,
        model: SourceModel,
        result: FunctionComparison,
        budget: int,
    ) -> list[str]:
        spec = model.functions[result.qualname]
        lines = set(range(spec.lineno, spec.end_lineno + 1))
        engine = MutationEngine(self.sandbox, max_mutants=budget)
        return [
            mutated
            for _, mutated in engine.generate_mutants(
                source, target_lines=lines
            )
        ]


def _confirmed(
    runner: CaseRunner,
    before: str,
    after: str,
    candidates: list[Case],
) -> list[Counterexample]:
    with ThreadPoolExecutor(2) as pool:
        old_job = pool.submit(runner.run, before, candidates)
        new_job = pool.submit(runner.run, after, candidates)

    old_run, new_run = old_job.result(), new_job.result()
    found = []

    for index, case in enumerate(candidates):
        old = old_run.outcomes.get(index)
        new = new_run.outcomes.get(index)

        if old is None or new is None:
            continue

        description = _difference(old, new)

        if description:
            found.append(
                Counterexample(
                    case=case,
                    description=description,
                    before=_describe(old),
                    after=_describe(new),
                    before_outcome=old,
                )
            )

    return found


def _rejects_type(outcome: Outcome) -> bool:
    return outcome.kind == "raise" and outcome.value in _TYPE_CONFUSION


def _difference(old: Outcome, new: Outcome) -> str:
    """In cosa differiscono due esiti, o stringa vuota."""

    if _rejects_type(old) and _rejects_type(new):
        return ""

    if old.kind != new.kind:
        return "esito diverso"

    if not _equivalent(old.value, new.value):
        return (
            "eccezione diversa" if old.kind == "raise" else "risultato diverso"
        )

    if not _equivalent(old.state, new.state):
        return "modifica diversa di argomenti o oggetto"

    if not _equivalent(old.stdout, new.stdout):
        return "testo stampato diverso"

    return ""


def _equivalent(left: str, right: str) -> bool:
    """Uguali, a meno di errori di arrotondamento nei decimali."""

    if left == right:
        return True

    if _FLOAT.sub("#", left) != _FLOAT.sub("#", right):
        return False

    pairs = zip(_FLOAT.findall(left), _FLOAT.findall(right), strict=True)
    return all(
        abs(float(a) - float(b))
        <= FLOAT_TOLERANCE * max(1.0, abs(float(a)), abs(float(b)))
        for a, b in pairs
    )


def _describe(outcome: Outcome) -> str:
    text = {
        "value": f"restituisce {outcome.value}",
        "raise": f"solleva {outcome.value}: {outcome.message}".rstrip(": "),
        "timeout": "non termina entro il tempo limite",
        "blocked": f"tenta un effetto esterno ({outcome.value})",
        "error": f"interrompe l'esecuzione ({outcome.value})",
    }[outcome.kind]

    if outcome.state:
        text += f"; {outcome.state}"

    if outcome.stdout:
        text += f"; stampa {outcome.stdout!r}"

    return text if len(text) <= 400 else f"{text[:400]}..."


def _run_differs(reference: VersionRun, other: VersionRun) -> bool:
    if other.error:
        return True

    return any(
        index in other.outcomes
        and _difference(outcome, other.outcomes[index])
        for index, outcome in reference.outcomes.items()
    )


def _most_informative(
    cases: list[Case],
    run: VersionRun,
    limit: int,
) -> list[Case]:
    """Prima i casi che restituiscono un valore, poi le eccezioni."""

    if len(cases) <= limit:
        return cases

    def rank(index: int) -> int:
        outcome = run.outcomes.get(index)

        if outcome is None or outcome.kind in ("timeout", "blocked"):
            return 2

        return 0 if outcome.kind == "value" else 1

    order = sorted(range(len(cases)), key=rank)
    # Un quinto resta alle eccezioni: anche quelle sono comportamento.
    reserved = limit // 5
    chosen = order[: limit - reserved]
    failing = [i for i in order if rank(i) == 1 and i not in set(chosen)]
    chosen += failing[:reserved]
    return [cases[index] for index in sorted(chosen)]


def _downgrade_if_uninformative(
    result: FunctionComparison,
    cases: list[Case],
    old_run: VersionRun,
    stable: list[int],
) -> None:
    if result.informative_inputs:
        return

    result.status = "inconclusive"

    if len(stable) < len(old_run.outcomes) / 2:
        result.reason = "il risultato cambia a ogni esecuzione"
    elif any(o.kind == "blocked" for o in old_run.outcomes.values()):
        result.reason = "usa disco, rete o processi: chiamata bloccata"
    elif len(cases) and old_run.outcomes:
        result.reason = "nessun input generato e' accettato dalla funzione"
    else:
        result.reason = "nessun esito leggibile"


def _shrink(
    example: Counterexample,
    differing: Callable[[list[Case]], list[Counterexample]],
) -> Counterexample:
    """Semplifica un valore alla volta finche' la differenza resta."""

    for _ in range(SHRINK_ROUNDS):
        smaller = [
            case
            for case in _simplifications(example.case)
            if case.size < example.case.size
        ]

        if not smaller:
            return example

        same_kind = [
            item
            for item in differing(sorted(smaller, key=lambda c: c.size))
            if item.description == example.description
            # Non degenerare in un caso in cui l'originale gia' falliva.
            and item.before_outcome.kind == example.before_outcome.kind
        ]

        if not same_kind:
            return example

        example = same_kind[0]

    return example


def _simplifications(case: Case) -> list[Case]:
    options = [
        case.model_copy(
            update={"steps": case.steps[:i] + case.steps[i + 1 :]}
        )
        for i in range(len(case.steps))
    ]

    for field in ("args", "ctor_args"):
        values = getattr(case, field)

        for index, text in enumerate(values):
            for simpler in _simpler_values(text):
                changed = [*values[:index], simpler, *values[index + 1 :]]
                options.append(case.model_copy(update={field: changed}))

    for field in ("kwargs", "ctor_kwargs"):
        named = getattr(case, field)

        for key in named:
            rest = {k: v for k, v in named.items() if k != key}
            options.append(case.model_copy(update={field: rest}))

    return options


def _simpler_values(text: str) -> list[str]:
    try:
        value = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return []

    if isinstance(value, bool) or value is None:
        return []

    if isinstance(value, (int, float)):
        kind = type(value)
        return [repr(kind(n)) for n in (0, 1, -1, 2, int(value))]

    if isinstance(value, dict):
        return [
            repr({k: v for k, v in value.items() if k != key})
            for key in value
        ]

    if isinstance(value, (list, tuple, str, bytes)):
        half = len(value) // 2
        drops = [
            value[:i] + value[i + 1 :] for i in range(min(len(value), 12))
        ]
        return [repr(v) for v in (value[:half], value[half:], *drops)]

    return []


def _distinct(examples: list[Counterexample]) -> list[Counterexample]:
    """Un esempio per ogni coppia (cosa cambia, tipo di esito)."""

    kept: dict[tuple[str, str], Counterexample] = {}

    for example in examples:
        key = (example.description, example.after.split(" ")[0])
        kept.setdefault(key, example)

    return list(kept.values())


def _siblings(
    spec: FunctionSpec,
    old: SourceModel,
    new: SourceModel,
) -> list[FunctionSpec]:
    """Metodi che possono preparare un oggetto prima di `spec`."""

    if not spec.class_name or spec.qualname.endswith(".__init__"):
        return []

    return [
        other
        for name, other in old.functions.items()
        if other.class_name == spec.class_name
        and name in new.functions
        and not other.unsupported
        and not name.rsplit(".", 1)[-1].startswith("__")
    ]


def _reachable(name: str, old: SourceModel, new: SourceModel) -> list[str]:
    """`name` e cio' che usa nel modulo: da li' vengono le costanti."""

    found = [name]

    for current in found:
        used = old.references.get(current, set()) | new.references.get(
            current, set()
        )
        found += [
            candidate
            for candidate in {**old.fingerprints, **new.fingerprints}
            if candidate not in found
            and candidate.rsplit(".", 1)[-1] in used
        ]

    return found


def _api_changes(
    old: SourceModel,
    new: SourceModel,
) -> tuple[list[str], list[str]]:
    """Cambiamenti che rompono chi chiama, e aggiunte innocue."""

    breaking = []
    additions = []

    for name, spec in old.functions.items():
        private = name.rsplit(".", 1)[-1].startswith("_")

        if private:
            continue

        if name not in new.functions:
            breaking.append(f"`{name}` non esiste piu'")
            continue

        breaking += _signature_changes(spec, new.functions[name])

    for name in new.functions:
        if name not in old.functions:
            additions.append(f"Nuova funzione, non confrontabile: `{name}`")

    return breaking, additions


def _signature_changes(old: FunctionSpec, new: FunctionSpec) -> list[str]:
    old_names = [p.name for p in old.params]
    new_names = [p.name for p in new.params]
    name = old.qualname
    changes = [
        f"`{name}`: parametro `{param}` rimosso o rinominato"
        for param in old_names
        if param not in new_names
    ]
    changes += [
        f"`{name}`: nuovo parametro obbligatorio `{param.name}`"
        for param in new.params
        if param.name not in old_names and not param.has_default
    ]
    changes += [
        f"`{name}`: `{before.name}` ora e' obbligatorio"
        for before in old.params
        for after in new.params
        if before.name == after.name
        and before.has_default
        and not after.has_default
    ]

    kept = [n for n in new_names if n in old_names]

    if not changes and kept != old_names:
        changes.append(f"`{name}`: ordine dei parametri cambiato")

    return changes


def _required(spec: FunctionSpec) -> int:
    return sum(not param.has_default for param in spec.params)


def _not_compared(name: str, reason: str) -> FunctionComparison:
    return FunctionComparison(
        qualname=name, status="inconclusive", reason=reason
    )


def _overall_status(report: ComparisonReport) -> ComparisonStatus:
    statuses = {result.status for result in report.functions}

    if report.api_changes or "different" in statuses:
        return "different"

    return "inconclusive" if "inconclusive" in statuses else "same"
