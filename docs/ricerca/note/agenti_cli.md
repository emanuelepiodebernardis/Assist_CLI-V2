# General-purpose terminal coding agents (state at 23 December 2026)

Reading guide. "API GitHub" = figure read directly from the GitHub/PyPI/npm public APIs on 2026-12-23. "[snippet]" = seen only in a search summary, page not opened. "[vendor]" = claim by the maker of the tool. Statements about our tool come from `00_fatti_progetto.md` ("codice del progetto").

## 1. State, price, license, adoption, maintenance of the incumbents

### Takeaway
Claude Code, Codex, OpenCode, Goose and OpenHands ship releases weekly or daily. Three names changed status in 2026: Gemini CLI is now enterprise/API-key only (successor: Antigravity CLI), Cline was acquired by Replit on 16 December 2026, and upstream Aider is nearly dormant (last PyPI release February 2026, last push May 2026). No solo project competes on breadth here.

### Cited Findings

| Tool | License | GitHub stars | Last release / push | Price model |
|---|---|---|---|---|
| Claude Code | Proprietary ([LICENSE](https://github.com/anthropics/claude-code/blob/main/LICENSE.md)) | [160,246](https://api.github.com/repos/anthropics/claude-code) | v2.1.357, 2026-12-23 | Subscription or API tokens |
| Codex CLI | Apache-2.0 | [139,800](https://api.github.com/repos/openai/codex) | v0.180.0, 2026-12-23 | ChatGPT plan or API key |
| Gemini CLI | Apache-2.0 | [110,205](https://api.github.com/repos/google-gemini/gemini-cli) | nightly 2026-12-18 | Enterprise license or paid API key only |
| Aider | Apache-2.0 | [50,578](https://api.github.com/repos/Aider-AI/aider) | last push 2026-05-22; PyPI 0.86.2, 2026-02-12 | Free, bring your own key |
| OpenCode | MIT | [235,666](https://api.github.com/repos/anomalyco/opencode) (repo moved from sst/ to anomalyco/) | v2.6.7, 2026-12-22 | Free; optional paid model plans |
| Cline | Apache-2.0 | [72,316](https://api.github.com/repos/cline/cline) | v4.1.30, 2026-12-16 | Hosted accounts being wound down |
| Goose | Apache-2.0 | [58,135](https://api.github.com/repos/aaif-goose/goose) (repo moved from block/ to aaif-goose/) | v1.64.0, 2026-12-17 | Free, bring your own key [snippet] |
| OpenHands | MIT (as reported by the API) | [96,204](https://api.github.com/repos/OpenHands/OpenHands) | v1.59.0, 2026-12-23 | Free, bring your own key for the CLI [snippet] |

Adoption
- npm downloads, week 16-22 Dec 2026: Codex 29.5M, Claude Code 15.3M, OpenCode 4.0M, Gemini CLI 0.62M — npm API ([codex](https://api.npmjs.org/downloads/point/last-week/@openai/codex), [claude-code](https://api.npmjs.org/downloads/point/last-week/@anthropic-ai/claude-code), [opencode](https://api.npmjs.org/downloads/point/last-week/opencode-ai), [gemini-cli](https://api.npmjs.org/downloads/point/last-week/@google/gemini-cli)). Downloads include CI and automatic updates; they are not users.
- Aider still gets about 52,000 PyPI downloads a week — [pypistats](https://pypistats.org/api/packages/aider-chat/recent)
- Stack Overflow 2026: among coding agents, Claude Code 66% and GitHub Copilot 59% — [SO Survey 2026, AI](https://survey.stackoverflow.co/2026/ai). The denominator is not clear from the extraction, and Codex did not appear in it.

Prices
- Claude: Pro $20/month ($17 annual), Max $100, Ultra $200, Team standard seat $25 ($20 annual). The Free plan does not include Claude Code — [claude.com/pricing](https://claude.com/pricing)
- Claude Code in enterprise deployments: average about $13 per developer per active day, $150-250 per month; below $30 per active day for 90% of users [vendor] — [Claude Code costs](https://code.claude.com/docs/en/costs)
- Codex: included in ChatGPT Free, Go $8, Plus $20, Pro from $100, Business $20-25 per user; or pay-as-you-go API key without cloud features such as GitHub review — [Codex pricing](https://learn.chatgpt.com/docs/pricing)
- OpenCode Go: $10/month, Go Plus $40, Teams $20 per member — [OpenCode Go](https://opencode.ai/docs/go/)

Status changes
- Gemini CLI stopped serving free, AI Pro and AI Ultra users on 2026-06-18. Antigravity CLI (`agy`, written in Go) replaces it, keeping Skills, Hooks, Subagents and Extensions but not full parity at launch — [Google Developers Blog, 2026-05-19](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)
- The Gemini CLI README now says it is for enterprise Code Assist licenses and is not tuned for Gemini 4+ — [README](https://github.com/google-gemini/gemini-cli)
- Replit acquired Cline (announced 2026-12-16). Code stays Apache-2.0 — [Replit](https://www.replit.com/news/replit-acquires-cline) [snippet]. New sign-ups are closed and credits are usable until 2027-01-15 — [cline.bot/pricing](https://cline.bot/pricing)
- Aider's active community fork is cecli (formerly aider-ce), created because upstream was slow to update — [aider-ce on PyPI](https://pypi.org/project/aider-ce/0.96.10/) [snippet]. It is current: `cecli-dev` 1.18.1, 2026-12-16 — [PyPI API](https://pypi.org/pypi/cecli-dev/json)

### Inferences
- Aider is the best source of ideas for a Python tool (Python, Apache-2.0, readable code), but a poor dependency.
- The Gemini CLI and Cline events show that vendor-tied tools can lose their free access or hosted service within weeks. A small tool with a configurable endpoint has a real, if modest, argument here. Ours is Anthropic-only today, so it cannot yet make it.

### Gaps
- Antigravity CLI's license and free-tier limits not verified; secondary sources conflict.
- No statement found from Aider's maintainer on the project's future. "Nearly dormant" is inferred from dates.
- Goose/OpenHands paid tiers not checked on vendor pages.

## 2. Mechanisms worth borrowing

### Takeaway
Best value for a small non-editing Python tool: (a) a ranked, token-budgeted repo map as in Aider, (b) real linter/type-checker/test results as facts, (c) a separate falsification step that sees the evidence, (d) schema-constrained output with cost reporting, (e) AGENTS.md reading and Agent Skills-compatible frontmatter. Subagents, agent teams and a general agent loop are poor fits.

### Cited Findings

Repo map (Aider, Apache-2.0)
- tree-sitter extracts definitions and references; files are graph nodes, dependencies are edges, and a ranking algorithm selects what fits the budget (`--map-tokens`, default 1k) — [Aider, 2023-10-22](https://aider.chat/2023/10/22/repomap.html), [repo map docs](https://aider.chat/docs/repomap.html)
- Details read in source ([repomap.py](https://github.com/Aider-AI/aider/blob/main/aider/repomap.py), 867 lines): `networkx.pagerank` with personalization; edge weight x10 for identifiers mentioned by the user; x10 for snake/kebab/camel-case names of 8+ characters; x0.1 for names starting with `_`; x0.1 for names defined in more than 5 places; x50 when the referencing file is in the chat; reference counts damped by square root; tag cache on disk keyed by mtime; budget multiplied by 8 when no file is in the chat, within the context window.

Lint/test loop
- Aider lints each edited file by default and tries to fix errors; auto-test is off by default and needs `--auto-test` plus a test command. The contract is simple: non-zero exit code plus stdout/stderr — [lint and test docs](https://aider.chat/docs/usage/lint-test.html)

Architect/editor split
- One model reasons, another formats the edit. Pass rate on Aider's own benchmark: o1-preview alone 79.7%, with an editor model 85.0%; Claude 3.5 Sonnet 77.4% alone, 80.5% paired with itself — [Aider, 2024-09-26](https://aider.chat/2024/09/26/architect.html). Old models.

LSP
- Claude Code: optional plugin per language. For Python it uses `pyright-langserver`; errors and warnings reach the model after each edit, and there is a read-only symbol lookup tool — [code intelligence](https://code.claude.com/docs/en/plugins/code-intelligence)
- OpenCode: built-in LSP support (pyright for Python) but **disabled by default** — [OpenCode LSP](https://opencode.ai/docs/lsp/)

Hooks, subagents
- Hooks can filter data before the model sees it, e.g. keep only the last 100 lines of test output — [Claude Code costs](https://code.claude.com/docs/en/costs)
- Agent teams use about 7x the tokens of a standard session when teammates run in plan mode [vendor] — [same page](https://code.claude.com/docs/en/costs)

Headless / CI
- `claude -p` offers `--output-format json`, `--json-schema`, `total_cost_usd` in the payload, and accepts piped input — [headless docs](https://code.claude.com/docs/en/headless)
- `codex exec` is read-only by default, with `--json`, `--output-schema` and `-o` — [non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode)
- Official GitHub Actions: [claude-code-action](https://github.com/anthropics/claude-code-action) (MIT), [codex-action](https://github.com/openai/codex-action) (Apache-2.0)

Agent Skills (SKILL.md)
- Required: `name` (max 64 characters, lowercase/digits/hyphens, equal to the directory name) and `description` (max 1024). Optional: `license`, `compatibility`, `metadata` (string-to-string map for client-specific properties), `allowed-tools` (experimental) — [specification](https://agentskills.io/specification)
- Progressive disclosure: about 100 tokens of metadata at startup, body under 5,000 tokens recommended, resources on demand. Validator: `skills-ref validate` — [same](https://agentskills.io/specification)
- Repository Apache-2.0, 28,386 stars — [API GitHub](https://api.github.com/repos/agentskills/agentskills)

AGENTS.md
- Plain Markdown instructions file, used by over 60k open-source projects [vendor], stewarded by the Agentic AI Foundation under the Linux Foundation — [agents.md](https://agents.md)
- Codex reads a `## Code Review Rules` section from the AGENTS.md nearest each changed file, and advises starting with two or three concise rules and leaving formatting/lint to CI — [Codex GitHub review](https://learn.chatgpt.com/codex/integrations/github)
- Claude Code uses `REVIEW.md` for review-only rules — [local review](https://code.claude.com/docs/en/code-review-local)

MCP
- Claude Code's own docs call CLI tools more context-efficient than MCP servers, because they add no per-tool listing — [costs](https://code.claude.com/docs/en/costs)

### Inferences

| Mechanism | Borrow? | Why, for our tool |
|---|---|---|
| Ranked repo map with budget | Yes, first | Replaces the unranked ~52k-character project dump. For Python-only, stdlib `ast` can supply definitions/references, so tree-sitter is needed only for multi-language |
| Cross-file references from the same graph | Yes | Would also address the dead-code false positives (301 of 348 functions flagged) |
| Exit-code contract with ruff/mypy/pytest | Yes, read-only | Turns "behaviour preserved" from a prompt claim into evidence, without editing user code. Running generated tests needs a temp directory and explicit opt-in |
| JSON schema output + cost in payload | Yes | Fixes silent `{}` on JSON failure and missing cost reporting |
| AGENTS.md / REVIEW.md reading | Yes, cheap | Reuses rules users already wrote |
| Agent Skills compatibility | Yes, cheap | Move custom fields (`inputs`, `outputs`, `process`, `verifier`) out of the top level. `metadata` values must be strings, so nested structures need a sidecar file or string encoding |
| LSP | Later | Running `pyright`/`mypy` once per command gives most of the value for one-shot commands |
| Architect/editor | No | The tool does not apply edits |
| Subagents, teams, general loop | No | Cost and non-determinism; contrary to project philosophy |
| MCP server | Later | A clean CLI with JSON is already callable by every agent; a published skill is a cheaper distribution route |

- If Apache-2.0 code is copied (rather than the idea reimplemented), the license text, notices and a statement of changes must be kept. Claude Code is proprietary: borrow concepts only.

### Gaps
- The list of clients supporting Agent Skills could not be extracted from agentskills.io.
- No controlled measurement found of the repo map's isolated effect on review quality.

## 3. Documented weaknesses and complaints, with data

### Takeaway
The strongest evidence supports three complaints: agents break explicit constraints, they claim success wrongly, and verification stays with the human. The evidence on speed is now ambiguous: the famous "19% slower" is outdated by METR's own account. Cost is a weaker complaint than often assumed.

### Cited Findings

Field study of real sessions (EMNLP 2026): 20,574 sessions, 1,639 repositories, 16,118 validated misalignment episodes — [arXiv:2605.29442](https://arxiv.org/html/2605.29442)
- Share of episodes (overlapping): constraint violation 38.33%, misread intent 26.95%, **inaccurate self-reporting 22.58%**, faulty implementation 17.82%, wrong project diagnosis 11.56%, **unrequested changes 10.20%**.
- CLI vs IDE: constraint violation 49.49% vs 32.26%; inaccurate self-reporting 26.66% vs 20.36%; faulty implementation 8.49% vs 22.89%.
- 90.50% of episodes cost only effort and trust; hard-to-reverse damage is 0.07% (11 episodes).
- Of the 9.33% with visible resolution, 91.49% needed developer pushback; 2.99% were self-corrected.
- Misalignment per turn is falling, but the share of constraint violations and self-reporting failures is rising.
- These are shares of *problem episodes*, not of all sessions, and only count what a developer visibly corrected.

Agent pull requests
- 33k agent-authored PRs: unmerged ones are larger, touch more files and fail CI more often; bug-fix and performance tasks do worst. Rejection reasons in 600 PRs include lack of reviewer engagement, duplicates and unwanted features — [arXiv:2601.15195, January 2026](https://arxiv.org/abs/2601.15195)

Productivity
- METR early 2025 RCT: tasks took 19% longer with AI (CI +2% to +39%). Late 2025 follow-up: -18% (CI -38% to +9%) for 10 returning developers, -4% (CI -15% to +9%) for 47 new ones. METR calls the data "very weak evidence", probably understating the speedup because developers avoid tasks without AI — [METR, 2026-02-24](https://metr.org/blog/2026-02-24-uplift-update/)

Trust
- Stack Overflow 2026: 48% trust AI when they can easily validate the answer; only 16% extend this to most non-critical tasks — [SO 2026](https://survey.stackoverflow.co/2026/ai). 6.6% would trust it for important decisions; 78.7% rate source attribution important — [IT Brief, 2026-10-06](https://itbrief.co.uk/story/stack-overflow-survey-shows-developers-trust-ai-with-caveats)
- Stack Overflow 2025 (older): trust in accuracy 29%, down from 40%; 66% frustrated by "almost right" answers; 45% say debugging AI code takes longer; 87% worry about agent accuracy — [SO blog, 2025-12-29](https://stackoverflow.blog/2025/12/29/developers-remain-willing-but-reluctant-to-use-ai-the-2025-developer-survey-results-are-here/) [snippet]
- DORA 2025 (nearly 5,000 respondents): 90% use AI, over 80% perceive higher productivity, 30% have little or no trust in AI code; AI adoption is negatively associated with delivery stability — [Google Cloud, 2025](https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report)

Cost
- Among reasons for switching AI tool, 25% cite quality, 6% lower cost, 3.3% a tool that became too expensive, limited or unavailable — [SO 2026](https://survey.stackoverflow.co/2026/ai)

### Inferences
- "Never edits code" structurally removes unrequested edits and hard-to-reverse damage. It does **not** remove false claims of success: our quality score comes from the same model that wrote the draft, and our verifier hardcodes `coherent_with_task=True`. We currently share the incumbents' weakness on exactly the point we would use to differentiate.
- "Trust when easy to verify" (48% vs 6.6%) is the best data-backed positioning: every finding should carry file, line, and the tool or rule that proves it.
- Do not use "AI makes developers 19% slower" as a current argument, nor "cheaper" as the main message.

### Gaps
- The DORA 2026 AI-ROI report ("verification tax") was found only through secondary sources; original not opened. Do not quote figures.
- SO 2026 values for "almost right" were not found; use the 2025 figure with its date.
- No reliable dataset of complaints per individual tool was found.

## 4. Do built-in review commands make a standalone reviewer redundant?

### Takeaway
For anyone already paying for Claude Code or Codex: largely yes, as a generic "LLM reviews my diff" command. What is not redundant is review quality, which remains poor everywhere, and the deterministic approach. But that niche already has a strong open-source occupant: Alibaba's Open Code Review.

### Cited Findings

What incumbents ship
- Claude Code `/code-review` (alias `/review`): on every plan; targets branch, commit range, PR, file or directory; effort levels; report-only unless `--fix`; severities; reads CLAUDE.md and REVIEW.md; works headless — [docs](https://code.claude.com/docs/en/code-review-local). Neighbours: `/simplify` (cleanup) and `/verify` (runs the app) — [same](https://code.claude.com/docs/en/code-review-local)
- Ultrareview: cloud fleet, each finding independently reproduced [vendor], typically $5-25 and 5-15 minutes, 3 one-time free runs on Pro/Max/Ultra — [docs](https://code.claude.com/docs/en/ultrareview)
- Managed Code Review for GitHub PRs: Team/Enterprise only, parallel agents plus a verification step, billed on tokens. It reads code **without building or running it** — [docs](https://code.claude.com/docs/en/code-review), [costs](https://code.claude.com/docs/en/code-review-costs)
- Codex `/review`: base branch, uncommitted changes, commit or custom instructions; does not modify the working tree; separate `review_model` possible — [docs](https://learn.chatgpt.com/docs/code-review.md?surface=cli). On GitHub it reports only P0/P1 — [docs](https://learn.chatgpt.com/codex/integrations/github)
- OpenCode: the agents page documents read-only Plan and Explore agents and a user-made `reviewer` example, not a built-in review command — [docs](https://opencode.ai/docs/agents/). The paper below says OpenCode does ship built-in review: **conflict, unresolved**.

How good are they?
- AACR-Bench (200 PRs, 10 languages, 1,505 expert-verified comments): Open Code Review F1 17.9-25.1%, precision 25-38%, recall 12-20%; Claude Code `/code-review` F1 10.9-14.1%, precision 7-16%, recall 13-29%; Codex (GPT-5.5) F1 8.4%, precision 28%, recall 5%. 5-15x fewer tokens than Claude Code; comparable to Codex — [arXiv:2608.09290, August 2026](https://arxiv.org/abs/2608.09290)
  - Caveats: authors are partly Alibaba, which makes the winning tool. Claude Code was v2.1.169 (now v2.1.357). The text gives 4,580 Claude Code comments where the table shows 5,980. Our text search found no ablation isolating each mechanism.
- CR-Bench-v2 (174 verified instances): the best agents find about 33% of known defects; Gemini Code Assist 8.1%, though 78% of its comments are useful. A self-reflection pass raised detection and usefulness on every backbone. Authors' advice: assist reviewers, do not gate merges — [arXiv:2611.02566](https://arxiv.org/abs/2611.02566)
- SWE-PRBench (independent researcher, 8 models including Sonnet 4.6, 100-PR sample): 15-31% of human-flagged issues found with the diff only. **All 8 models got worse as more context was added**; a 2,000-token diff-plus-summary prompt beat a 2,500-token full-context prompt — [arXiv:2603.26130](https://arxiv.org/html/2603.26130v1)

The closest rival: Open Code Review
- CLI, Apache-2.0, 60.3k stars; `ocr review`, `ocr scan --path`, JSON output; GitHub Actions/GitLab/Gerrit integration; installable as a skill in Claude Code, Codex and others; a delegation mode uses the host agent's model with no extra key — [GitHub](https://github.com/alibaba/open-code-review), [README](https://raw.githubusercontent.com/alibaba/open-code-review/main/README.md)
- Its three deterministic points: rule-based selection of files and criteria; six tools with bounded output instead of a shell; an independent reflector that sees only the diff, tries to falsify each comment, and may only remove comments — [arXiv:2608.09290](https://arxiv.org/abs/2608.09290)
- The README does not mention running static analyzers or tests — [README](https://raw.githubusercontent.com/alibaba/open-code-review/main/README.md)

### Inferences

Honest redundancy check, command by command:

| Our command | Redundant for a Claude Code/Codex user? |
|---|---|
| review, diff | Mostly yes. `diff` today is weaker: it passes no static analysis at all |
| generate, refactor, test | Yes, and incumbents can run the result; we do not |
| explain | Yes |
| repo overview | Mostly yes; a deterministic, zero-token version would be different |

What can remain distinctive, if built:
1. **Evidence-first Python review**: every finding tied to a deterministic fact (ruff, mypy, AST, cross-file references), labelled "proven" or "model opinion". We found no incumbent documenting this, but did not search exhaustively.
2. **A `--no-llm` mode**: facts only, repeatable, free, offline.
3. **Predictable cost**: a fixed maximum number of calls (draft plus at most 2 corrections), with cost printed.
4. **Complement, not rival**: publish it as a skill/CLI that Claude Code or Codex calls to obtain Python facts. Open Code Review's delegation mode shows the pattern.

What the studies imply for our design:
- The self-check must receive evidence. Open Code Review's reflector sees the diff but not the author's reasoning; ours sees the draft but **not the source code**, roughly the opposite, so it cannot falsify anything.
- A bounded reflection pass is defensible (CR-Bench-v2), so keep the loop and fix its input.
- More context is not better (SWE-PRBench): favours a ranked, budgeted map over the full project dump.
- A false fact presented as truth is worse than no fact: fix the dead-code detector before promoting "deterministic context".
- A small labelled set of real Python bugs, measuring precision and recall, would make quality claims checkable.

Bottom line: do not position the tool as a general agent or a generic AI reviewer. Position it as a small, predictable, evidence-based Python second opinion that never touches code. Today the project does not yet meet that description; the fixes above are prerequisites.

### Gaps
- No fully independent head-to-head of current Claude Code and Codex review commands was found.
- Built-in review commands in Goose, OpenHands, Cline and Antigravity CLI: not found, not proof of absence.
- Open Code Review's star count (60.3k) is as shown by the page; its organic adoption was not checked.
