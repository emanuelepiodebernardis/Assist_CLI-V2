"""`assist prove` ed `assist verify` su un progetto a pacchetti."""

import json
import os
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from assist.cli.main import app
from assist.llm.null_client import NullLLMClient
from assist.verification.hook_event import verify_edited_file
from assist.verification.hook_install import install_pre_commit
from assist.verification.pipeline import VerificationPipeline

MODULE = """from .rates import RATE


def net(amount: int) -> float:
    if amount >= 40:
        return amount * (1 - RATE)
    return float(amount)
"""

TESTS = """import pytest
from shop.billing.price import net


def test_net(high):
    assert net(high) == 90.0


def test_edge():
    assert net(40) == 36.0
    assert net(39) == 39.0
"""


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Progetto con layout `src/`, import relativi e conftest."""

    files = {
        "pyproject.toml": "[project]\nname = 'shop'\n",
        "src/shop/__init__.py": "",
        "src/shop/billing/__init__.py": "",
        "src/shop/billing/rates.py": "RATE = 0.1\n",
        "src/shop/billing/price.py": MODULE,
        "tests/conftest.py": (
            "import pytest\n\n\n@pytest.fixture\ndef high():\n    return 100\n"
        ),
        "tests/test_price.py": TESTS,
    }

    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    git = [
        "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
        "-c", "commit.gpgsign=false",
    ]
    env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1"}

    for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "x"]):
        subprocess.run([*git, *args], cwd=tmp_path, check=True, env=env)

    return tmp_path


def _target(project: Path) -> Path:
    return project / "src" / "shop" / "billing" / "price.py"


def test_verify_package_with_relative_imports(project: Path) -> None:
    result = VerificationPipeline(
        fast_llm=NullLLMClient(), strong_llm=NullLLMClient(), max_mutants=6
    ).run(file_path=str(_target(project)))

    assert result.verdict.status == "pass", result.report_markdown
    assert result.evidence.baseline_tests.tests_collected == 2
    assert result.evidence.mutation.total_mutants > 0


def test_prove_reports_change_and_writes_test(project: Path) -> None:
    target = _target(project)
    target.write_text(MODULE.replace(">= 40", "> 40"), encoding="utf-8")
    regression = project / "tests" / "test_regression.py"

    result = CliRunner().invoke(
        app,
        ["prove", str(target), "--format", "json",
         "--write-test", str(regression)],
    )

    assert result.exit_code == 1, result.output
    report = json.loads(result.stdout)
    example = report["functions"][0]["counterexamples"][0]
    assert example["case"]["args"] == ["40"]
    assert report["tests_before"].startswith("2 passed")
    assert report["tests_after"].startswith("1 failed")
    assert "net(40) == pytest.approx(36.0)" in regression.read_text(
        encoding="utf-8"
    )


def test_prove_same_behavior(project: Path) -> None:
    target = _target(project)
    target.write_text(
        MODULE.replace(
            "    if amount >= 40:\n        return amount * (1 - RATE)\n"
            "    return float(amount)\n",
            "    if amount < 40:\n        return float(amount)\n"
            "    return amount * (1 - RATE)\n",
        ),
        encoding="utf-8",
    )

    result = CliRunner().invoke(app, ["prove", str(target)])

    assert result.exit_code == 0, result.output
    assert "non e' una dimostrazione" in result.output


def test_prove_unknown_ref_is_not_a_verdict(project: Path) -> None:
    result = CliRunner().invoke(
        app, ["prove", str(_target(project)), "--against", "inesistente"]
    )

    assert result.exit_code == 2


def test_missing_dependency_is_not_a_failure(tmp_path: Path) -> None:
    """Il codice puo' essere giusto: manca solo una libreria."""

    (tmp_path / "m.py").write_text(
        "import libreria_assente\n\n\ndef f():\n    return 1\n",
        encoding="utf-8",
    )
    (tmp_path / "test_m.py").write_text(
        "from m import f\n\n\ndef test_f():\n    assert f() == 1\n",
        encoding="utf-8",
    )

    result = CliRunner().invoke(
        app, ["verify", str(tmp_path / "m.py"), "--provider", "none"]
    )

    assert result.exit_code == 2, result.output
    assert "libreria_assente" in result.output


def test_verify_without_api_key_still_gives_a_verdict(
    project: Path, monkeypatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)

    result = CliRunner().invoke(app, ["verify", str(_target(project))])

    assert result.exit_code == 0, result.output
    assert "ANTHROPIC_API_KEY" in result.output


def test_unknown_provider_is_rejected(project: Path) -> None:
    result = CliRunner().invoke(
        app, ["verify", str(_target(project)), "--provider", "boh"]
    )

    assert result.exit_code == 2


def test_hook_reports_only_failures(project: Path) -> None:
    target = _target(project)
    event = json.dumps(
        {
            "hook_event_name": "PostToolUse",
            "tool_name": "Edit",
            "cwd": str(project),
            "tool_input": {"file_path": str(target)},
        }
    )

    assert verify_edited_file(event) == ""

    target.write_text(MODULE.replace(">= 40", "> 40"), encoding="utf-8")

    assert "FAIL" in verify_edited_file(event)
    assert verify_edited_file("non json") == ""


def test_pre_commit_blocks_only_broken_code(project: Path) -> None:
    """L'hook installato davvero, eseguito da git."""

    install_pre_commit(project)
    target = _target(project)

    def commit() -> int:
        subprocess.run(["git", "add", "."], cwd=project, check=True)
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c",
             "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
             "commit", "-qm", "y"],
            cwd=project,
            capture_output=True,
        ).returncode

    target.write_text(MODULE.replace(">= 40", "> 40"), encoding="utf-8")
    assert commit() != 0

    target.write_text(MODULE + "\n\nEXTRA = 1\n", encoding="utf-8")
    assert commit() == 0


def test_secrets_do_not_reach_the_sandbox(monkeypatch) -> None:
    from assist.verification.sandbox import SandboxRunner

    monkeypatch.setenv("ANTHROPIC_API_KEY", "segreto-di-prova")
    result = SandboxRunner().run_script(
        {"m.py": "import os; print('ANTHROPIC_API_KEY' in os.environ)"},
        "m.py",
    )

    assert result.stdout.strip() == "False"
