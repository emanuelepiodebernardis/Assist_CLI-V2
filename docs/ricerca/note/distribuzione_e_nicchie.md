# Distribution, interoperability and niches for a small open-source Python code-quality CLI with an LLM layer

State: 23 December 2026. GitHub stars, licences and push dates were read from the GitHub API that day. PyPI versions come from the PyPI JSON API, monthly downloads from pypistats.org. Download counts include CI runs and are not user counts. "Local check" = read or run on the project's own code by this researcher.

**Verdict table (judgement, built on the evidence below)**

| Niche | Demand evidence | Supply | Verdict |
|---|---|---|---|
| Generic LLM code review on a diff | Strong | Crowded, down to 0-8 star clones | Closed |
| Static "AI slop" / dead code gate for Python | Strong | Skylos, AI-SLOP-Detector, Desloppify lead | Closed as a lead product |
| Code graph / context over MCP | Strong adoption | Four projects above 30k stars | Closed |
| Behaviour-preservation check for Python refactors (capture behaviour, run before/after, human decides) | Indirect only | Tiny or young tools; no clear leader found | **Open, unproven demand** |
| Local / private use for regulated EU companies | Good, but from vendor surveys | Local mode already common | A required feature, not a niche alone |
| Education | Research interest, no adoption data | Academic prototypes | Unproven |
| Italian-language output | None found | n/a | No evidence; keep as an option |

**Channel with most leverage (judgement):** an Agent Skill/plugin that calls the CLI, with a working PyPI package (`uvx`) as its prerequisite. Then pre-commit + GitHub Action with SARIF. MCP last, and small.

## 1. Which small open-source projects are most similar, and what do they do better or worse?

### Takeaway
The design "deterministic facts + LLM + gate" is no longer rare: at least ten live Python projects share parts of it. The clearest direct competitor is Skylos. What few of them do is execute code to prove that a refactor preserved behaviour.

### Cited Findings

| Project | Stars / licence / last push | PyPI latest, downloads last month | Similarity |
|---|---|---|---|
| [Skylos](https://github.com/duriantaco/skylos) | 967 / Apache-2.0 / 2026-12-23 | 5.13.0 (2026-12-18), 107,530 | Very high |
| [Desloppify](https://github.com/peteromallet/desloppify) | 4,304 / non-standard licence tag (read LICENSE) / 2026-10-27 | 1.0 (2026-05-13), 27,192 | High |
| [AI-SLOP-Detector](https://github.com/flamehaven01/AI-SLOP-Detector) | 137 / MIT / 2026-12-23 | 3.24.2 (2026-12-23), 8,968 | High, no LLM |
| [Agentic Code Reviewer (`acr`)](https://github.com/royxforge/agentic-code-reviewer) | 2 / MIT / 2026-12-17 | not checked | Very high in design |
| [CodeFox-CLI](https://github.com/codefox-lab/CodeFox-CLI) | 43 / MIT / 2026-11-20 | `codefox` 0.4.7 (2026-11-18), 147 | Medium |
| [Pinion](https://github.com/namojo/pinion) | 0 / Apache-2.0 / 2026-05-06 (created the same day) | `pinion-mcp` 0.3.1 (2026-05-06), 53 | High for tests |
| [Wingbox](https://github.com/aileron-tech/wingbox) | 27 / MIT / 2026-12-22 (created 2026-11-15) | 0.31.1 (2026-12-21), 4,643 | Medium, no LLM |
| [Roam-code](https://github.com/Cranot/roam-code) | 519 / Apache-2.0 / 2026-12-22 | 14.5.0 (2026-12-20), 4,530 | Medium |
| [corral-lite](https://github.com/NatthaphongY/corral-lite) | 11 / Apache-2.0 / 2026-11-24 | no PyPI data found | Medium, no LLM |
| [mcp-tools-py](https://github.com/MarcusJellinghaus/mcp-tools-py) | 21 / MIT / 2026-12-23 | not checked | Low-medium: pylint + pytest over MCP |
| [revio](https://github.com/witold-andelie/revio) | 8 / Apache-2.0 / 2026-07-26 (quiet for 5 months) | not checked | High: 13 static analysers + LLM |
| [quinny](https://github.com/Xavierhuang/quinny) | 13 / Apache-2.0 / 2026-12-22 | 0.2.1 (2026-07-15), 48 | Medium: executable specs + local LLM repair |

Source for the PyPI columns: [PyPI JSON API](https://pypi.org/pypi/skylos/json) and [pypistats](https://pypistats.org/packages/skylos), same pattern per package.

**What each does better or worse than our tool** ("worse" is this researcher's comparison with the project facts file, not a published claim)

- **Skylos** — better: runs with no account, API key or LLM; checks deleted or skipped tests, non-existent packages, secrets, dead code; ships agent hooks, a CI gate, SARIF, an MCP server, a VS Code extension, and "21 dead-code cleanup PRs merged into 19 open-source repositories" including Black and NetworkX — [README](https://github.com/duriantaco/skylos). Worse: very large command surface (8 command groups); no Italian; LLM audit is an optional side path.
- **Desloppify** — better: combines mechanical detection with subjective LLM review, keeps state across scans, supports 29 languages, installs its own skill for eight agents — [README](https://github.com/peteromallet/desloppify). Worse: built to drive an agent towards a score, the opposite of our human-decides stance; 332 open issues.
- **AI-SLOP-Detector** — better: byte-identical JSON for the same input; 57 rules (39 Python); a `snapshot`/`prove` pair that returns `REVIEWABLE` or `HOLD` and separates a real fix from a suppression or a deleted function; "then a person decides" — [README](https://github.com/flamehaven01/AI-SLOP-Detector). Worse: reads code without running it, no explanation, refactor or test generation.
- **acr** — better: every LLM finding is re-checked by regex, AST, symbol and taint layers and labelled `confirmed`, `strongly_supported`, `insufficient_evidence` or `rejected`; SARIF 2.1.0; six providers with Ollama; 462 offline tests — [README](https://github.com/royxforge/agentic-code-reviewer). Worse: 2 stars, one contributor, no release; its README says repository code "is never executed".
- **CodeFox-CLI** — better: diff review with project context, local Ollama, GitHub Actions and GitLab — [README](https://github.com/codefox-lab/CodeFox-CLI). Worse: no layered deterministic verification described.
- **Pinion** — better: LLM picks inputs, a subprocess runs the code, `coverage.py` gates the result, and it emits a pytest file that pins current behaviour; five backends including Ollama — [README](https://github.com/namojo/pinion). Worse: pure functions only by default, best-effort on Windows, "not a security boundary", no activity since its first day.
- **Wingbox** — better: local code graph, blast radius, 42 gate rules in 18 languages, zero LLM calls, installs as skill, MCP server, CI step and CLI — [README](https://github.com/aileron-tech/wingbox). Worse: no LLM explanation or test generation. Its speed and cost claims are its own benchmarks.
- **Roam-code** — better: cross-file graph, "test a rewrite against recorded results", 28 languages — [README](https://github.com/Cranot/roam-code). Worse: 290 commands and 261 MCP tools (17 in the default preset).
- **corral-lite** — better: standard library only, exit-code gate, SARIF and pre-commit out of the box — [README](https://github.com/NatthaphongY/corral-lite). Worse: no LLM layer, about a month old.
- Also seen: [sloppylint](https://github.com/rsionnach/sloppylint) (93 stars, no push since 2025-12-30) and [mini-ork](https://github.com/SourceShift/mini-ork) (35 stars, Apache-2.0), which reproduces a bug and returns PROVEN / REFUTED / UNVERIFIED from a Docker sandbox.
- [qodo-cover](https://github.com/qodo-ai/qodo-cover), the best-known open-source LLM test generator (5,696 stars, AGPL-3.0), has had no push since 2026-04-05.

### Inferences
- Stars track shipping and channels more than design. `acr` is arguably the closest and strongest design match, yet has 2 stars. Good architecture alone will not bring users.
- Two ideas worth borrowing: evidence labels per finding (`acr`) and the `snapshot`/`prove` receipt (AI-SLOP-Detector). Both fit "human decides" and fix weak points 1-3 of the facts file.
- Do not compete on Python dead code: Skylos has merged PRs in Black and NetworkX, while our detector flags 301 of 348 functions. Calling or recommending an existing tool is cheaper than catching up.
- The facts file's real strengths against this group are the "preserve the bug and report it" protocol, typed contracts and Italian output. Offline tests and bounded loops are no longer distinctive.

### Gaps
- Tools were compared by README, not by running them. No independent benchmark covers this group.
- Desloppify's licence is tagged NOASSERTION by GitHub; its text was not reviewed.

## 2. MCP servers for code analysis: adoption, criticism, spec state. Should we expose one?

### Takeaway
Adoption is huge but concentrated in code-graph servers, and token cost is a measured problem. A skill that calls the CLI is the better first step. If an MCP server comes later, keep it to about three narrow, read-only tools.

### Cited Findings

**Adoption**
- Code-graph servers: [codegraph](https://github.com/colbymchenry/codegraph) 80,970 stars; [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) 50,311; [GitNexus](https://github.com/abhigyanpatwari/GitNexus) 49,287; [code-review-graph](https://github.com/tirth8205/code-review-graph) 33,277 (366,353 downloads last month); [CodeGraphContext](https://github.com/CodeGraphContext/CodeGraphContext) 4,506. All pushed on 22-23 December 2026.
- [Serena](https://github.com/oraios/serena): 32,477 stars, 134,077 downloads last month. The application is now GPL-3.0-or-later and only its SolidLSP part is MIT. Its README tells users not to install it from MCP or plugin marketplaces because they carry outdated commands.
- Semgrep archived its [standalone MCP repo](https://github.com/semgrep/mcp) (687 stars) and moved the server into the main `semgrep` binary.
- [ast-grep-mcp](https://github.com/ast-grep/ast-grep-mcp) (510 stars, MIT) still calls itself experimental. Its default text output is stated to use about 75% fewer tokens than JSON.

**Criticism**
- OpenRouter test run on 20 October 2026, median input tokens per whole task on Sonnet 5.5: CLI 1,421; skill 3,315; MCP with 2 tools 23,228; MCP with 46 tools 59,417. Capping results at 4,000 characters cut the 2-tool case to 5,357. Deferred loading roughly halved the 46-tool case (30,334). One server, one task; the authors advise measuring your own — [OpenRouter, 11 Nov 2026](https://openrouter.ai/blog/insights/mcp-vs-cli-vs-skills)
- Same source: the default 46 GitHub MCP tools add 19,436 tokens per request on Haiku 5.5. Tool results can cost more than definitions.
- One benchmark on Opus 4.7 scored Serena (75.2%) and GitNexus (74.9%) slightly below plain Claude Code with grep (77.2%). The author built the winning tool and set the weights — [dev.to, 15 May 2026](https://dev.to/luuuc/how-do-you-benchmark-an-mcp-server-you-built-2e8j)

**Spec**
- The latest revision found is 2026-07-28. It removes sessions and the `initialize` handshake, requires a `server/discover` method, and carries protocol version and client capabilities on every request — [official changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- It also moves tasks to an extension, replaces server-initiated requests (sampling, elicitation) with multi-round-trip results, and says servers SHOULD list tools in a deterministic order to help caching — [official changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)

### Inferences
- Skill first: our user already has a shell-capable agent, a CLI is the cheapest interface in the only recent measurement found, and a skill needs no server to maintain through spec changes.
- Expose only the deterministic parts (analysers, verifier). The calling agent already has a model, so the LLM layer would add cost and a second API key.
- Do not expose them yet: the dead-code false positives and the verifier that passes `def broken(:` (facts file, points 3 and 5) would be handed to an agent as ground truth.
- If an MCP server is built: stdio, about 3 tools (for example `analyze_file`, `verify_output`, `compare_behaviour`), capped results, official SDK, spec 2026-07-28.

### Gaps
- No independent, peer-reviewed measurement of MCP vs skill vs CLI for code-quality tools was found.
- Client support levels for the 2026-07-28 revision were not checked.

## 3. Agent Skills standard: fields, clients, evaluation, security, and how to make our frontmatter compatible

### Takeaway
The spec allows exactly six top-level fields. All our skills break it today, in names and in extra keys. The fix is mechanical: valid names, custom data moved out of the frontmatter into a sidecar file, and a short spec-compliant header.

### Cited Findings

**Fields** — [official specification](https://agentskills.io/specification)
- Required: `name` (1-64 characters, lowercase letters, digits and hyphens, must equal the folder name) and `description` (1-1024 characters, what it does and when to use it).
- Optional: `license`, `compatibility` (max 500 characters), `metadata` (map of string keys to string values), `allowed-tools` (space-separated, experimental).
- Recommended size: body under 5,000 tokens and `SKILL.md` under 500 lines, with detail moved to `references/`.
- The reference validator rejects any other top-level key with "Unexpected fields in frontmatter" — [skills-ref validator.py](https://github.com/agentskills/agentskills/blob/main/skills-ref/src/skills_ref/validator.py)
- The client guide recommends lenient loading: warn on a name mismatch or over-long name but load anyway — [client implementation guide](https://agentskills.io/client-implementation/adding-skills-support)

**Clients**
- The official showcase source lists 46 products, including Claude Code, ChatGPT & Codex, Gemini CLI, Cursor, GitHub Copilot, VS Code, Junie, Mistral AI Vibe, OpenCode, Goose, Kiro, Roo Code, Tabnine and Qodo — [clients.jsx](https://github.com/agentskills/agentskills/blob/main/docs/snippets/clients.jsx)
- Repos: [agentskills/agentskills](https://github.com/agentskills/agentskills) 28,386 stars; the installer [vercel-labs/skills](https://github.com/vercel-labs/skills) (`npx skills`) 44,835 stars.

**Evaluation tools**
- The official guide stores cases in `evals/evals.json` and runs each one with and without the skill — [Evaluating skills](https://agentskills.io/skill-creation/evaluating-skills)
- [NVIDIA SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) (5,113 stars, Apache-2.0): quality, security and with/without-skill comparison, with CI templates.
- [agent-skills-eval](https://github.com/darkrishabh/agent-skills-eval) (829, MIT) and [skillgrade](https://github.com/mgechev/skillgrade) (741, MIT).
- Claude Code has `claude plugin eval` for plugins — [Claude Code docs](https://code.claude.com/docs/en/plugins/publish)

**Marketplace security**
- Snyk scanned 3,984 skills from ClawHub and skills.sh in February 2026: 13.4% had a critical issue, 36.82% some issue, 76 were confirmed malicious by human review — [Snyk ToxicSkills](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/) (read through search excerpts)
- Scanners overstate it: marketplace scanners flagged up to 46.8% of skills, but only 0.52% stayed suspicious once the linked repository was analysed — [arXiv 2603.16572, revised 1 June 2026](https://arxiv.org/abs/2603.16572)
- Unit 42 still found five malicious skills on ClawHub that had passed its scanners between February and May 2026 — [Unit 42, 23 June 2026](https://unit42.paloaltonetworks.com/?p=182742)

**Our skills (local check, `assist/skills/*/SKILL.md`)**
- There are 9 skill folders: 8 with the v3.0 header and an older `testing`.
- Names such as `pytest_generation` and `code_review` use underscores, which the spec forbids. `refactor`, `testing` and `documentation` are valid names.
- Extra top-level keys: `version`, `applies_to`, `priority`, `inject_position`, `max_output_words`, `task_type`, `inputs`, `outputs`, `process`, `verifier`, `self_check_persona` and others.
- `python_generation` (684 lines), `refactor` (638) and `documentation` (539) exceed the 500-line advice.

### Inferences
Recommended mapping (own proposal, based on the spec above):

```
pytest-generation/
  SKILL.md          # only spec fields
  runtime.yaml      # inputs, outputs, process, verifier, priority, personas (typed with Pydantic)
  references/       # long rules
  evals/evals.json
```
```yaml
---
name: pytest-generation
description: Generates pytest tests that pin the observable behaviour of a Python file. Use when a file has no tests or before a refactor.
license: MIT
compatibility: Requires Python 3.10+ and uv
metadata:
  version: "3.0"
  runtime-config: "runtime.yaml"
---
```
- A sidecar is better than flattening into `metadata`: that field holds only strings, while `inputs`, `process` and `verifier` are nested.
- Other clients will ignore `runtime.yaml`. Any rule that must hold elsewhere has to be in the body, or in a script the skill calls (`uvx <package> verify ...`).
- Run `skills-ref validate` in CI. Do it during v0.3.0, which already reworks skill loading.
- Security posture that can be a selling point: no network calls or remote downloads in skill scripts, pinned package version, readable source.

### Gaps
- Behaviour of each of the 46 clients with unknown top-level fields was not tested.

## 4. CI and package channels: pre-commit, GitHub Action, SARIF, PyPI trusted publishing, uv/uvx

### Takeaway
All channels are free and well documented, but the project cannot use any of them today: a wheel built from it lacks its registry and skills. Fixing that comes before any marketing.

### Cited Findings

**Blockers found (local check, wheel built from a copy of HEAD d30ed35)**
- The wheel contains no `registry.yaml` and no `SKILL.md`, because `config/` sits outside the package and no package data is declared. `assist/core/registry.py` loads `registry.yaml` from a path relative to the source tree. Confirmed by installing the wheel in a clean virtual environment: `Registry()` fails with `FileNotFoundError ... site-packages\config\registry.yaml`.
- README and `pyproject.toml` say MIT and the README points to a `LICENSE` file, but no such file is in the repo.
- Undeclared `rich` and `python-dotenv` and the 0.1.0 / 0.2.0 version mismatch are already in the facts file.

**PyPI and uv**
- Trusted Publishing swaps a CI identity token for a PyPI token valid 15 minutes, so no long-lived secret is stored — [PyPI docs](https://docs.pypi.org/trusted-publishers/). The setup page covers GitHub Actions, GitLab CI/CD, Google Cloud and ActiveState — [PyPI docs](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)
- `uvx` runs a tool in a temporary isolated environment, separate from the project. Tools that need the project installed, such as pytest, should use `uv run` — [uv docs](https://docs.astral.sh/uv/guides/tools/)

**GitHub code scanning (SARIF)**
- Accepts only SARIF 2.1.0; max 10 MB compressed; the top 5,000 results are kept; needs stable rule ids and paths to avoid duplicate alerts — [GitHub docs](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning)
- Private repositories need a GitHub Code Security licence — [GitHub docs](https://docs.github.com/en/code-security/concepts/code-scanning/about-code-scanning)

**pre-commit**
- [pre-commit](https://github.com/pre-commit/pre-commit): 15,747 stars, 159 million downloads last month; [prek](https://github.com/j178/prek), a Rust drop-in alternative, has 8,989 stars.
- Skylos ships hooks through one [`.pre-commit-hooks.yaml`](https://github.com/duriantaco/skylos/blob/main/.pre-commit-hooks.yaml) file.

**Claude Code plugins**
- Own marketplace: one `marketplace.json` in the repo, no submission form. Anthropic's directory: GitHub repo, validation and review, and a paid claude.ai plan to submit. The official `claude-plugins-official` marketplace does not take submissions through that portal — [Claude Code docs](https://code.claude.com/docs/en/plugins/publish)

**Where teams check AI code**
- 81% at review/PR, 51% in CI, 43% while the agent writes; only 20% do all three — [Sonar survey 2027 edition, fieldwork Sept 2026, n=1,021 for this item](https://www.sonarsource.com/developer-survey-report-2027.pdf)

### Inferences
Suggested order (judgement):
1. Package fix, LICENSE file, CI, Trusted Publishing, then `uvx <package>`.
2. Skill/plugin that calls the CLI. This reaches the "while the agent writes" step, the least covered of the three.
3. Pre-commit hook and Action running **deterministic checks only**. An LLM call on every commit adds delay, cost, a key and non-determinism. LLM review belongs to a manual or PR step.
4. SARIF for deterministic findings only. LLM wording changes between runs and would create unstable alerts.
5. MCP, if users ask.
- To execute a user's tests, the tool must run inside the project environment, not a bare `uvx` one. This affects the design of any behaviour check.
- PyPI is deferred to v1.0+ in the roadmap. It should move much earlier, since every other channel depends on it.

### Gaps
- Whether the package name is free on PyPI was not checked, because the brief forbids putting the project's name in queries. The owner must check it.
- No data was found comparing how many users each channel brings.

## 5. Is there evidence of demand for each niche?

### Takeaway
Demand for verifying AI-written code is well documented, though mostly by vendors that sell verification. Privacy concern in the EU is real. Education, legacy Python and Italian output have weak or no market evidence.

### Cited Findings

**Verification of AI-generated code — strong**
- Sonar, 1,026 developers and managers, September 2026: 76% say they generate AI code faster than they can verify it; 48% say reviewing AI code takes more effort than human code (38% a year earlier); 77% say strong verification tools raise their trust — [Sonar 2027 report](https://www.sonarsource.com/developer-survey-report-2027.pdf)
- Same survey, opposite signals: trust that AI code is correct rose from 29% to 45%, and those who completely agree they always check it fell from 48% to 39%. Sonar sells code verification.
- Stack Overflow 2026, over 30,000 responses: nearly half trust AI output only when they can easily verify it; 6.6% would trust it for important decisions; 78.7% value source attribution — [IT Brief, 7 Oct 2026](https://itbrief.com.au/story/stack-overflow-survey-shows-developers-trust-ai-with-caveats) (secondary source)
- CloudBees Europe, 450 IT leaders, October 2026: 34% say checking AI code takes at least as long as AI saves — [press release, 24 Nov 2026](https://www.generation-nt.com/communiques-presse/new-study-from-cloudbees-eurathe-state-of-code-abundance-2026-the-2085005) (vendor)

**Local / private use in regulated EU companies — good, vendor-sourced**
- Data sovereignty restricted the choice of AI coding tools for 64% of leaders in Germany, 58% in France, 41% in the UK (150 per country; Italy not covered) — [CloudBees](https://www.generation-nt.com/communiques-presse/new-study-from-cloudbees-eurathe-state-of-code-abundance-2026-the-2085005)
- Global: 17% of organisations host external models internally, 26% in financial services (n=106). 18% use mainly or only open-weight models, 29% in healthcare (n=69, directional) — [Sonar 2027 report](https://www.sonarsource.com/developer-survey-report-2027.pdf)
- Exposure of sensitive company or customer data was the top AI concern in Sonar's previous survey and is still in the top three (exact value not readable from the extracted chart) — [Sonar 2027 report](https://www.sonarsource.com/developer-survey-report-2027.pdf)

**Education — interest, no adoption data**
- A 2026 randomised study in an introductory Python course found that the form of AI feedback matters and its quality must be evaluated — [arXiv 2606.08807](https://arxiv.org/abs/2606.08807) (search excerpt)
- JetBrains Research combined static analysis and LLMs for next-step hints in 2024 — [arXiv 2410.09268](https://www.arxiv.org/pdf/2410.09268) (search excerpt)

**Legacy Python without tests — indirect and old**
- About 38% of roughly 20,000 GitHub projects had no tests, all languages, a study from about 2013 — [Kochhar et al. slides](https://www.slideshare.net/pavneetkochhar/an-empirical-study-of-adoption-of-software-testing-in-open-source-projects)
- 68% of open-source deep learning projects in one 2024 study had no unit tests — [arXiv 2402.16546](https://arxiv.org/pdf/2402.16546) (search excerpt)
- 85% of Sonar respondents' teams use AI for refactoring, up from 72% — [Sonar 2027 report](https://www.sonarsource.com/developer-survey-report-2027.pdf)
- Counter-signal: [Pinion](https://github.com/namojo/pinion), built for exactly this niche, has 0 stars and 53 downloads last month.

**Italian output — no evidence**
- No survey or study on demand for Italian output from code tools was found.
- Closest study: students prompting in Arabic, Chinese or Portuguese felt more expressive but often did better in English — [arXiv 2412.12800](https://arxiv.org/abs/2412.12800) (search excerpt)

### Inferences
- **Best wedge:** "Before you accept a refactor of untested Python, show me what changed in behaviour." It joins documented demand (verification, AI refactoring) with thin supply (execution-based, Python, human decides) and with our existing test/refactor protocol. Our tool does not execute anything yet, so this is a direction, not a present strength.
- Low traction for Pinion can mean weak demand or no distribution: it had one day of activity. Test demand before building much, for example by running a prototype on 5-10 real untested repos and showing the results.
- Local model support is needed to be considered in EU regulated firms, but CodeFox, `acr`, Pinion and quinny already offer it.
- Regulated companies rarely buy from a solo maintainer without support or security guarantees (judgement, no source). Treat them as a later audience.
- Italian output costs little and helps teaching or local consultancies. English should be the default for README, CLI and PyPI.

### Gaps
- JetBrains Python Developers Survey 2026 (15,000+ responses) loads its charts dynamically. Figures for pytest, type checkers, uv and Italy could not be read; [raw data](https://www.jetbrains.com/lp/python-developers-survey-2026/answers/) is downloadable.
- No DORA 2026 percentage on verification or review was found.
- No current, Python-only figure for projects without tests was found.
- No Italy-specific data on any of these niches was found.

## 6. Do the EU AI Act or the Cyber Resilience Act matter?

### Takeaway
Very little while the tool is free, open source and not monetised. This changes if it is sold or bundled in a paid product. This is a reading of official pages, not legal advice.

### Cited Findings
- **AI Act:** Article 2(12) excludes AI systems released under free and open-source licences, unless they are placed on the market or put into service as high-risk systems or fall under Article 5 or 50 — [European Commission AI Act Service Desk](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2)
- The 2026 Digital Omnibus on AI, Regulation (EU) 2026/1744, delayed high-risk duties to 2 December 2027 (Annex III) and 2 August 2028 (Annex I) — [European Parliament](https://www.europarl.europa.eu/legislative-train/package-digital-package/file-digital-omnibus-on-ai) (search excerpt)
- **CRA:** open-source products not monetised by their manufacturer are outside scope, and the act does not apply to people contributing code to projects not under their responsibility — [European Commission, updated 30 Nov 2026](https://digital-strategy.ec.europa.eu/en/policies/cra-open-source)
- "Stewards" are legal persons giving sustained support to open-source products meant for commercial use — [European Commission](https://digital-strategy.ec.europa.eu/en/policies/cra-open-source)
- Manufacturers must report exploited vulnerabilities since 11 September 2026; stewards from 11 December 2027 — [European Commission](https://digital-strategy.ec.europa.eu/en/policies/cra-reporting)

### Inferences
- A solo, unpaid maintainer is neither a manufacturer nor a steward on this reading.
- Regulation is a weak selling point. Do not claim "AI Act compliant". A useful, honest claim is: runs locally, deterministic checks need no model, a person decides. "Runs locally" holds only once local models are supported.
- Low-cost hygiene that business users ask for: LICENSE, SECURITY.md, Trusted Publishing.

### Gaps
- Whether Article 50 (transparency) touches a code-generating CLI was not analysed.
- How paid support, donations or a paid tier affects CRA status needs the Commission's detailed guidance or a lawyer.
