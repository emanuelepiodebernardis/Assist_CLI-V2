"""Esegue i casi su una versione del modulo, dentro la sandbox."""

import json
from collections import Counter
from pathlib import Path

from pydantic import BaseModel, Field

from assist.verification.behavior import harness
from assist.verification.behavior.models import Case, Outcome
from assist.verification.project_layout import ProjectLayout
from assist.verification.sandbox import SandboxRunner

CASE_TIMEOUT_SECONDS = 1.0
IMPORT_TIMEOUT_SECONDS = 30.0
# Timeout tollerati per funzione prima di rinunciare agli altri casi.
MAX_TIMEOUTS = 2

_ENTRY = "_assist_harness.py"


class VersionRun(BaseModel):
    """Esiti di una versione; `error` se il modulo non si carica."""

    outcomes: dict[int, Outcome] = Field(default_factory=dict)
    error: str = ""
    import_failed: bool = False


class CaseRunner:
    def __init__(self, sandbox: SandboxRunner, layout: ProjectLayout) -> None:
        self.sandbox = sandbox
        self.layout = layout
        self.harness_source = Path(harness.__file__).read_text(
            encoding="utf-8"
        )

    def run(self, source: str, cases: list[Case]) -> VersionRun:
        """Esegue i casi di una sola funzione."""

        return self.run_many(source, {"": cases})[""]

    def run_many(
        self,
        source: str,
        plans: dict[str, list[Case]],
    ) -> dict[str, VersionRun]:
        """Esegue i casi di piu' funzioni in un solo processo.

        Un timeout chiude il processo: si riparte dal caso successivo e,
        alla seconda volta, dalla funzione successiva.
        """

        runs = {name: VersionRun() for name in plans}
        owners = [
            (name, index)
            for name, cases in plans.items()
            for index in range(len(cases))
        ]
        flat = [case for cases in plans.values() for case in cases]
        timeouts: Counter[str] = Counter()
        start = 0

        while start < len(flat):
            result = self._run_from(source, flat, start)

            if result.import_failed:
                for run in runs.values():
                    run.error = result.error
                break

            if not result.outcomes:
                # Il processo e' morto sul primo caso: si conta come un
                # timeout, senza perdere i casi degli altri.
                result.outcomes[start] = Outcome(
                    kind="error", value=result.error or "processo terminato"
                )
                timeouts[owners[start][0]] += 1

            for position, outcome in result.outcomes.items():
                name, index = owners[position]
                runs[name].outcomes[index] = outcome
                timeouts[name] += outcome.kind == "timeout"

            last = owners[max(result.outcomes)][0]
            start = max(result.outcomes) + 1

            if timeouts[last] >= MAX_TIMEOUTS:
                while start < len(flat) and owners[start][0] == last:
                    start += 1

        return runs

    def import_error(self, source: str) -> str:
        """Perche' il modulo non si carica, o stringa vuota."""

        return self._run_from(source, [], 0).error

    def _run_from(
        self,
        source: str,
        cases: list[Case],
        start: int,
    ) -> VersionRun:
        job = {
            "root": ".",
            "module": self.layout.import_name,
            "start": start,
            "case_timeout": CASE_TIMEOUT_SECONDS,
            "import_timeout": IMPORT_TIMEOUT_SECONDS,
            "cases": [case.model_dump() for case in cases],
        }
        output: list[str] = []
        result = self.sandbox.run_script(
            files={
                **self.layout.extra_files,
                self.layout.module_path: source,
                _ENTRY: self.harness_source,
                harness.CASES_FILE: json.dumps(job),
            },
            entry=_ENTRY,
            output_name=harness.RESULTS_FILE,
            output_out=output,
        )
        run = _parse(output[0] if output else "")

        if not result.ok and not run.outcomes and not run.error:
            detail = result.stderr.strip().splitlines()[-1:]
            run.error = detail[0] if detail else "nessun esito prodotto"

        return run


def _parse(output: str) -> VersionRun:
    run = VersionRun()

    for line in output.splitlines():
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            # Riga troncata: il processo e' stato interrotto mentre scriveva.
            continue

        index = data.pop("index")
        outcome = Outcome(**data)

        if index < 0:
            run.error = outcome.value
            run.import_failed = True
        else:
            run.outcomes[index] = outcome

    return run
