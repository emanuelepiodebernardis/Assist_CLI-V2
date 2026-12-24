# LLM layer and context layer: technical options (state as of 2026-12-23)

Conventions. Official Anthropic and Ollama pages are living documents, read on 2026-12-23. Papers carry their own date. "Codice del progetto" = read or run locally on 2026-12-23. Many paper figures were extracted by a fetch tool from abstract or HTML pages; items read only from the abstract are marked "(abstract)".

## 1. Current Claude models, prices, and the status of claude-sonnet-4-6 and `temperature`

### Takeaway
`claude-sonnet-4-6` is still Active, not deprecated, but its retirement floor is 17 February 2027 and it costs more than its successor `claude-sonnet-5-6`. The urgent problem is different: a fresh install today pulls an SDK that no longer accepts `temperature`, so every LLM call fails with a TypeError.

### Cited Findings

**URGENT, reproduced locally**
- The client passes `temperature=self.temperature` (0.2) to `messages.create`, and the dependency is declared as `anthropic>=0.25` with no upper bound; no lockfile was found in the repo root — codice del progetto: `assist/llm/anthropic_client.py`, `config/settings.yaml`, `pyproject.toml`
- Test in a clean, isolated venv: `pip install "anthropic>=0.25"` resolved to 2.25.0, and `messages.create(..., temperature=0.2)` raised `TypeError: Messages.create() got an unexpected keyword argument 'temperature'` before any network call. The developer's machine has 0.100.0 installed, which hides the problem — local test, 2026-12-23
- Version 2.25.0 was released on 22 December 2026 and requires Python 3.10+ — [PyPI anthropic](https://pypi.org/project/anthropic/)
- API version `2026-10-21` (Python SDK 2.0.0 and later) removes `temperature`, `top_p` and `top_k`: a request that sends them gets a 400 "even at the parameter's default value", and the SDK no longer has the parameters. "No other setting replaces it" for consistency — [Migrating to API version 2026-10-21](https://platform.claude.com/docs/en/api/migration-2026-10-21)
- On earlier API versions, Claude 4.7 and later models return a 400 for non-default values — [Model deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations)
- Claude Sonnet 4.6 still accepts other values when called with the old `2023-06-01` version (SDK below 2.0) — [Migrating to API version 2026-10-21](https://platform.claude.com/docs/en/api/migration-2026-10-21)

**Status of claude-sonnet-4-6**
- Listed as "Active", deprecated "N/A", retirement "Not sooner than February 17, 2027". Anthropic gives at least 60 days' notice before retiring public models — [Model deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations)
- Its predecessor Sonnet 4.5 was deprecated on 30 Sept 2026 and retired on 30 Nov 2026, with `claude-sonnet-5-6` as recommended replacement — [Model deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations)
- `claude-sonnet-5-6` was released on 21 December 2026; retirement not sooner than 21 December 2027 — [Claude Sonnet 5.6](https://platform.claude.com/docs/en/models/sonnet-5-6/overview)

**Models and prices (USD per million tokens)** — [Pricing](https://platform.claude.com/docs/en/about-claude/pricing), [Models overview](https://platform.claude.com/docs/en/models/overview)

| Model | Input | Output | Cache write 5m / 1h | Cache read | Batch in / out | Context / max output |
|---|---|---|---|---|---|---|
| claude-fable-5-2 | 8 | 40 | 10 / 16 | 0.20 | 4 / 20 | 1M / 128K |
| claude-opus-5-6 | 4 | 20 | 5 / 8 | 0.20 | 2 / 10 | 1M / 128K |
| **claude-sonnet-5-6** | **2** | **10** | 2.50 / 4 | 0.10 | 1 / 5 | 1M / 128K |
| claude-haiku-5-5 (prompt up to 100K) | 0.10 | 0.50 | 0.125 / 0.20 | 0.01 | 0.05 / 0.25 | 1M / 128K |
| claude-haiku-5-5 (prompt over 100K) | 0.50 | 2.50 | 0.625 / 1 | 0.05 | 0.25 / 1.25 | 1M / 128K |
| claude-sonnet-4-6 (in use) | 3 | 15 | 3.75 / 6 | 0.30 | 1.50 / 7.50 | 1M / 128K |

- Claude 4.7 and later models use a tokenizer that produces about 30% more tokens for the same text — [Pricing](https://platform.claude.com/docs/en/about-claude/pricing)

**What changes moving from Sonnet 4.6 to 5.6**
- Thinking cannot be disabled; `effort` is the only request parameter controlling it; sampling parameters give a 400; forced tool choice gives an error — [Sonnet 5.6 migration guide](https://platform.claude.com/docs/en/models/sonnet-5-6/migration-guide)
- Thinking is billed as output and counts toward `max_tokens`; a response can stop at `max_tokens` before any text. The guide suggests allowing about twice the expected output — [Sonnet 5.6 migration guide](https://platform.claude.com/docs/en/models/sonnet-5-6/migration-guide)
- Default effort is `medium` on Sonnet 5.6 (it was `high` on 4.6). Suggested start: `medium`, set explicitly; at `low` the model "checks its work less" — [Effort](https://platform.claude.com/docs/en/build-with-claude/effort)

### Inferences
- Immediate fix, in two steps. (a) Today: pin `anthropic>=0.100,<1` to restore installs. (b) Then: remove `temperature` from settings and client, move to SDK 2.x, and add `effort` to settings.
- Real input saving from 4.6 to 5.6 is smaller than the list price suggests: 2 x 1.3 = 2.6 against 3, about -13% on input for the same text. Output at equal text also drops about 13%, but always-on thinking adds output tokens. Measure before claiming savings.
- The current `max_tokens=8000` becomes risky on 5.6, and truncation is not detected today. Raise to about 16,000 and check `stop_reason` in the same change.
- Low temperature can no longer be the lever for repeatability. Stability must come from structure: schemas, deterministic checks, and saved evals.
- Putting the model in config is not enough: parameters valid for one model fail on another. A small typed capability profile per model (supports_effort, supports_cache, supports_schema, max_tokens) fits the "no routing in code" rule and is needed for Ollama too.

### Gaps
- No deprecation date for Sonnet 4.6 has been announced; February 2027 is the earliest possible date, not a scheduled one.
- No independent quality comparison of Sonnet 4.6 and 5.6 on code review was sought or found; 5.6 is two days old.

## 2. API features: which ones fix the measured weak points

### Takeaway
Checking `stop_reason`, structured outputs and usage reporting fix weak point 8 directly at low cost. Caching helps only after the prompts are reordered, and it conflicts with changing the output schema between stages. No API feature fixes the self-assigned score or the missing execution.

### Cited Findings

**stop_reason**
- Values to handle: `end_turn`, `max_tokens`, `model_context_window_exceeded` (treat as truncated), `refusal` (HTTP 200, not an error), `schema_enforcement_failed` (discard the response), plus tool values. "Make it a habit to check the stop_reason" — [Stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)

**Structured outputs**
- Generally available on all models, Sonnet 4.6 included, through `output_config.format` with `json_schema`. Python: `client.messages.parse(output_format=PydanticModel)` returns `parsed_output` — [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- Not an absolute guarantee: refusal or token limit can cut the response, and in rare cases output may not match the schema — [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- Raw schemas with `minimum`/`maximum` return a 400; most SDK helpers transform unsupported constraints. `minLength`/`maxLength` are accepted but not enforced — [Schema rules](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules)
- The project's `ValidationReport` is already Pydantic, with `quality_score` and `clarity_score` constrained by `ge=0.0, le=1.0` — codice del progetto: `assist/schemas/models.py`
- Changing `output_config.format` "invalidates any prompt cache for that conversation thread" — [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)

**Prompt caching**
- Prefix match, order `tools` -> `system` -> `messages`. A change at one level invalidates that level and all later ones. Put `cache_control` on the last block that stays identical across requests — [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- Minimum cacheable prompt: 512 tokens on Sonnet 5.6, Opus 5.6 and Haiku 5.5; 1,024 on Sonnet 4.6. Below the minimum nothing is cached and no error is returned — [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- TTL 5 minutes (write 1.25x) or 1 hour (write 2x). Reads cost 0.05x on Sonnet 5.6 and 0.1x on Sonnet 4.6. The 5-minute cache pays back after one read, the 1-hour cache after two — [Pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Changing effort or thinking settings can also invalidate the cache — [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- Verify hits with `cache_creation_input_tokens` and `cache_read_input_tokens` — [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- Today: one single `user` message, no `system` field, no `cache_control`. Templates already start with `{skills_block}` then `{rendered_context}`; review skills alone (project_rules + code_review) are 26,206 characters, resent at every stage — codice del progetto: `assist/llm/anthropic_client.py`, `assist/core/prompt_templates.py`, `assist/skills/`

**Citations**
- Return pointers guaranteed valid to the supplied documents; `cited_text` is not billed as output. Custom content documents let you choose the chunks — [Citations](https://platform.claude.com/docs/en/build-with-claude/citations)
- Incompatible with structured outputs: 400 error if used together — [Citations](https://platform.claude.com/docs/en/build-with-claude/citations)

**Batch, token counting, effort**
- Batch: 50% off input and output, stacks with caching; up to 100,000 requests or 256 MB; most finish within 1 hour, expire at 24 hours; not eligible for zero data retention — [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing)
- Token counting is free, with separate rate limits (5,000 requests/min on the Start tier). The result is an estimate — [Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting)

### Inferences

**Mapping to the weak points in 00_fatti_progetto.md**

| # | Weak point | What fixes it | Does the API solve it? |
|---|---|---|---|
| 1 | Score assigned by the same LLM | Rename to "self-assessment", or compute from deterministic checks | No. A schema makes the number well-formed, not true |
| 2 | self_check does not see the source | Add `{raw_input}` to the self_check template | No, it is a template bug. Caching makes the extra tokens cheap |
| 3-4 | Verifier gaps, nothing executed | ast, ruff, mypy, pytest run locally | No |
| 5 | False "dead code" facts in prompt | Cross-file references, or label as hint, or remove | No |
| 6 | `diff` without analysis | Pass changed symbols and their callers | No |
| 7 | Whole project dumped, blind cut | Ranked map with a token budget (section 3) | Partly: `count_tokens` gives the real budget |
| 8 | JSON failure returns {}, no truncation check, no cost | `parse()`, `stop_reason`, `usage` | **Yes, directly** |

**Recommended prompt layout**
1. `system`: skills, frozen text, `cache_control` here.
2. `user` block 1: source code plus ranked context, `cache_control` here.
3. `user` block 2: stage instruction, then draft or report. Never cached.

**Caching trap specific to this pipeline.** If draft and correct return free text while self_check uses a JSON schema, the format switches at every step, and per the docs that breaks cache reuse. Computed for a 12,000-token shared prefix on Sonnet 5.6 (illustrative, not measured):

| Case | Prefix cost without cache | With cache, format switches | With cache, prefix fully shared |
|---|---|---|---|
| 2 calls (draft, check) | $0.048 | $0.060 (**+25%**) | $0.031 (-35%) |
| 4 calls (draft, check, correct, recheck) | $0.096 | $0.062 (-35%) | $0.034 (-65%) |

So: either use one schema for all stages (for example findings as JSON rendered to Markdown by the existing formatter), or enable caching only where a second read is certain, such as reviewing several files with the same skills. The table assumes a format change loses the whole prefix, the `system` part included; the docs say "for that conversation thread" and do not state the level. Test with `usage` before deciding.

**Evidence without Citations.** For review, ask in the schema for `file`, `line`, `quote` on each finding, and check in Python that `quote` appears in the source. It is deterministic, offline-testable, works with structured outputs and with local models, and rejects invented references. It proves the quoted code exists, not that the finding is right. Prefer this to the Citations API here.

**Model per stage.** Haiku 5.5 costs 1/20 of Sonnet 5.6 on input (up to 100K tokens) and could do the self_check, giving a different judge from the author. Quality is unproven; try only with an eval set.

**Batch** suits a nightly `repo` run or the evals, not interactive commands.

### Gaps
- No real API call was made: no measured hit rate, cost or latency for this project.
- Whether an `output_config.format` change also invalidates the `system` cache level is not stated clearly in the docs.

## 3. Context selection: repo map, embeddings, grep, graph

### Takeaway
No method wins everywhere. For a small Python CLI, the best-supported option is an AST symbol graph with ranking and a token budget, plus lexical search. Embeddings add infrastructure for a benefit that recent studies find uneven. Gains from graphs are real but modest on strong systems (about 2 to 3 percentage points).

### Cited Findings

**Repo map and graphs**
- Aider treats files as graph nodes and dependencies as edges, ranks them, and fits the result in a budget (`--map-tokens`, default 1k), adjusted dynamically — [Aider repo map](https://aider.chat/docs/repomap.html)
- RepoGraph on SWE-bench Lite: RAG 2.67% -> 5.33%; Agentless 27.33% -> 29.67%; AutoCodeRover 19.00% -> 21.33%; SWE-agent 18.33% -> 20.33%. The "32.8% average relative improvement" is driven by the very weak RAG baseline, which doubled — [RepoGraph, arXiv 2410.14684](https://arxiv.org/html/2410.14684v2) (Oct 2024, GPT-4/4o era)
- LocAgent (code graph plus agent): up to 92.7% file-level localization accuracy; about 86% lower cost with a fine-tuned 32B model against proprietary models (abstract) — [arXiv 2503.09089](https://arxiv.org/abs/2503.09089) (Mar 2025)
- Agent Retrieval Bench: no retrieval family dominates. RepoMap gives the best yield at an 8K-token budget; Qwen3-Embedding-4B has the best MRR and the 8B the best Recall@20. Logged agent trajectories miss every relevant file in 27-35% of samples (abstract) — [arXiv 2607.24882](https://arxiv.org/abs/2607.24882) (Jul 2026)

**Lexical search against embeddings**
- Part of the published advantage of dense retrieval comes from evaluation choices. If an LLM adds likely identifiers to the query, BM25 matches dense retrieval in every Python pool; 91 repositories, 6 languages (abstract) — [arXiv 2611.20455](https://arxiv.org/abs/2611.20455) (Nov 2026)
- GrepRAG: LLM-generated ripgrep commands perform comparably to graph-based baselines; with re-ranking and deduplication, +7.04% to +15.58% relative exact match on CrossCodeEval. Task: code completion, not review (abstract) — [arXiv 2601.23254](https://arxiv.org/abs/2601.23254) (Jan 2026)
- RepoCoder: iterative retrieval improves the in-file baseline by over 10% in all settings, for completion (abstract) — [arXiv 2303.12570](https://arxiv.org/abs/2303.12570) (Mar 2023)
- CodeRAG-Bench: good context helps, but retrievers struggle with little lexical overlap and some models do not benefit from extra context (abstract) — [arXiv 2406.14497](https://arxiv.org/abs/2406.14497) (Jun 2024)

**Fixed pipelines against agents**
- Agentless, a fixed three-phase process (localize, repair, validate), reached 32.00% on SWE-bench Lite at $0.70, the best among open-source agents at the time (abstract) — [arXiv 2407.01489](https://arxiv.org/abs/2407.01489) (Jul 2024; absolute scores are now dated)

**More context can hurt**
- 18 models get less reliable as input grows. On LongMemEval, focused prompts of about 300 tokens clearly beat full prompts of about 113k; even one distractor lowers results — [Chroma, Context Rot](https://www.trychroma.com/research/context-rot) (14 Jul 2025; not tested on late-2026 models)
- Performance is best when the relevant information is at the start or end of the context (abstract) — [Lost in the Middle, arXiv 2307.03172](https://arxiv.org/abs/2307.03172) (2023)

**AGENTS.md / CLAUDE.md files**
- LLM-generated files: about -0.5% success on SWE-bench Lite and -2% on CTXbench, neither statistically significant, with cost +20% and +23%. Developer-written files: about +2.4% on average (p = 21%, not significant), cost up to +19%. The authors advise omitting generated files and keeping human ones to what the README does not say — [arXiv 2602.11988 v3](https://arxiv.org/html/2602.11988) (v1 Feb 2026, v3 29 Sep 2026). Many summaries quote v1, which stated more strongly that context files lower success; v3 is more cautious
- An independent study (17 tasks, 3 repositories, 288 runs, Claude Code and Codex) finds no measurable change in correctness, with effects bounded to about 10-15 points (abstract) — [arXiv 2607.27250](https://arxiv.org/abs/2607.27250) (Jul 2026)

### Inferences
- **Proposed design**, with standard library plus at most one dependency:
  1. Index with `ast`: definitions, imports, calls, by module. Cache by file hash.
  2. Directed graph; personalized PageRank seeded on the target file or on the symbols touched by the diff. PageRank can be a few dozen lines or `networkx`.
  3. Emit signatures first and bodies only for the nearest neighbours, up to a budget (start at 2k-8k tokens and tune).
  4. Cut by whole symbol, never at a character position, and tell the model what was left out.
- The same graph also fixes weak point 5 (dead code across files), weak point 6 (callers of changed symbols in `diff`) and weak point 7. This is the highest-value single investment in the context layer.
- `ast` call resolution is approximate: dynamic dispatch, decorators, Typer entry points and overrides stay invisible. Present results as "no static reference found", not "dead". LSP or jedi improves precision later, at the cost of a dependency.
- The project's fixed pipeline is a legitimate design, not a limitation to apologize for. Agentless is the best citation in support.
- Skills should be tested for usefulness: 26k characters of rules per review call is a lot given the evidence above. An ablation (with, without, halved) is cheap. The AGENTS.md studies concern coding agents, so they suggest this test but do not prove skills hurt.
- Postpone embeddings until an eval shows the graph plus lexical search misses relevant files.

### Gaps
- No study found that measures these methods on **code review** in a single-shot CLI; the evidence is on issue fixing and completion.
- No published head-to-head of LSP against AST graphs with numbers was found in this pass.
- Exact scores of 2607.24882 and 2611.20455 were not read beyond the abstract.

## 4. Local models, Ollama, multi-provider

### Takeaway
Ollama's Anthropic-compatible API is real and suits the planned "configurable base URL", but it lacks caching, forced tool choice, token counting, batch and citations, and its page does not mention structured outputs. LiteLLM suffered two credential-stealing releases in 2026; for two providers a small in-house adapter is safer.

### Cited Findings

**Ollama's Anthropic endpoint**
- Base URL `http://localhost:11434`. Supported: messages, streaming, system prompts, multi-turn, base64 images, tools, thinking — [Ollama Anthropic compatibility](https://docs.ollama.com/api/anthropic-compatibility)
- Not supported: `count_tokens`, `tool_choice`, `metadata`, prompt caching, batches, citations, PDFs. `budget_tokens` is accepted but not enforced — [Ollama Anthropic compatibility](https://docs.ollama.com/api/anthropic-compatibility)
- JSON-schema outputs exist in Ollama's native API (`format`) and its OpenAI-compatible API (`response_format`); the page does not mention the Anthropic endpoint, and Ollama's cloud does not support them — [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- **Default context depends on VRAM: 4k tokens under 24 GiB, 32k from 24 to 48 GiB, 256k above.** For coding tools the docs advise at least 64,000 — [Ollama context length](https://docs.ollama.com/context-length)

**Models usable on consumer hardware**

| Model (Ollama tag) | Download | Declared context | Hardware / notes | Source |
|---|---|---|---|---|
| `muse-glimmer-1.5` 30B | 19 GB | 1M | 24 GB GPU or 32 GB Mac; Apache 2.0; updated about 19 Dec 2026 | [Ollama](https://ollama.com/library/muse-glimmer-1.5) |
| `qwen4:35b-a3b` | 37 GB | 1M | Exceeds 24 GB VRAM; Apache 2.0 | [Ollama](https://ollama.com/library/qwen4) |
| `qwen3.6:27b` | 18-19 GB | 256K | Fits 24 GB with limited context | [Ollama](https://ollama.com/library/qwen3.6) |

- Vendor-reported scores for Muse Glimmer 1.5 against Qwen4-35B-A3B: DeepSWE v1.1 74.1 vs 63.0; Terminal-Bench 4.1-AA 34.9 vs 21.2 — [Ollama model page](https://ollama.com/library/muse-glimmer-1.5) (not independently verified)

**LiteLLM incidents in 2026**
- 24 March: malicious 1.82.7 and 1.82.8 on PyPI, credential stealer, publishing token taken through a compromised Trivy action in CI — [Snyk](https://snyk.io/articles/poisoned-security-scanner-backdooring-litellm), [LiteLLM issue 24518](https://github.com/BerriAI/litellm/issues/24518) (read through search summaries)
- 21 October: malicious 1.107.0, live about two hours (11:39 to 13:23 UTC), plus Docker tags including `latest`. Cause: an admin key committed publicly on 27 May and never revoked — [LiteLLM root cause analysis, 23 Oct 2026](https://docs.litellm.ai/blog/security-incident-oct-21-2026-attack-chain)
- The payload ran at every Python start through a `.pth` file and stole SSH keys, browser passwords, cloud and AI credentials. Last clean release before it: 1.106.2 — [Mend](https://www.mend.io/?p=26750)
- Trusted Publishing and signing added after March "did not prevent" the October attack; an external verifier is planned for 31 Dec 2026 — [LiteLLM security changes](https://docs.litellm.ai/blog/security-changes-after-oct-21-2026)

**Alternative**
- Mozilla's any-llm is a library (not a proxy) with one function for all providers and per-provider extras; version 1.15.0 of May 2026 requires Python 3.11+, while this project declares 3.10+ — [any-llm announcement](https://blog.mozilla.ai/introducing-any-llm-a-unified-api-to-access-any-llm-provider/), [any-llm-sdk on PyPI](https://pypi.org/project/any-llm-sdk/) (version and Python requirement from search results; a later version may exist)

### Inferences
- **Silent-failure risk:** on a PC with less than 24 GB VRAM, Ollama's 4k default is smaller than the review skills alone (26k characters, roughly 6-9k tokens). Instructions or code would be lost and the output could still look plausible. The CLI should require a configured context size and refuse to run if the estimated prompt exceeds it.
- Since `count_tokens` is missing on Ollama, a local estimate (for example characters / 3, conservative) is needed as a fallback.
- Recommended architecture: keep the existing `LLMClient` interface and factory; add `base_url` for Ollama's Anthropic endpoint first; if schemas are ignored there, write a small client for the native API with `format`. An OpenAI-compatible client later would cover most other providers.
- Avoid LiteLLM as a direct dependency of a tool that runs on developers' machines with API keys in the environment. If ever used: exact pin with hashes, as an optional extra.
- Lesson for the project itself before publishing on PyPI: lockfile, pinned CI actions, and dependency upper bounds. The `temperature` breakage in section 1 comes from the same missing bound.
- Honest positioning for local mode: privacy and zero marginal cost, with quality to be measured. With Haiku 5.5 at $0.10 / $0.50, cost alone is a weak reason to go local.

### Gaps
- Nothing was run on Ollama. Whether its Anthropic endpoint honours, ignores or rejects `output_config.format` and `effort` is unverified and is the first thing to test.
- No independent benchmark found for these local models on code review or in Italian.
- Real memory use at 64k context for the 19 GB models on a 24 GB card was not verified; partial CPU offload is likely.

## 5. Prompt injection when reviewing untrusted code or diffs

### Takeaway
The risk is real but limited here, because the tool has no autonomous actions: the main damage is a **wrong or falsely reassuring review**, not a compromised machine. That changes the day the tool runs generated tests or enters CI. Persuasive PR text is a more proven threat than malicious code comments.

### Cited Findings
- **Comments alone fool little:** 8 models, 100 vulnerable samples, 9,366 evaluations. Comments such as "audited by AppSec" changed the miss rate by -5% to +4%, never significantly. Best defence: feeding static analysis results to the model, 96.9% detection and 47% of misses recovered. Stripping comments: 93.2% — [arXiv 2602.16741](https://arxiv.org/html/2602.16741v1) (Feb 2026)
- **Framing fools a lot:** saying the change is bug-free cut detection by 16 to 93 points on four older models. Adversarial PRs presented as improvements got past Claude Code in 15 of 17 cases and Copilot in 12 of 34. Removing metadata and instructing the model to ignore it recovered 16 of 17 for Claude Code and all 12 for Copilot — [arXiv 2603.18740](https://arxiv.org/html/2603.18740v1) (Mar 2026)
- The two studies are not in contradiction: one tests comments inside code, the other the description around the change. Models and tasks also differ.
- **Configuration files are the strongest vector in CI:** in GitInject, a PR that adds CLAUDE.md, AGENTS.md or GEMINI.md is read as operator instructions. It succeeded 2/2 on seven of nine models, 0/2 on claude-opus-4-7 and gpt-5.4. The same payload failed 0/5 in the PR body and succeeded 5/5 through GEMINI.md. Small samples — [arXiv 2606.09935](https://arxiv.org/html/2606.09935) (Jun 2026)
- **Anthropic's guidance:** put third-party content only in `tool_result` blocks, never in `system` or plain user text; state its origin; state the policy in the system prompt; JSON-encode it; apply least privilege; screen with a small model; red-team — [Mitigate jailbreaks and prompt injections](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks)
- Today skills, context and reviewed code are concatenated in one `user` message, with the code in a ```` ```python ```` fence — codice del progetto: `assist/llm/anthropic_client.py`, `assist/core/prompt_templates.py`
- No Python file under `assist/` references CLAUDE.md or AGENTS.md, so the reviewed repository does not supply instructions by that route — codice del progetto (text search)

### Inferences
**Mitigations by cost**

| Priority | Measure | Cost |
|---|---|---|
| 1 | Skills and policy in `system`; code and diff separate, declared as untrusted data | Low, same change needed for caching |
| 2 | JSON-encode code, or use a random delimiter per request: a file containing ``` can close today's fence | Low |
| 3 | Do not pass commit messages or PR text to the review, or label them "unverified author claims" | Low |
| 4 | Deterministic findings (ruff, bandit, AST) printed **independently** of the LLM, so a manipulated model cannot hide them | Medium |
| 5 | Warn when a diff touches CLAUDE.md, AGENTS.md, workflows, or contains invisible Unicode characters | Low |
| 6 | Sanitize terminal escape sequences in the output | Low |
| 7 | Before running generated code: container or sandbox, no network, no API keys in the environment, explicit consent | High, mandatory before adding pytest execution |

- Item 4 turns an existing strength (facts injected into prompts) into a security argument supported by the best-performing defence in 2602.16741, provided the facts are correct. The false dead-code list works against it today.
- If project-level skills are added later ("dynamic skills"), load them from the user's base branch, never from the diff under review. GitInject shows why.
- Never claim "injection-proof". The defensible claim: "it cannot act, and deterministic checks do not depend on the model".

### Gaps
- No injection test was run against this tool. A small offline-plus-live set (malicious comments, fence closing, reassuring commit message) would be a cheap, distinctive addition.
- No results found for Sonnet 5.6 or other December 2026 models on these attacks.

## 6. Suggested order of work (inference from sections 1 to 5)

### Takeaway
Repair installs and output handling first, then the prompt layout, then the symbol graph. Multi-provider and embeddings come last.

### Cited Findings
- No new facts; sources are in the sections above.

### Inferences
1. **Now (hours):** cap the `anthropic` version; check `stop_reason`; print tokens and cost from `usage`; add the source code to the review self_check; remove or relabel the dead-code facts.
2. **Short (days):** SDK 2.x, drop `temperature`, add `effort`; try `claude-sonnet-5-6`; `messages.parse` with `ValidationReport`; quote check on findings; skills in `system`.
3. **Medium (1-3 weeks):** AST symbol graph with ranking and token budget, reused by `review`, `diff`, `repo` and dead code; then caching, measured with `usage`.
4. **Later:** Ollama with a capability profile and explicit context size; a small eval set to compare models, effort levels and skill length; Batch for evals.
5. **Do not do now:** embeddings or a vector store, LiteLLM, autonomous agents.

Conflict with the current roadmap: caching is deferred to v0.4 while the PromptBuilder is being rewritten in v0.3. The stable-to-volatile **layout** should be decided in v0.3 even if `cache_control` is switched on later, otherwise the templates get rewritten twice.

### Gaps
- Time estimates are rough judgments, not derived from sources.
