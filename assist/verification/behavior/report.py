"""Ricevuta leggibile di un confronto."""

from assist.verification.behavior.models import (
    ComparisonReport,
    FunctionComparison,
)

_HEADLINES = {
    "different": "Il comportamento e' cambiato",
    "same": "Nessuna differenza trovata",
    "inconclusive": "Confronto incompleto",
}


def render_report(report: ComparisonReport) -> str:
    """La ricevuta in Markdown."""

    lines = [
        f"# {_HEADLINES[report.status]}: `{report.target_file}`",
        "",
        f"Confronto tra **{report.before_label}** e "
        f"**{report.after_label}**.",
    ]

    if report.status == "same" and not report.functions:
        lines += ["", "Nessuna funzione e' cambiata nel codice."]

    lines += _section(
        "Cosa si rompe per chi chiama", _bullets(report.api_changes)
    )
    if report.tests_after:
        lines += _section(
            "Test esistenti",
            [
                f"- prima: {report.tests_before}",
                f"- dopo: {report.tests_after}",
            ],
        )

    lines += _section(
        "Differenze", _each(report, "different", _render_difference)
    )
    lines += _section(
        "Nessuna differenza osservata", _each(report, "same", _render_same)
    )
    lines += _section(
        "Non confrontate", _each(report, "inconclusive", _render_skipped)
    )

    if report.unchanged:
        lines += _section(
            "Codice identico",
            [f"{len(report.unchanged)} funzioni non toccate dal cambiamento."],
        )

    lines += _section("Note", _bullets(report.notes))

    if any(f.status == "same" for f in report.functions):
        lines += [
            "",
            "_\"Nessuna differenza osservata\" vale per gli input provati: "
            "non e' una dimostrazione di equivalenza._",
        ]

    return "\n".join(lines)


def _each(report, status, render) -> list[str]:
    return [
        line
        for function in report.functions
        if function.status == status
        for line in render(function)
    ]


def _render_difference(function: FunctionComparison) -> list[str]:
    if not function.counterexamples:
        return [f"### `{function.qualname}`", "", function.reason, ""]

    lines = [
        f"### `{function.qualname}`",
        "",
        f"Diverso su {function.differences} input "
        f"su {function.inputs_run}.",
        "",
    ]

    for example in function.counterexamples:
        lines += [
            "```",
            example.case.render(),
            f"  prima: {example.before}",
            f"  dopo:  {example.after}",
            "```",
            "",
        ]

    return lines


def _render_same(function: FunctionComparison) -> list[str]:
    text = (
        f"- `{function.qualname}`: {function.inputs_run} input, "
        f"{function.informative_inputs} con un risultato"
    )

    if function.probes_total:
        text += (
            f"; gli stessi input scoprono {function.probes_detected} "
            f"errori inseriti apposta su {function.probes_total}"
        )

        if function.probes_detected * 2 < function.probes_total:
            text += " (**prova debole**)"

    return [text + "."]


def _render_skipped(function: FunctionComparison) -> list[str]:
    return [f"- `{function.qualname}`: {function.reason}."]


def _bullets(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items]


def _section(title: str, body: list[str]) -> list[str]:
    return ["", f"## {title}", "", *body] if body else []
