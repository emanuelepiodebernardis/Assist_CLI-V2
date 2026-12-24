"""Pipeline di verifica (Proof Engine v1).

Flusso:
  1. lettura + check sintassi (AST)
  2. analisi semantica (riusa SemanticAnalyzer esistente)
  3. run dei test esistenti in sandbox (se presenti)
  4. generazione test boundary con modello FAST
  5. run dei test boundary in sandbox
  6. mutation testing sui test disponibili
  7. verdetto: status deterministico + spiegazione/fix dal modello STRONG
"""

import ast
import re
from pathlib import Path

from assist.core.semantic_analyzer import SemanticAnalyzer
from assist.llm.base import LLMClient
from assist.schemas.models import SemanticAnalysis
from assist.utils.safe_text import safe_read_text
from assist.verification.boundary_agent import BoundaryTestAgent
from assist.verification.coverage_map import build_coverage_map
from assist.verification.docker_sandbox import make_sandbox
from assist.verification.evidence import (
    EvidenceBundle,
    MutationReport,
    SandboxResult,
    TestRunEvidence,
    VerificationOutput,
)
from assist.verification.fix_loop import ValidatedFixLoop
from assist.verification.judge import EvidenceJudge
from assist.verification.mutation import MutationEngine
from assist.verification.project_layout import ProjectLayout, resolve_layout
from assist.verification.property_agent import PropertyTestAgent
from assist.verification.pytest_report import parse_junit_xml
from assist.verification.test_discovery import TestDiscovery
from assist.verification.ts_deps import TsDependencyCollector
from assist.verification.ts_fix_loop import TsValidatedFixLoop
from assist.verification.ts_runner import (
    TsSandboxRunner,
    ts_available,
    vitest_report_to_evidence,
)
from assist.verification.ts_test_agents import (
    TsBoundaryTestAgent,
    TsPropertyTestAgent,
)

_PYTEST_SUMMARY = re.compile(r"(\d+) (?:failed|error)", re.IGNORECASE)
_PYTEST_COLLECTED = re.compile(r"(\d+) (?:passed|failed|error)")
_MISSING_MODULE = re.compile(r"No module named ['\"]([\w.]+)['\"]")

# Codici di uscita di pytest che non parlano del codice sotto test.
_PYTEST_INFRA_EXITS = {
    3: "errore interno di pytest",
    4: "pytest avviato con argomenti non validi",
    5: "nessun test raccolto",
}


class VerificationPipeline:
    def __init__(
        self,
        fast_llm: LLMClient,
        strong_llm: LLMClient,
        sandbox_timeout: int = 30,
        mutation_threshold: float = 0.60,
        max_mutants: int = 40,
        generate_boundary_tests: bool = True,
        max_fix_iterations: int = 3,
        audience: str = "dev",
        use_docker: bool = False,
        max_input_chars: int = 24000,
        generated_tests_can_fail: bool = False,
    ) -> None:
        self.sandbox = make_sandbox(
            timeout_seconds=sandbox_timeout,
            prefer_docker=use_docker,
        )
        self.boundary_agent = BoundaryTestAgent(llm=fast_llm)
        self.property_agent = PropertyTestAgent(llm=fast_llm)
        self.ts_boundary_agent = TsBoundaryTestAgent(llm=fast_llm)
        self.ts_property_agent = TsPropertyTestAgent(llm=fast_llm)
        self.mutation_engine = MutationEngine(
            sandbox=self.sandbox,
            max_mutants=max_mutants,
        )
        self.judge = EvidenceJudge(
            llm=strong_llm,
            mutation_threshold=mutation_threshold,
            audience=audience,
            max_input_chars=max_input_chars,
            generated_tests_can_fail=generated_tests_can_fail,
        )
        self.fix_loop = ValidatedFixLoop(
            llm=strong_llm,
            sandbox=self.sandbox,
            max_iterations=max_fix_iterations,
        )
        self._strong_llm = strong_llm
        self.max_fix_iterations = max_fix_iterations
        self.generate_boundary_tests = generate_boundary_tests

    def run(
        self,
        file_path: str,
        tests_path: str | None = None,
        target_lines: set[int] | None = None,
    ) -> VerificationOutput:
        target = Path(file_path)

        if target.suffix in (".ts", ".tsx", ".mts", ".js", ".mjs"):
            return self._run_typescript(target, tests_path)

        source = safe_read_text(target)
        module_name = target.stem

        evidence = EvidenceBundle(
            target_file=str(target),
            module_name=module_name,
        )

        # 1. Sintassi
        try:
            ast.parse(source)
        except SyntaxError as exc:
            evidence.syntax_ok = False
            evidence.syntax_error = f"riga {exc.lineno}: {exc.msg}"
            verdict = self.judge.judge(evidence, source)
            return VerificationOutput(
                verdict=verdict,
                evidence=evidence,
                report_markdown=self._render_report(evidence, verdict),
            )

        # 2. Analisi semantica
        semantic: SemanticAnalysis | None = None
        try:
            semantic = SemanticAnalyzer().analyze_file(str(target))
        except Exception as exc:  # analisi best-effort
            evidence.notes.append(f"Analisi semantica saltata: {exc}")

        # 2b. Auto-discovery dei test se non indicati
        if tests_path is None:
            discovered = TestDiscovery().find_tests(str(target))
            if discovered:
                tests_path = discovered
                evidence.discovered_tests_path = discovered
                evidence.notes.append(
                    f"Test scoperti automaticamente: {discovered}"
                )

        if tests_path and not Path(tests_path).exists():
            evidence.notes.append(
                f"File di test indicato ma non trovato: {tests_path}"
            )
            tests_path = None

        # 2c. Struttura del progetto (package, conftest, dipendenze)
        layout = self._resolve_layout(target, tests_path, evidence)
        deps = layout.extra_files
        module_key = layout.module_key

        # 3. Test esistenti
        existing_test_source = ""
        if tests_path:
            existing_test_source = safe_read_text(Path(tests_path))
            evidence.baseline_tests = self._run_tests(
                source, module_key, existing_test_source,
                "baseline", deps, layout.test_path,
            )

            if evidence.baseline_tests.infra_error:
                return self._finish(evidence, source)

        # 4-5. Test boundary generati dal modello fast
        boundary_source = ""
        if self.generate_boundary_tests:
            boundary_source = self.boundary_agent.generate(
                source=source,
                module_name=layout.import_name,
                semantic=semantic,
            )

            if boundary_source:
                evidence.boundary_tests_source = boundary_source
                evidence.boundary_tests = self._run_tests(
                    source, module_name, boundary_source,
                    "boundary", deps,
                )

                # Quarantena flaky: un fallimento va confermato da un
                # secondo run identico. Esiti diversi = test instabili,
                # esclusi dal verdetto e dal mutation testing.
                if not evidence.boundary_tests.passed:
                    rerun = self._run_tests(
                        source, module_name, boundary_source,
                        "boundary", deps,
                    )

                    if rerun.passed:
                        evidence.notes.append(
                            "Test boundary instabili (flaky): esito "
                            "diverso tra due run identici — messi in "
                            "quarantena, esclusi dal verdetto."
                        )
                        evidence.boundary_tests = None
                        boundary_source = ""
            else:
                evidence.notes.append(
                    "Generazione test boundary non riuscita "
                    "(output del modello non valido)."
                )

        # 5b. Property-based testing (terza evidenza, Hypothesis)
        property_source = ""
        if self.generate_boundary_tests:
            raw_props = self.property_agent.generate(
                source=source,
                module_name=layout.import_name,
                semantic=semantic,
            )

            if raw_props:
                property_source = PropertyTestAgent.harden(
                    raw_props, self.property_agent.max_examples
                )
                evidence.property_tests_source = property_source
                evidence.property_tests = self._run_tests(
                    source, module_name, property_source,
                    "property", deps,
                )

                # Quarantena flaky come per i boundary
                if not evidence.property_tests.passed:
                    rerun = self._run_tests(
                        source, module_name, property_source,
                        "property", deps,
                    )

                    if rerun.passed:
                        evidence.notes.append(
                            "Property test instabili (flaky): esclusi "
                            "dal verdetto."
                        )
                        evidence.property_tests = None
                        property_source = ""

        # 6. Mutation testing con tutti i test verdi disponibili. Un test
        #    gia' rosso "ucciderebbe" ogni mutante: va escluso.
        green_tests = {
            path: test_source
            for path, test_source, run in (
                (
                    layout.test_path,
                    existing_test_source,
                    evidence.baseline_tests,
                ),
                (
                    _generated_test_name("boundary", module_key),
                    boundary_source,
                    evidence.boundary_tests,
                ),
                (
                    _generated_test_name("property", module_key),
                    property_source,
                    evidence.property_tests,
                ),
            )
            if test_source and run is not None and run.passed
        }
        baseline_red = (
            evidence.baseline_tests is not None
            and not evidence.baseline_tests.passed
        )

        if baseline_red:
            evidence.mutation = MutationReport(
                skipped_reason=(
                    "I test esistenti falliscono gia' sul codice "
                    "originale: prima vanno resi verdi."
                )
            )
        elif green_tests:
            test_paths = list(green_tests)
            main_test = test_paths[0]
            mutation_files = {
                **deps,
                **{p: green_tests[p] for p in test_paths[1:]},
            }

            # Per-test coverage: contro ogni mutante solo i test che
            # coprono la riga mutata (riduzione 50-80% del tempo).
            cov_map = build_coverage_map(
                source=source,
                module_name=module_key,
                test_source=green_tests[main_test],
                test_file_name=main_test,
                sandbox=self.sandbox,
                extra_files=mutation_files,
                test_paths=test_paths,
            )

            evidence.mutation = self.mutation_engine.run(
                source=source,
                module_name=module_key,
                test_source=green_tests[main_test],
                test_file_name=main_test,
                target_lines=target_lines,
                extra_files=mutation_files,
                coverage_map=cov_map if cov_map.available else None,
                test_paths=test_paths,
            )
        else:
            evidence.mutation = MutationReport(
                skipped_reason="Nessun test verde disponibile."
            )

        # 7. Verdetto
        verdict = self.judge.judge(evidence, source)

        # 8. Fix loop validato: il fix e' accettato solo se i test
        #    rossi diventano verdi in sandbox.
        verdict = self._try_validated_fix(
            verdict=verdict,
            evidence=evidence,
            source=source,
            layout=layout,
            existing_test_source=existing_test_source,
            boundary_source=boundary_source,
        )

        return VerificationOutput(
            verdict=verdict,
            evidence=evidence,
            report_markdown=self._render_report(evidence, verdict),
        )

    def _resolve_layout(
        self,
        target: Path,
        tests_path: str | None,
        evidence: EvidenceBundle,
    ) -> ProjectLayout:
        """Calcola il layout di sandbox e lo annota nelle evidenze."""

        layout = resolve_layout(target, tests_path)
        evidence.notes.extend(layout.notes)

        if layout.extra_files:
            evidence.dependencies = sorted(layout.extra_files)
            evidence.notes.append(
                "Sandbox multi-file: inclusi "
                f"{len(layout.extra_files)} file del progetto."
            )

        return layout

    def _finish(
        self,
        evidence: EvidenceBundle,
        source: str,
    ) -> VerificationOutput:
        """Chiude la verifica con le evidenze raccolte fin qui."""

        verdict = self.judge.judge(evidence, source)

        return VerificationOutput(
            verdict=verdict,
            evidence=evidence,
            report_markdown=self._render_report(evidence, verdict),
        )

    def _run_typescript(
        self,
        target: Path,
        tests_path: str | None,
    ) -> VerificationOutput:
        """Flusso TypeScript/JavaScript: vitest + fast-check in
        sandbox Node. Il judge e il report sono gli stessi del
        flusso Python (le evidenze sono language-agnostic).

        Non ancora coperti per TS: dipendenze locali multi-file,
        mutation testing su file singolo (serve un progetto Stryker,
        vedi docs/typescript.md) e fix loop validato.
        """

        source = safe_read_text(target)
        module_name = target.stem

        evidence = EvidenceBundle(
            target_file=str(target),
            module_name=module_name,
        )

        if not ts_available():
            evidence.notes.append(
                "Runtime TypeScript non disponibile (serve node e il "
                "template vitest: vedi docs/typescript.md)."
            )
            verdict = self.judge.judge(evidence, source)
            return VerificationOutput(
                verdict=verdict,
                evidence=evidence,
                report_markdown=self._render_report(evidence, verdict),
            )

        runner = TsSandboxRunner(
            timeout_seconds=self.sandbox.timeout_seconds
        )

        module_file = target.name

        # Dipendenze locali (import relativi) nella sandbox
        ts_deps: dict[str, str] = {}
        try:
            ts_deps = TsDependencyCollector().collect(target)
        except Exception as exc:
            evidence.notes.append(
                f"Raccolta dipendenze TS saltata: {exc}"
            )

        if ts_deps:
            evidence.dependencies = sorted(ts_deps)
            evidence.notes.append(
                f"Sandbox multi-file: incluse {len(ts_deps)} "
                "dipendenze locali."
            )

        # Test esistenti: espliciti o auto-discovery TS
        if tests_path is None:
            for pattern in (
                f"{module_name}.test{target.suffix}",
                f"{module_name}.spec{target.suffix}",
            ):
                candidate = target.parent / pattern
                if candidate.exists():
                    tests_path = str(candidate)
                    evidence.discovered_tests_path = tests_path
                    evidence.notes.append(
                        f"Test scoperti automaticamente: {tests_path}"
                    )
                    break

        if tests_path and Path(tests_path).exists():
            test_source = safe_read_text(Path(tests_path))

            result, report = runner.run_vitest(
                files={
                    module_file: source,
                    Path(tests_path).name: test_source,
                    **ts_deps,
                },
            )

            evidence.baseline_tests = vitest_report_to_evidence(
                report, result, "baseline"
            )

        # Boundary + property generati (modello fast)
        if self.generate_boundary_tests:
            boundary_source = self.ts_boundary_agent.generate(
                source=source, module_name=module_name
            )

            if boundary_source:
                evidence.boundary_tests_source = boundary_source

                result, report = runner.run_vitest(
                    files={
                        module_file: source,
                        f"{module_name}.boundary.test.ts": (
                            boundary_source
                        ),
                        **ts_deps,
                    },
                )

                evidence.boundary_tests = vitest_report_to_evidence(
                    report, result, "boundary"
                )

            raw_props = self.ts_property_agent.generate(
                source=source, module_name=module_name
            )

            if raw_props:
                props = TsPropertyTestAgent.harden(
                    raw_props, self.ts_property_agent.num_runs
                )
                evidence.property_tests_source = props

                result, report = runner.run_vitest(
                    files={
                        module_file: source,
                        f"{module_name}.property.test.ts": props,
                        **ts_deps,
                    },
                )

                evidence.property_tests = vitest_report_to_evidence(
                    report, result, "property"
                )

        from assist.verification.evidence import MutationReport

        evidence.mutation = MutationReport(
            skipped_reason=(
                "Mutation testing TS su file singolo non supportato: "
                "usa un progetto con StrykerJS configurato "
                "(docs/typescript.md)."
            )
        )

        verdict = self.judge.judge(evidence, source)

        # Fix loop validato TS: accettato solo se vitest passa.
        if verdict.status == "fail":
            failing_files: dict[str, str] = {}
            failure_summary = ""

            for run, name, src in (
                (
                    evidence.baseline_tests,
                    Path(tests_path).name if tests_path else "",
                    None,
                ),
                (
                    evidence.boundary_tests,
                    f"{module_name}.boundary.test.ts",
                    evidence.boundary_tests_source,
                ),
                (
                    evidence.property_tests,
                    f"{module_name}.property.test.ts",
                    evidence.property_tests_source,
                ),
            ):
                if run is not None and not run.passed and name:
                    content = (
                        src
                        if src
                        else safe_read_text(Path(tests_path))
                    )
                    failing_files[name] = content
                    failure_summary = run.failure_summary
                    break

            if failing_files:
                loop = TsValidatedFixLoop(
                    llm=self._strong_llm,
                    runner=runner,
                    max_iterations=self.max_fix_iterations,
                )

                result = loop.run(
                    source=source,
                    module_file=module_file,
                    test_files=failing_files,
                    failure_summary=failure_summary,
                    extra_files=ts_deps,
                    initial_fix=verdict.proposed_fix,
                )

                if result.success:
                    verdict.proposed_fix = result.validated_fix
                    verdict.fix_validated = True
                    verdict.reasons.append(
                        "Fix validato in sandbox (vitest) al "
                        f"tentativo {result.iterations_used}."
                    )
                else:
                    evidence.notes.append(
                        "Nessun fix TS validato entro "
                        f"{self.max_fix_iterations} tentativi."
                    )

        self.sandbox.runs += runner.runs  # telemetria unificata

        return VerificationOutput(
            verdict=verdict,
            evidence=evidence,
            report_markdown=self._render_report(evidence, verdict),
        )

    def _try_validated_fix(
        self,
        verdict,
        evidence: EvidenceBundle,
        source: str,
        layout: ProjectLayout,
        existing_test_source: str,
        boundary_source: str,
    ):
        """Se il verdetto e' fail per test rossi, tenta un fix e lo
        accetta solo dopo il pass dei test in sandbox."""

        if verdict.status != "fail":
            return verdict

        failing_source = ""
        failure_summary = ""
        test_path = ""

        if (
            evidence.baseline_tests is not None
            and not evidence.baseline_tests.passed
        ):
            failing_source = existing_test_source
            test_path = layout.test_path
            failure_summary = evidence.baseline_tests.failure_summary
        elif (
            evidence.boundary_tests is not None
            and not evidence.boundary_tests.passed
        ):
            failing_source = boundary_source
            test_path = _generated_test_name("boundary", layout.module_key)
            failure_summary = evidence.boundary_tests.failure_summary

        if not failing_source:
            return verdict

        result = self.fix_loop.run(
            source=source,
            module_name=layout.module_key,
            test_source=failing_source,
            failure_summary=failure_summary,
            extra_files=layout.extra_files,
            initial_fix=verdict.proposed_fix,
            test_path=test_path,
        )

        if result.success:
            verdict.proposed_fix = result.validated_fix
            verdict.fix_validated = True
            verdict.reasons.append(
                "Fix validato in sandbox al tentativo "
                f"{result.iterations_used}: i test falliti ora passano."
            )
        else:
            evidence.notes.append(
                "Nessun fix validato entro "
                f"{self.fix_loop.max_iterations} tentativi."
            )

        return verdict

    def _run_tests(
        self,
        source: str,
        module_name: str,
        test_source: str,
        label: str,
        extra_files: dict[str, str] | None = None,
        test_path: str = "",
    ) -> TestRunEvidence:
        junit_out: list[str] = []
        test_path = test_path or _generated_test_name(label, module_name)

        result = self.sandbox.run_pytest(
            files={
                f"{module_name}.py": source,
                test_path: test_source,
                **(extra_files or {}),
            },
            extra_args=[
                "-q",
                "--no-header",
                "-p",
                "no:cacheprovider",
                test_path,
            ],
            collect_report=True,
            junit_xml_out=junit_out,
        )

        report = parse_junit_xml(junit_out[0] if junit_out else "")

        if report.parse_ok and report.total > 0:
            collected = report.total
            failed = report.failed + report.errors
            failure_summary = "\n".join(
                f"{case.classname}::{case.name}: {case.message}"
                for case in report.cases
                if case.outcome in ("failed", "error")
            )[:2000]
        else:
            # fallback: parsing a regex dell'output testuale
            output = result.stdout + "\n" + result.stderr

            failed = 0
            for match in _PYTEST_SUMMARY.finditer(output):
                failed += int(match.group(1))

            collected = sum(
                int(m.group(1))
                for m in _PYTEST_COLLECTED.finditer(output)
            )

            failure_summary = ""
            if not result.ok:
                failure_summary = _extract_failures(output)

        return TestRunEvidence(
            label=label,
            passed=result.ok,
            tests_collected=collected,
            tests_failed=failed,
            failure_summary=failure_summary,
            infra_error=_infra_error(result, collected, module_name),
            sandbox=result,
        )

    @staticmethod
    def _render_report(evidence, verdict) -> str:
        icon = {
            "pass": "PASS",
            "warn": "WARN",
            "fail": "FAIL",
            "error": "NON VERIFICABILE",
        }[verdict.status]

        lines = [
            f"# Verifica: {evidence.target_file}",
            "",
            f"**Verdetto: {icon}**",
            "",
            "## Evidenze",
            "",
        ]

        for reason in verdict.reasons:
            lines.append(f"- {reason}")

        if evidence.mutation and evidence.mutation.surviving_mutants:
            lines += ["", "## Mutanti sopravvissuti (test-bugia)", ""]
            for mr in evidence.mutation.surviving_mutants[:10]:
                lines.append(
                    f"- riga {mr.mutant.lineno}: {mr.mutant.description} "
                    f"— `{mr.mutant.original_snippet}`"
                )

        if verdict.explanation:
            lines += ["", "## Spiegazione", "", verdict.explanation]

        if verdict.proposed_fix:
            fix_title = (
                "## Fix validato in sandbox"
                if verdict.fix_validated
                else "## Fix proposto (non validato)"
            )
            lines += [
                "",
                fix_title,
                "",
                "```python",
                verdict.proposed_fix,
                "```",
            ]

        return "\n".join(lines)


def _generated_test_name(label: str, module_name: str) -> str:
    return f"test_{label}_{module_name.replace('/', '_')}.py"


def _infra_error(
    result: SandboxResult,
    collected: int,
    module_name: str,
) -> str:
    """Perche' i test non sono partiti, o stringa vuota se l'esito
    parla davvero del codice sotto verifica."""

    if result.ok or result.timed_out:
        return ""

    if result.exit_code in _PYTEST_INFRA_EXITS:
        return _PYTEST_INFRA_EXITS[result.exit_code]

    output = result.stdout + "\n" + result.stderr

    if result.exit_code == 2 or collected == 0:
        own_package = module_name.split("/")[0]

        for match in _MISSING_MODULE.finditer(output):
            missing = match.group(1)

            if missing.split(".")[0] != own_package:
                return f"manca il modulo '{missing}'"

    if collected == 0 and result.exit_code != 2:
        last_line = output.strip().splitlines()[-1:] or ["nessun output"]
        return f"pytest non si avvia: {last_line[0][:200]}"

    return ""


def _extract_failures(output: str) -> str:
    """Estrae la sezione FAILURES/short summary dall'output pytest."""

    for marker in ("=========================== short test summary", "FAILURES"):
        idx = output.find(marker)
        if idx != -1:
            return output[idx : idx + 2000]

    return output[-2000:]
