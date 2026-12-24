"""Punto d'ingresso di `assist prove`: raccoglie le due versioni,
esegue i test esistenti e il confronto, produce la ricevuta."""

import re
from pathlib import Path

from pydantic import BaseModel

from assist.utils.safe_text import safe_read_text
from assist.verification.behavior.comparator import BehaviorComparator
from assist.verification.behavior.git_source import read_from_git
from assist.verification.behavior.models import ComparisonReport
from assist.verification.behavior.regression_test import (
    render_regression_test,
)
from assist.verification.behavior.report import render_report
from assist.verification.docker_sandbox import make_sandbox
from assist.verification.project_layout import ProjectLayout, resolve_layout
from assist.verification.sandbox import SandboxRunner
from assist.verification.test_discovery import TestDiscovery

SANDBOX_TIMEOUT_SECONDS = 60
_EXIT_CODES = {"same": 0, "different": 1, "inconclusive": 2}
_SUMMARY = re.compile(r"\d+ (?:passed|failed|errors?)\b[^\n=]*")


class Proof(BaseModel):
    report: ComparisonReport
    markdown: str
    regression_test: str
    exit_code: int


class RefactorProver:
    def __init__(
        self,
        use_docker: bool = False,
        inputs_per_function: int = 200,
        max_probes: int = 12,
        sandbox: SandboxRunner | None = None,
    ) -> None:
        self.sandbox = sandbox or make_sandbox(
            timeout_seconds=SANDBOX_TIMEOUT_SECONDS, prefer_docker=use_docker
        )
        self.comparator = BehaviorComparator(
            self.sandbox,
            inputs_per_function=inputs_per_function,
            max_probes=max_probes,
        )

    def prove(
        self,
        target: Path,
        against: str = "HEAD",
        old_path: Path | None = None,
        tests_path: Path | None = None,
    ) -> Proof:
        """Confronta `target` con `old_path` o con la versione git."""

        after = safe_read_text(target)

        if old_path is not None:
            before, before_label = safe_read_text(old_path), str(old_path)
        else:
            before, before_label = read_from_git(target, against), against

        found = tests_path or TestDiscovery().find_tests(str(target))
        layout = resolve_layout(target, found)
        report = self.comparator.compare(
            before,
            after,
            layout,
            before_label=before_label,
            after_label=str(target),
        )

        if found is not None and before != after:
            self._run_existing_tests(
                before, after, layout, safe_read_text(found), report
            )

        return Proof(
            report=report,
            markdown=render_report(report),
            regression_test=render_regression_test(
                report, layout.import_name
            ),
            exit_code=_EXIT_CODES[report.status],
        )

    def _run_existing_tests(
        self,
        before: str,
        after: str,
        layout: ProjectLayout,
        test_source: str,
        report: ComparisonReport,
    ) -> None:
        passed_before, report.tests_before = self._run_tests(
            before, layout, test_source
        )
        passed_after, report.tests_after = self._run_tests(
            after, layout, test_source
        )

        if passed_before and not passed_after:
            report.status = "different"

    def _run_tests(
        self,
        source: str,
        layout: ProjectLayout,
        test_source: str,
    ) -> tuple[bool, str]:
        result = self.sandbox.run_pytest(
            files={
                **layout.extra_files,
                layout.module_path: source,
                layout.test_path: test_source,
            },
            extra_args=[
                "-q",
                "--no-header",
                "-p",
                "no:cacheprovider",
                layout.test_path,
            ],
        )

        if result.timed_out:
            return False, "tempo scaduto"

        summaries = _SUMMARY.findall(result.stdout)
        fallback = f"non eseguiti (pytest: codice {result.exit_code})"
        return result.ok, summaries[-1].strip() if summaries else fallback
