# AI code review and hybrid "static analysis + LLM" tools (state: 23 December 2026)

Reading guide. Evidence labels: **[IND]** = independent or academic; **[VENDOR]** = run or published by a seller of a ranked tool; **[DOC]** = official documentation; **[LOCAL]** = measured by me on 2026-12-23 on the project; **[SNIPPET]** = seen only through a search summary, primary page not opened. Unless another date is given, web pages were read on 2026-12-23. arXiv papers are preprints unless a venue is stated.

## 1. Who already combines static analysis with LLMs, and how? Price, license, local use

### Takeaway
The core idea (deterministic facts fed to an LLM reviewer) is not unique: CodeRabbit, Semgrep, GitHub Copilot code review, and the open-source Open Code Review and Skylos all do a version of it. The real difference is in how facts are used: the strong products treat tool output as *hints to verify* or as a *candidate generator*, whereas the project injects it as ground truth.

### Cited Findings

**How each one combines the two**

| Tool | Static analysis + LLM? | Mechanism |
|---|---|---|
| CodeRabbit | Yes, the closest commercial relative | Passes linter findings to the review model "as hints"; the model checks each one in context, chooses which become comments and drops false positives. Findings on lines that a comment covers go in a collapsed "Tools" section — [CodeRabbit docs](https://docs.coderabbit.ai/tools) [DOC] |
| Semgrep Multimodal | Yes, deepest integration | Pattern matching, control flow and data flow generate candidates; a slice (functions, call paths, sources, sinks) is built per candidate; the LLM judges the slice; results are deduplicated and filtered — [Semgrep, May 2026](https://semgrep.dev/blog/2026/operationalizing-ai-powered-detection/) [VENDOR] |
| GitHub Copilot code review | Yes, by tool calling | LLM detections plus deterministic tools (public preview, Oct 2025) — [GitHub changelog 2025-10-28](https://github.blog/changelog/2025-10-28-new-public-preview-features-in-copilot-code-review-ai-reviews-that-see-the-full-picture/) [SNIPPET]; CodeQL, ESLint and PMD can be switched on or off by rule — [changelog 2025-11-20](https://github.blog/changelog/2025-11-20-linter-integration-with-copilot-code-review-now-in-public-preview/) [SNIPPET]. The current concepts page names no linters and presents CodeQL under the separate Code Quality product — [GitHub docs](https://docs.github.com/en/copilot/concepts/agents/code-review) [DOC] |
| Copilot Autofix / CodeQL | Yes, in the other direction | CodeQL finds, the LLM proposes the fix — [GitHub docs](https://docs.github.com/en/code-security/concepts/code-scanning/copilot-autofix-for-code-scanning) [SNIPPET]. An agentic version went GA on 2026-10-15 — [changelog](https://github.blog/changelog/2026-10-15-agentic-autofix-for-code-scanning-alerts-general-availability) [SNIPPET] |
| SonarQube | Yes, mainly for fixes | AI CodeFix proposes fixes for analyzer issues (Server: Enterprise and Data Center editions); Sonar docs point to its separate product Gitar for AI PR review — [Sonar docs](https://docs.sonarsource.com/sonarqube-server/2026.6/project-administration/ai-features/overview) [SNIPPET] |
| Snyk Code / DeepCode | Yes | Described as a symbolic + generative hybrid — [Snyk](https://snyk.io/platform/deepcode-ai/) [SNIPPET, vendor claim] |
| Sourcery | Reported as rules engine + LLM | Only a third-party comparison says so — [dev.to](https://dev.to/rahulxsingh/sourcery-vs-codacy-ai-code-review-tools-compared-2026-4lpj) [SNIPPET]; the plans page lists "review rules" without explaining them — [Sourcery docs](https://docs.sourcery.ai/admin/plans/) [DOC] |
| Claude Code Review | No linter step documented | Several agents in parallel, then a verification step against the code, then dedup and severity ranking; it reads code but does not build or run it — [Claude docs](https://code.claude.com/docs/en/code-review) [DOC] |
| Cursor Bugbot | None documented | LLM review with rules files (`.cursor/BUGBOT.md`) and autofix by cloud agent. No separate validation step is described — [Bugbot docs](https://docs.grok.com/build/agents-window/bugbot) [DOC; cursor.com/docs/bugbot now redirects to this domain] |
| Greptile | Not verified | Pricing page only describes codebase/cross-repo context — [Greptile pricing](https://www.greptile.com/pricing) |
| Qodo / PR-Agent | None documented on the pages read | [Qodo pricing](https://www.qodo.ai/pricing/), [PR-Agent README](https://github.com/The-PR-Agent/pr-agent) |

CodeRabbit's catalog for Python includes Ruff, Pylint and Flake8, plus ast-grep, Semgrep, OpenGrep, Betterleaks, TruffleHog and OSV-Scanner — [CodeRabbit tool catalog](https://docs.coderabbit.ai/tools/list.md) [DOC]

**Price, license and local availability**

| Tool | License | Price | Local / CLI |
|---|---|---|---|
| CodeRabbit | Proprietary | Seat price for Essentials $30/dev/month, $24 billed annually; usage pricing in "Carrots" at $1 — [pricing](https://www.coderabbit.ai/pricing). Usage plan: Essentials 1 Carrot per 25 files, max $5 per review — [plans](https://docs.coderabbit.ai/management/plans.md) | CLI in open beta, `coderabbit review --uncommitted`, `--agent` mode, Windows installer, account required — [CLI docs](https://docs.coderabbit.ai/cli/index.md). Free plan: 3 CLI reviews per hour |
| PR-Agent | MIT (GitHub license metadata, read 2026-12-23) | Free, bring your own key | `pip install "pr-agent[github]"`, takes a `--pr_url`. Works with Ollama through LiteLLM. Donated by Qodo to the community and called a "legacy project of Qodo" — [README](https://github.com/The-PR-Agent/pr-agent) |
| Qodo | Proprietary | $30/month for 2,000 pooled credits (~19 reviews, ~$1.55 each); no permanent free tier; on-prem only on Enterprise — [pricing](https://www.qodo.ai/pricing/) | "Pre-PR review skills"; details not found |
| Greptile | Proprietary | Credits at $1: Lite 0.25, Base 1, Plus 3, Apex 10; Core $100/month — [pricing](https://www.greptile.com/pricing) | Self-hosting on Enterprise; CLI not verified |
| Cursor Bugbot | Proprietary | Usage-based. Average of $1.00-1.50 per review is reported second-hand [SNIPPET] | `/review-bugbot` before push — [docs](https://docs.grok.com/build/agents-window/bugbot) |
| Copilot code review | Proprietary | Average per review ~$0.25 (Lite), $1.50 (Balanced), $10 (Max), plus Actions minutes; not on Copilot Free — [docs](https://docs.github.com/en/copilot/concepts/agents/code-review) | `/review` in Copilot CLI and IDEs |
| Claude Code Review | Proprietary | Token usage, no flat price — [costs](https://code.claude.com/docs/en/code-review-costs.md). Managed service: Team and Enterprise only | `/code-review` runs locally on any plan, non-interactive with `claude -p` — [local docs](https://code.claude.com/docs/en/code-review-local) |
| Sourcery | Proprietary | Team $30/month ($24 annual); free for public repos — [plans](https://docs.sourcery.ai/admin/plans/) | CLI not mentioned on that page |
| Semgrep engine | LGPL-2.1 | Community engine free; Multimodal price not checked | Yes, CLI |

- Copilot Autofix is free on public repos; private repos need a Code Security license — [GitHub docs](https://docs.github.com/en/code-security/concepts/code-scanning/copilot-autofix-for-code-scanning) [SNIPPET]

**Open-source relatives closest to a small CLI**
- **Open Code Review** (Alibaba, Apache-2.0, ~60.3k stars): explicitly "deterministic engineering x agent hybrid". Deterministic code does file selection, bundling of related files, rule matching; independent modules handle comment positioning and reflection. JSON output — [repo](https://github.com/alibaba/open-code-review). Its README says general agents suffer from incomplete coverage on large changesets and from "position drift" of line numbers [VENDOR framing].
- **Skylos** (Apache-2.0, v5.13.0, 2026-12-18): framework-aware dead code, security and secrets, all local without an LLM; optional `skylos agent verify` sends dead-code candidates to an LLM for review; `sarif` output — [README](https://github.com/duriantaco/skylos), [PyPI](https://pypi.org/project/skylos/). Closest to the project's dead-code + LLM idea.
- **prism** (MIT, only 5 stars): LLM review CLI with text/JSON/Markdown/SARIF output, secret redaction, caching, seeded-bug eval, Ollama support, and a clear exit-code contract — [repo](https://github.com/dshills/prism)

### Inferences
- "Static facts in the prompt" alone is not a differentiator. The defensible combination is: local, no account, Python-focused, human decides, offline-testable, *verified* facts, Italian output. I found no tool with exactly this mix, but the search was not exhaustive.
- CodeRabbit and Claude Code's local `/code-review` are the most direct substitutes for `diff` and `review`: both run on uncommitted changes from the terminal.

### Gaps
- Snyk, SonarQube, Sourcery and Copilot Autofix details come from search summaries. Third-party Snyk prices conflict; do not quote one.
- Whether Copilot's ESLint/PMD integration has left preview was not confirmed.

## 2. Benchmarks: how well does AI review work?

### Takeaway
Independent studies agree that AI review misses many defects and produces many unusable comments; it suits assistance, not gating. Vendor rankings contradict each other, and each vendor tends to win its own test.

### Cited Findings

**Independent / academic: detection and precision**

| Study | Data | Result |
|---|---|---|
| **SWR-Bench** (FSE 2026) [IND] | PR-level, 3 LLMs per tool | Best system, PR-Review (PR-Agent style): mean precision 15.39%, recall 24.06%, F1 18.73%, 1.26 false positives per PR. Conclusion: high false-positive rates are the main limit — [arXiv 2509.01494](https://arxiv.org/abs/2509.01494) |
| **CR-Bench-v2** (Nutanix, Nov 2026) [IND] | 174 verified Python defects | Strongest agents find about 33% of known defects. Gemini Code Assist: comments useful 78.0% of the time, but only 8.1% of defects found. Authors: agents "should assist human reviewers, not gate merges" — [arXiv 2611.02566](https://arxiv.org/abs/2611.02566) |
| **CRBugBench** (CMU + Microsoft, Oct 2026) [IND, but Microsoft owns GitHub Copilot and the best result uses copilot-cli] | 1,800 tasks | Best agent (claude-opus-5 with copilot-cli) catches 71.9% of bugs in its top 5 comments, up from 47.7% (opus-4.6) five months earlier; up to 25.5% lower on proprietary code — [arXiv 2610.13668](https://arxiv.org/abs/2610.13668) |
| **SWE-PRBench** (Mar 2026) [IND, single author] | 100 of 350 PRs evaluated, 69% Python | 8 models detect 15-31% of human-flagged issues from the diff alone. Claude Sonnet 4.6: detection 0.297, hallucination rate 0.227 — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1) |
| **c-CRAB** (Mar 2026) [IND] | Test-based | PR-Agent, Devin, Claude Code and Codex *together* solve only ~40% of tasks — [arXiv 2603.23448](https://arxiv.org/abs/2603.23448) |

**Independent: do developers accept the comments?**
- 278,790 review conversations, 300 projects: AI suggestions adopted 16.6% of the time vs 56.5% for humans; adopted AI suggestions are associated with larger increases in complexity and size — [arXiv 2603.15911](https://arxiv.org/abs/2603.15911)
- CodeRabbit, 31,073 review/feedback pairs, 239 repos: 36.4% accepted, 7.3% discussed, 56.3% rejected; main reasons are false positives, redundancy, out of scope, and mismatch with intent — [arXiv 2607.03316](https://arxiv.org/abs/2607.03316)
- 12 of 13 review agents have an average signal ratio below 60%; PRs reviewed only by agents merge 45.20% of the time vs 68.37% for human-only — [arXiv 2604.03196](https://arxiv.org/abs/2604.03196) (correlation, not cause)
- What makes a comment get acted on: concise, contains a code snippet, manually triggered, hunk-level (22,000+ comments, 16 tools) — [arXiv 2508.18771](https://arxiv.org/abs/2508.18771). An inline code suggestion is the strongest predictor of resolution; long, complex comments do worse (54,791 comments, 342 Python repos) — [arXiv 2607.21997](https://arxiv.org/abs/2607.21997)

**Vendor-linked rankings (do not treat as neutral)**
- **ReviewBench** (GitHub + Microsoft, 5 Oct 2026; 219 PRs, 187 repos, 19 languages; judge Claude Sonnet 5): built by the owner of a ranked product — [GitHub blog](https://blog.github.com/ai-and-ml/github-copilot/reviewbench-an-open-benchmark-for-ai-code-review/). Leaderboard read 2026-12-23, high-severity issues, F1/precision/recall: Copilot Max 75.7/96.8/62.2; Copilot Balanced 72.7/96.9/58.2; Qodo 68.3/95.3/53.3; Cursor 60.9/96.0/44.5; Greptile 33.4/95.2/20.2 (June run). "Grounded" scores count only findings already labeled, so these precisions look much better than in the academic studies — [review-bench.ai](https://review-bench.ai). Data under CC BY-NC 4.0. Press reported 40.1% for Copilot Balanced at launch — [The New Stack](https://thenewstack.io/github-reviewbench-code-review/) [SNIPPET]; I could not reconcile this with the 72.7% above.
- **Martian Code Review Bench**: Martian does not sell a ranked reviewer, but I could read its numbers only through vendors. Greptile's page (online, 1 Dec 2026), precision/recall/F1: Greptile 84.3/53.0/65.1; Cubic 69.0/59.0/63.6; CodeRabbit 66.8/55.8/60.8; Claude 70.1/53.0/60.3 — [Greptile](https://www.greptile.com/content-library/greptile-martian-code-review-benchmark) [VENDOR]. CodeRabbit, Qodo, Greptile, Baz and Unblocked each advertise a first place on some view of it (search results).
- **Augment's** own test puts Augment first at 59% F-score, Bugbot 49, Greptile 45, CodeRabbit 39, Copilot 25 — [Augment](https://www.augmentcode.com/blog/we-benchmarked-7-ai-code-review-tools-on-real-world-prs-here-are-the-results) [VENDOR, SNIPPET]

### Inferences
- Greptile is first on one list and has 20% recall on another. No single ranking should be cited as "the best tool".
- The gap between ~15% precision (SWR-Bench) and ~95% (ReviewBench grounded) is largely a matter of definitions, as well as newer models. Numbers must not be compared across benchmarks.
- A small seeded-bug set of its own would tell the project more than any public ranking. CR-Bench's two metrics (known-defect detection + usefulness rate) are a simple template, and its data is all Python.

### Gaps
- No independent comparison of all named tools on one dataset. Martian's live leaderboard did not render for me.

## 3. Does static-analysis grounding help? Does wrong context harm?

### Takeaway
It helps when facts are precise and the model is asked to verify them. Dumping raw analyzer output into a review prompt performed worst in the largest test, and false "all is well" facts are more dangerous than false alarms. This bears directly on the project's dead-code and context problems.

### Cited Findings

**Evidence that it helps**
- Injecting SAST findings as *items to verify* ("Verify whether this finding is a true positive") was the best of four defenses: 96.9% detection, recovering 47% (27/57) of baseline misses, at 1x API cost; samples in Python, JavaScript, Java — [arXiv 2602.16741](https://arxiv.org/abs/2602.16741) [IND; 100-sample benchmark, single author]
- Of three ways to combine PMD/Checkstyle with an LLM, prompt injection at inference (RAG) gave the largest accuracy gain over the LLM alone; plain concatenation of the outputs gave no notable accuracy gain — [arXiv 2502.06633](https://arxiv.org/abs/2502.06633) [IND; Java, CodeLlama-7b, partly LLM-judged; accuracy values are only in charts]
- LLM as triager of analyzer alarms: 94-98% of false positives removed with high recall, $0.0011-0.12 per alarm, on 433 Tencent alarms — [arXiv 2601.18844](https://arxiv.org/abs/2601.18844) [IND/industry; one company]
- ZeroFalse (analyzer output as structured contract + traces + CWE knowledge): F1 0.912 on OWASP Java, 0.955 on OpenVuln — [arXiv 2510.02534](https://arxiv.org/abs/2510.02534). SAST-Genius: 225 to 20 false positives vs Semgrep alone — [arXiv 2509.15433](https://arxiv.org/abs/2509.15433)
- Semgrep's own test: deterministic candidates + LLM reach 43.5% recall / 69.4% precision vs 12.6% / 71.4% for Opus 4.8 with a guided prompt — [Semgrep, 12 Jun 2026](https://semgrep.dev/blog/2026/3-5x-more-true-positives-how-we-benchmark-ai-powered-detection/) [VENDOR]. On IDOR: recall 59.9% but precision 57.5%, vs 13.9% and 80.1% for Claude Security — [Semgrep, 27 Aug 2026](https://semgrep.dev/blog/2026/idor-detection-benchmark-semgrep-multimodal) [VENDOR]. The gain is in recall, not precision.

**Evidence that raw, noisy or false context harms**
- **SWR-Bench**: Hybrid-Review, i.e. simple prompting + raw static-analysis reports, was the *worst* tool: precision 2.79%, F1 4.87%, 6.18 false positives per PR. The simple prompt without the reports (LLM-Review): 9.22%, 12.49%, 1.90. Authors: "simply integrating raw static analysis outputs is ineffective without careful processing" — [arXiv 2509.01494](https://arxiv.org/abs/2509.01494) [IND, FSE 2026]
- **"Trusting the Tool"** (Oct 2026; 916 function pairs, 11 model configurations, 16,572 audits): true analyzer notes barely helped (+0.02 accuracy); false *assurances* cut detection of real vulnerabilities by up to 19 points; false *alarms* never significantly lowered accuracy, because models check them. Telling the model in the prompt to distrust notes did not reliably work. A separate call that checks each claim against the code and *shows* the refuted claims gained 12 points (p = 0.002) for one model; for a second, +6, not significant — [arXiv 2610.32876](https://arxiv.org/abs/2610.32876) [IND; C/C++ security, functions in isolation]
- **More context can hurt**: all 8 models score lower with full context than with diff only (Sonnet 4.6: 0.190 to 0.122) — [arXiv 2603.26130](https://arxiv.org/html/2603.26130v1) [IND, single author, 100 PRs]
- **Misleading descriptions**: framing vulnerable code as secure took GPT-4o-mini from 97.2% to 3.6% detection — [arXiv 2603.18740](https://arxiv.org/abs/2603.18740) [IND]. But code *comments* alone had no significant effect across eight models — [arXiv 2602.16741](https://arxiv.org/abs/2602.16741). CRBugBench also saw agents endorse a bug because the comment and PR description asserted the intended behavior — [arXiv 2610.13668](https://arxiv.org/abs/2610.13668)

### Inferences
- The project's 301 "dead" functions are false *alarms*. By "Trusting the Tool" models are fairly good at rejecting these, *if they can see the code*. By SWR-Bench, noisy reports still inflate false positives. In the project the self-check cannot see the code (fact 2), so nothing refutes them.
- The more dangerous case is implicit assurance: "no issues found", "no breaking changes", or an empty context in `diff`. The report should say "not analyzed" rather than stay silent.
- Recommended rule: inject few, high-confidence, change-related facts, each with source tool, rule ID, file:line and confidence, worded as "verify", never as "ground truth".

### Gaps
- No study found that tests analyzer facts for *general Python maintainability review* with current Claude models. The project would need its own A/B test (facts on/off, raw/filtered).

## 4. Which finding-verification patterns work?

### Takeaway
Best supported: a separate verification step that sees the code, exact line anchoring, and showing few findings. Filters cut noise but always cost some recall. More agents is the least cost-effective option.

### Cited Findings
- **Verifier with code access**: Claude Code Review checks candidates against the code, then dedups and ranks — [docs](https://code.claude.com/docs/en/code-review) [DOC]. No accuracy figure is on that page.
- **Validator trade-off** (Kuaishou, ICML 2025, C++, LLaMA3.1-405B): with the validator, false alarm rate went from 87.81% to 75.37%, but key bugs found went from 31.11% to 20.00%; the combined index rose from 17.51 to 22.07. The authors say the validator is essential when several reviewers are used — [arXiv 2505.17928](https://arxiv.org/abs/2505.17928) [IND/industry]
- **Separate claim check beats prompt instructions**, and showing refuted claims beats dropping them — [arXiv 2610.32876](https://arxiv.org/abs/2610.32876)
- **Second pass "find what you missed"** (Reflexion) raised defect detection for every backbone, by 2.9 to 12.6 points, without lowering usefulness; cost not reported — [arXiv 2611.02566](https://arxiv.org/abs/2611.02566)
- **Multi-pass aggregation**: 10 runs merged gave F1 21.91% (+43.67%) and recall 30.44% (+118.83%) with Gemini 2.5 Flash — [arXiv 2509.01494](https://arxiv.org/abs/2509.01494)
- **Prompt vs multi-agent cost**: an exploration-nudging prompt gives up to +5.8% at 1.10x cost; multi-agent +4.7% at 5.55x cost — [arXiv 2610.13668](https://arxiv.org/abs/2610.13668)
- **Line anchoring**: writing line numbers into the code shown to the model improved key-bug inclusion from 30.37% to 37.04-42.96% depending on format in the unfiltered setting; in the filtered multi-reviewer setting only the *inline* format helped (17.78% to 31.11%), relative positions did not — [arXiv 2505.17928](https://arxiv.org/abs/2505.17928). Open Code Review uses a separate positioning module — [repo](https://github.com/alibaba/open-code-review)
- **Confidence levels**: `/code-review low` reports only the most confident findings; findings are tagged Important / Pre-existing / Nit, and the last two are hidden by default on recent models — [docs](https://code.claude.com/docs/en/code-review-local) [DOC]
- **Why false positives occur** (100 sampled): lack of contextual understanding 48%, over-sensitivity to change 17%, vague feedback 16%, missing domain knowledge 13% — [arXiv 2509.01494](https://arxiv.org/abs/2509.01494)

### Inferences
Mechanisms to borrow, in order of value over effort:
1. Structured finding: `{rule, severity, file, start_line, end_line, quoted_evidence, claim, confidence, origin: tool|llm}`.
2. Deterministic anchor check, no LLM: does the file exist, is the line in range, does the quoted text match? Drop or downgrade otherwise. Offline-testable, and in line with the project's "deterministic first" rule.
3. Give the source to the self-check (fixes fact 2). Make it a per-finding verdict (confirmed / refuted / unclear), not a global score.
4. Tag findings as new vs pre-existing against the diff; cap the count; hide nits by default.
5. Optional `--deep`: a second "what did you miss" pass. Skip multi-agent.
- A fixed cap of 2 corrections remains reasonable, but the LLM-assigned `quality_score` is not supported as a quality measure by anything I found; confirmed/refuted counts are more honest.

### Gaps
- No controlled test found for the quote-matching check itself; it is an engineering inference.

## 5. Reusable Python analysis components

### Takeaway
Ruff + one type checker + vulture + grimp cover most of what the 8 custom analyzers approximate, with permissive licenses and machine-readable output. On this repo vulture reports 4 unused functions where the current detector reports 301.

### Cited Findings

Versions, dates and licenses: PyPI JSON API; repo activity: GitHub API; both read 2026-12-23.

| Component | Latest | License | Machine output | Status / use |
|---|---|---|---|---|
| [ruff](https://pypi.org/project/ruff/) | 0.17.8 (2026-12-17) | MIT | json, junit, github, gitlab, rdjson, azure, sarif — [docs source](https://github.com/astral-sh/ruff/blob/main/docs/configuration.md) | Very active. First choice |
| [mypy](https://pypi.org/project/mypy/) | 2.5.0 (2026-12-16) | MIT | `--output json`, `--junit-xml` — [docs](https://mypy.readthedocs.io/en/stable/command_line.html) | Active |
| [pyright](https://pypi.org/project/pyright/) | 1.1.414 (2026-09-10, PyPI wrapper) | MIT | `--outputjson` — [docs](https://github.com/microsoft/pyright/blob/main/docs/command-line.md) | Active |
| [ty](https://pypi.org/project/ty/) | 1.5.0 (2026-12-17) | MIT | gitlab, github, junit, sarif — [docs](https://docs.astral.sh/ty/reference/cli/) | Classified Production/Stable |
| [pyrefly](https://pypi.org/project/pyrefly/) | 1.5.3 (2026-12-08) | MIT | json, github, junit-xml, code-climate, sarif — [docs](https://pyrefly.org/en/docs/configuration/) | Classified Production/Stable; has baseline file |
| [semgrep](https://pypi.org/project/semgrep/) | 1.190.0 (2026-12-17) | LGPL-2.1-or-later | `--json`, `--sarif` — [docs](https://semgrep.dev/docs/cli-reference) | Active; heavier; call as subprocess |
| [bandit](https://pypi.org/project/bandit/) | 1.9.4 (2026-02-25) | Apache-2.0 | json, sarif — [docs](https://bandit.readthedocs.io/en/latest/formatters/index.html) | Repo pushed 2026-12-13; slower releases |
| [vulture](https://pypi.org/project/vulture/) | 2.16 (2026-03-25) | MIT | Text lines only; Python API | Repo active, 2.17 in progress |
| [radon](https://pypi.org/project/radon/) | 6.0.1 (**2023-03-26**) | MIT | `--json`, `--xml` — [docs](https://radon.readthedocs.io/en/latest/commandline.html) | Last push 2024-10-20: effectively dormant. Avoid as a new dependency |
| [grimp](https://pypi.org/project/grimp/) | 3.21 (2026-12-11) | BSD-2 | Python API: queryable import graph | Active; needs Python >=3.11 |
| [import-linter](https://pypi.org/project/import-linter/) | 2.18 (2026-12-17) | BSD-2 | Architecture contracts; JSON/SARIF not verified | Active; needs Python >=3.11 |
| [jedi](https://pypi.org/project/jedi/) | 0.20.2 (2026-12-08) | MIT | Python API: references, definitions | Active again |
| [tree-sitter](https://pypi.org/project/tree-sitter/) | 0.27.0 (2026-11-23) | MIT | Python API | Active; needed only for multi-language |
| [ast-grep](https://pypi.org/project/ast-grep-cli/) | 0.51.4 (2026-12-12) | MIT | `--json`, `--format sarif` — [docs](https://github.com/ast-grep/ast-grep.github.io/blob/main/website/reference/cli/scan.md) | Active; good for custom YAML rules |
| [skylos](https://pypi.org/project/skylos/) | 5.13.0 (2026-12-18) | Apache-2.0 | json, sarif — [README](https://github.com/duriantaco/skylos) | Young, wide scope |
| [deadcode](https://pypi.org/project/deadcode/) | 2.7.0 (2026-11-16) | **AGPL-3** | Not checked | License is a constraint |

**Vulture vs a same-file call check**
- Vulture collects all defined and all used names over *all* paths passed, and reports names defined but never used. It ignores scopes and matches by name only, so any use anywhere, including attribute access or a reference without a call, clears a name — [README](https://github.com/jendrikseipp/vulture)
- Confidence: 100% unreachable code and unused arguments; 90% imports; 60% functions, methods, classes, attributes, variables — same source
- False-positive tools: whitelists as Python files (`--make-whitelist`), bundled whitelists, `--ignore-names`, `--ignore-decorators`, `--exclude`, `[tool.vulture]` in pyproject — same source
- Stated limit: implicitly called code may be flagged, and some dead code is missed — same source
- **[LOCAL]** vulture 2.16 on `assist/` + `tests/`, default 60%: 23 items, of which **4 functions/methods**. Three are example files under `assist/skills/*/examples/`. The fourth, `PromptBuilder._build_validation_json_schema` (`assist/core/prompt_builder.py:141`), has no other reference in the Python code. It also flags `RegistryResult` (`assist/schemas/models.py:154`), which is only imported, never used. The project's detector flags 301 of 348 (project facts file). With `--min-confidence 80`: 1 item.
- **[LOCAL]** Several of the other 19 items are Pydantic/config fields (e.g. `threshold`, `max_input_tokens` in `assist/core/config.py`). I found no attribute access to `threshold`, `max_input_tokens`, `check_syntax`, `check_coherence` or `output_mode` anywhere in `assist/`, so these look like settings that nothing reads, not false positives.

### Inferences
- Replace the custom dead-code analyzer with vulture as a library or subprocess, scanning the *whole project*, then report only items in the reviewed file or diff. Label 60% items as "candidate, verify".
- Vulture's errors lean toward missing dead code (name collisions). For LLM context that is safer than false alarms in bulk.
- Keep dependencies light: ruff and vulture as an optional extra (`[analysis]`), type checker auto-detected if the user already has one. Missing tool must be reported as "not run".
- `requires-python` matters: the project claims 3.10+, grimp and import-linter need 3.11+.
- Radon can be avoided: ruff implements McCabe complexity — [ruff source](https://github.com/astral-sh/ruff/blob/main/crates/ruff_linter/src/rules/mccabe/rules/function_is_too_complex.rs) (rule code C901 is from general knowledge).

### Gaps
- I did not test ty, Pyrefly, mypy or pyright on the repo, nor compare their accuracy.
- vulture and the project's detector were not compared item by item for recall.

## 6. SARIF, GitHub code scanning, CI exit codes

### Takeaway
SARIF 2.1.0 is a cheap way into GitHub's native UI. It is free to use on public repos in practice, but private repos need a paid license, so plain GitHub annotations or Markdown should also be offered.

### Cited Findings
- GitHub accepts only SARIF 2.1.0. It needs `tool.driver.name`, rules with `id` and descriptions, and results with `message.text`, `locations` and `partialFingerprints`. Limits: 10 MB gzipped, 25,000 results per run (top 5,000 shown). Paths should be relative to the repo root — [GitHub docs](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning) [DOC]
- `partialFingerprints` prevents duplicate alerts between runs; the `upload-sarif` action tries to fill in missing ones, the REST API does not — same source
- Third-party SARIF is supported; private repositories need a GitHub Code Security license — [GitHub docs](https://docs.github.com/en/code-security/code-scanning/introduction-to-code-scanning/about-code-scanning) [DOC]
- Exit-code conventions:
  - ruff: 0 clean, 1 violations, 2 abnormal end; `--exit-zero` — [docs](https://docs.astral.sh/ruff/linter/)
  - pyright: 0 / 1 errors / 2 fatal / 3 config / 4 bad arguments — [docs](https://github.com/microsoft/pyright/blob/main/docs/command-line.md)
  - vulture: 0 / 1 invalid input / 2 bad arguments / 3 dead code found — [README](https://github.com/jendrikseipp/vulture)
  - prism (LLM reviewer): 0 below `--fail-on` threshold / 1 at or above / 2 usage / 3 auth or config / 4 runtime / 5 incomplete review — [repo](https://github.com/dshills/prism)
- [reviewdog](https://github.com/reviewdog/reviewdog) (MIT, active) posts the output of any analysis tool as review comments; ruff's `rdjson` is its format (last clause from general knowledge)
- Vendors do not gate by default: a Claude review does not itself approve or block a PR — [docs](https://code.claude.com/docs/en/code-review); Copilot reviews do not count toward required approvals by default — [docs](https://docs.github.com/en/copilot/concepts/agents/code-review)

### Inferences
- Adopt prism's scheme. Code 5 ("incomplete") is especially useful, since the project today does not detect truncated output (fact 8).
- Let CI fail only on *deterministic* findings by default; LLM findings should be advisory. This follows from the roughly one-third detection and low precision above.
- Mark each SARIF result's origin (tool vs LLM) in `properties`, and use a separate `run` per origin.
- SARIF needs the structured finding of section 4 first, so that is the prerequisite.

### Gaps
- That public repos need no license is implied, not stated, on the page read.

## 7. Synthesis for the report writer

### Takeaway
The project's idea is right and has market confirmation, but its current execution matches the pattern that performed worst in SWR-Bench: raw facts, no verification. Fixing that is worth more than new features.

### Cited Findings
All sources are in sections 1-6; project facts are in `00_fatti_progetto.md`.

### Inferences

| Competitor weakness (source above) | Project strength that addresses it | What is still missing |
|---|---|---|
| Noise: 56.3% of CodeRabbit feedback rejected; 16.6% of AI suggestions adopted | Human decides; bounded loop; manual trigger (associated with more code changes) | Per-finding verification, severity filter |
| Account and cloud service needed (CodeRabbit, Greptile, Qodo) | Local CLI, own key | Configurable base URL / Ollama (already on the roadmap) |
| Fixes can break behavior | "Preserve the bug and report it" protocol | Actually running tests |
| Rankings run by vendors | Offline deterministic tests | A small public seeded-bug eval |

Suggested order: (1) replace the dead-code detector and stop labeling facts as truth; (2) give `diff` its analysis context, limited to changed symbols; (3) structured findings + deterministic anchor check; (4) source code in the self-check; (5) ruff/type-checker adapters; (6) SARIF + exit codes; (7) mini eval with facts on/off.

Do not build: multi-agent review, a hosted PR bot, own linters.

### Gaps
- No user research was done; the order above is based on measured defects and literature, not demand.
