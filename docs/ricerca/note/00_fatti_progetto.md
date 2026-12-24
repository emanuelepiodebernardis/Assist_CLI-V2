# Assist CLI: project facts (read from code and measured locally on 2026-12-23, HEAD d30ed35)

These are first-hand facts. Cite as "codice del progetto" with file path. Do not alter the numbers.

- Python CLI (Typer), v0.2.0, solo developer, Anthropic only, model claude-sonnet-4-6. 7 commands: review, generate, refactor, explain, test, diff, repo. Never edits code by itself: text output, human decides. No chat, no memory.
- Pipeline: static analysis (8 AST/regex analyzers) -> registry.yaml picks agent+skills -> agent loop draft/self_check/correct (max 2 corrections) -> deterministic GlobalVerifier -> formatter (terminal/markdown/json).
- 139 tests pass offline in ~7s (README still says 68). No .github / CI in repo.
- 8 SKILL.md with own v3.0 frontmatter (inputs, outputs.sections, process.max_corrections, quality_threshold, verifier). The runtime parses these but does not act on quality_threshold, outputs or verifier fields.
- Current roadmap v0.3.0 (6-9 weeks): single generic Agent driven by skill; declarative PromptBuilder; reference/working context separation; TaskTarget typed; fix encoding/pipe/cwd debts; configurable base URL (Ollama). Deferred to v0.4: multi provider, caching, dynamic skills, workflows. Deferred to v1.0+: PyPI, MCP server, VSCode. CLAUDE.md philosophy: reliable dev tool, not flashy demo, no autonomy.

Strengths: human-in-the-loop by design; typed contracts; offline deterministic tests; deterministic facts injected into prompts; bounded correction loop; "preserve bug and report it" refactor/test protocol; Italian output.

Weak points measured:
1. quality_score is assigned by the same LLM that wrote the draft (self_check JSON). README calls it "deterministic rubric"; it is LLM-scored.
2. In review, the self_check prompt contains skills, context and the draft but NOT the source code, so it cannot verify findings (assist/core/prompt_templates.py). 
3. GlobalVerifier: coherent_with_task is hardcoded True; `test` output is not even syntax-checked ("def broken(:" as test output returns passed=True).
4. Nothing is ever executed: no pytest, mypy, ruff run on generated tests or refactors. "Behavior preserving" is asserted by prompt only.
5. Dead code detector compares functions of a file only with calls in the same file: 301 of 348 functions in this repo are flagged dead (156 outside tests, incl. __init__, run, abstract overrides). These false facts are injected in the prompt as ground truth.
6. `diff` passes no static analysis at all: context dicts are empty in the git_range branch of orchestrator.py, although README claims cross-file verification of breaking changes.
7. CrossFileAnalyzer is line/regex based, dumps the whole project (~52k chars of JSON on this 104-file repo before rendering); no ranking or budget. Files > 12,000 chars are cut from the bottom (ContextGuard).
8. No prompt caching, no structured outputs (JSON parse failure returns {}), stop_reason not checked so truncated output is not detected, no token/cost reporting.
9. Python only. pyproject says version 0.1.0; rich and python-dotenv are imported but not declared as dependencies.

## Clean install test (run 2026-12-23 in a fresh venv, Python 3.13, HEAD d30ed35, no real API call)
10. Three separate breakages:
   a. `assist --help` crashes: ModuleNotFoundError dotenv (python-dotenv imported, not declared). Applies also to the README's `pip install -e .`.
   b. After adding python-dotenv the CLI starts, but any LLM call raises TypeError on `temperature`: pip resolves anthropic 2.25.0 (`anthropic>=0.25`, no upper bound). The developer machine has 0.100.0, which hides it.
   c. Non-editable install ships 0 SKILL.md files (package data not declared). Only matters for wheel/PyPI/uvx distribution, not for `pip install -e .`.
   The 139 tests do not catch any of these, since they run on the developer environment with a mock LLM.
11. The self_check prompt lacks the source code in review and explain (repo has no single source); refactor, test and diff do include it.

## Corrections to the notes
- rich is undeclared but arrives through typer, so it does not break installation; python-dotenv does.
