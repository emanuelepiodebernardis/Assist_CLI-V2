"""Contratti dati del confronto di comportamento."""

from typing import Literal

from pydantic import BaseModel, Field

# "same" significa solo "nessuna differenza osservata", mai "equivalente".
ComparisonStatus = Literal["different", "same", "inconclusive"]


class ParamSpec(BaseModel):
    """Un parametro: `types` sono espressioni di tipo candidate."""

    name: str
    types: list[str]
    keyword_only: bool = False
    has_default: bool = False


class FunctionSpec(BaseModel):
    """Una funzione (o un metodo) da confrontare."""

    qualname: str
    lineno: int
    end_lineno: int
    params: list[ParamSpec] = Field(default_factory=list)
    class_name: str = ""
    ctor_params: list[ParamSpec] = Field(default_factory=list)
    unsupported: str = ""


class Step(BaseModel):
    """Una chiamata che prepara l'oggetto prima di quella osservata."""

    method: str
    args: list[str] = Field(default_factory=list)
    kwargs: dict[str, str] = Field(default_factory=dict)


class Case(BaseModel):
    """Una chiamata. I valori sono letterali Python in forma testuale."""

    qualname: str
    class_name: str = ""
    args: list[str] = Field(default_factory=list)
    kwargs: dict[str, str] = Field(default_factory=dict)
    ctor_args: list[str] = Field(default_factory=list)
    ctor_kwargs: dict[str, str] = Field(default_factory=dict)
    steps: list[Step] = Field(default_factory=list)

    @property
    def size(self) -> int:
        values = [
            *self.args,
            *self.kwargs.values(),
            *self.ctor_args,
            *self.ctor_kwargs.values(),
        ]
        steps = sum(len(_render_step(step)) for step in self.steps)
        return sum(map(len, values)) + steps

    def render(self) -> str:
        """La chiamata come si scriverebbe nel codice."""

        setup, call = self.render_parts()
        return "; ".join([*setup, call])

    def render_parts(self) -> tuple[list[str], str]:
        """Istruzioni di preparazione e chiamata osservata."""

        call = _render_args(self.args, self.kwargs)

        if not self.class_name:
            return [], f"{self.qualname}({call})"

        ctor = _render_args(self.ctor_args, self.ctor_kwargs)
        instance = f"{self.class_name}({ctor})"
        method = self.qualname.rsplit(".", 1)[-1]

        if method == "__init__":
            return [], instance

        if not self.steps:
            return [], f"{instance}.{method}({call})"

        setup = [f"obj = {instance}"]
        setup += [f"obj.{_render_step(step)}" for step in self.steps]
        return setup, f"obj.{method}({call})"


class Outcome(BaseModel):
    """Cosa e' successo eseguendo un caso.

    kind: value | raise | timeout | blocked | error
    """

    kind: str
    value: str = ""
    literal: bool = False
    state: str = ""
    stdout: str = ""
    message: str = ""


class Counterexample(BaseModel):
    """Un input su cui le due versioni si comportano diversamente."""

    case: Case
    description: str
    before: str
    after: str
    before_outcome: Outcome


class FunctionComparison(BaseModel):
    qualname: str
    status: ComparisonStatus
    inputs_run: int = 0
    # Input su cui almeno una versione ha restituito un valore: gli
    # altri sollevano la stessa eccezione in entrambe e provano poco.
    informative_inputs: int = 0
    differences: int = 0
    counterexamples: list[Counterexample] = Field(default_factory=list)
    # Sensibilita': alterazioni artificiali notate dagli stessi input.
    probes_total: int = 0
    probes_detected: int = 0
    reason: str = ""


class ComparisonReport(BaseModel):
    """La ricevuta completa del confronto."""

    target_file: str
    before_label: str
    after_label: str
    status: ComparisonStatus
    api_changes: list[str] = Field(default_factory=list)
    functions: list[FunctionComparison] = Field(default_factory=list)
    unchanged: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    # Esito dei test esistenti sulle due versioni ("" = non trovati).
    tests_before: str = ""
    tests_after: str = ""


def _render_step(step: Step) -> str:
    return f"{step.method}({_render_args(step.args, step.kwargs)})"


def _render_args(args: list[str], kwargs: dict[str, str]) -> str:
    return ", ".join([*args, *(f"{k}={v}" for k, v in kwargs.items())])
