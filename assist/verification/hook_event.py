"""Collega gli eventi PostToolUse di Claude Code alla verifica."""

import json
from pathlib import Path

from pydantic import BaseModel, ValidationError

from assist.llm.null_client import NullLLMClient
from assist.verification.pipeline import VerificationPipeline
from assist.verification.repo_config import is_excluded, load_repo_config

MAX_MUTANTS = 5


class _ToolInput(BaseModel):
    file_path: str = ""


class _HookEvent(BaseModel):
    tool_input: _ToolInput = _ToolInput()
    cwd: str = "."


def verify_edited_file(event_json: str) -> str:
    """Report se i test del file modificato falliscono, altrimenti "".

    Nessun modello AI: l'hook scatta a ogni modifica e deve essere
    rapido e gratuito.
    """

    try:
        event = _HookEvent.model_validate(json.loads(event_json))
    except (json.JSONDecodeError, ValidationError):
        return ""

    target = Path(event.tool_input.file_path)

    if target.suffix != ".py" or not target.is_file():
        return ""

    if is_excluded(str(target), load_repo_config(event.cwd)):
        return ""

    pipeline = VerificationPipeline(
        fast_llm=NullLLMClient(),
        strong_llm=NullLLMClient(),
        max_mutants=MAX_MUTANTS,
    )
    result = pipeline.run(file_path=str(target))

    return result.report_markdown if result.verdict.status == "fail" else ""
