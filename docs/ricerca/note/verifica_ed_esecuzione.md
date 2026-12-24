# LLM self-validation vs execution-grounded verification for code (state: 23 Dec 2026)

All sources accessed 2026-12-23. Date and model generation are given with each number, because many classic results are on 2023 models. "Abstract only" means the full paper was not read. Project facts are in `00_fatti_progetto.md`.

## 1. Intrinsic self-correction: does draft -> self_check -> correct by the same model work, and when does external feedback help?

### Takeaway
Same-model self-critique without an external signal is unreliable: accuracy often fell on 2023 models, and a 2026 matched-budget study finds Self-Refine usually no better than spending the same calls on several candidates ranked by an analyzer. Feedback from execution gives real gains, concentrated in the first 1-2 rounds, so the existing cap of 2 corrections is sound; what is missing is the signal feeding them.

### Cited Findings

**Intrinsic correction, 2023 models**
- Huang et al. (ICLR 2024; v2 14 Mar 2024) conclude that LLMs struggle to self-correct reasoning without external feedback, and that performance sometimes degrades — [arXiv 2310.01798](https://arxiv.org/abs/2310.01798)
- Accuracy before -> after two rounds of intrinsic self-correction: GPT-4 on GSM8K 95.5 -> 89.0; GPT-4-Turbo 91.5 -> 90.0; GPT-3.5 75.9 -> 74.7; GPT-3.5 on CommonSenseQA 75.8 -> 41.8. With oracle labels (told when wrong) results improve instead: GPT-3.5 GSM8K 75.9 -> 84.3, GPT-4 95.5 -> 97.5. These are reasoning/QA tasks, not code — [paper tables](https://arxiv.org/html/2310.01798)
- Olausson et al. (ICLR 2024; v5 Feb 2024), on code, with test execution available: once repair cost is counted, gains are "often modest". They attribute the bottleneck to the model's ability to give feedback on its own code — [arXiv 2306.09896](https://arxiv.org/abs/2306.09896)
- Same paper, GPT-4 on APPS: 10 initial programs + 1 repair each = 1.05x the equal-budget resampling baseline; 2 programs + 10 repairs each = 0.97x (worse). Repair success rose from 33.30% with GPT-4's own feedback to 52.60% with human feedback (1.58x) — [paper](https://arxiv.org/html/2306.09896)

**External feedback**
- CRITIC (ICLR 2024) grounds the critique in tools such as search and a code interpreter, and concludes external feedback is important for self-improvement — [arXiv 2305.11738](https://arxiv.org/abs/2305.11738)
- Reflexion (2023, GPT-4 era): 91% pass@1 on HumanEval vs 80% for GPT-4 — [arXiv 2303.11366](https://arxiv.org/abs/2303.11366). Caveat: its self-generated tests on Python MBPP had a 16.3% false-positive rate, as reported by the 2026 review below — [arXiv 2610.38977](https://arxiv.org/pdf/2610.38977)
- Execution-feedback repair on 7 models (Apr 2026; Llama 3.1/3.3/4, Qwen3 32B, Gemini 2.5 Flash/Pro): +4.9 to +17.1 points on HumanEval and +16.0 to +30.0 on MBPP. Two rounds capture about 76-95% of the achievable gain. Repair rates on HumanEval: name errors ~77%, syntax ~66%, assertion (logic) errors ~45%. Caveats: easy, possibly contaminated benchmarks; no confidence intervals — [arXiv 2604.10508](https://arxiv.org/html/2604.10508v1)
- A June 2026 study (4 models, 2 languages) agrees in direction: syntax and runtime errors are far more tractable than logic errors, and reasoning models use feedback better (abstract only) — [arXiv 2606.17514](https://arxiv.org/abs/2606.17514)

**Matched-budget evidence, Oct 2026 (single-author preprint, but the most current and broad)**
- Review of 628 studies plus re-evaluation of ten techniques on four models, extended to thirteen current models. At matched budget, best-of-n sampling with an analyzer-weighted ranker matches or beats prompting, planning, self-refinement, a reviewer agent and retrieval on measures the ranker does not optimize. In a head-to-head, 1 of 66 techniques beat best-of-n on its primary target beyond the 95% interval — [arXiv 2610.38977](https://arxiv.org/pdf/2610.38977)
- Same paper: Self-Refine lowers maintainability issues per kLOC by 0.92-4.08 vs a single shot, but leaves 4.16-5.36 more than best-of-n on all four models. A static-analyzer feedback loop beats best-of-n only on the analyzer's own issue counts, not on complexity, judge score or test-based security — [arXiv 2610.38977](https://arxiv.org/pdf/2610.38977)
- Same paper's takeaway: self-refinement helps when tests, a profiler or a detector ground the critique. It also cites a study in which open-ended "improve this code" iteration with GPT-4o raised critical vulnerabilities by 37.6% after five iterations — [arXiv 2610.38977](https://arxiv.org/pdf/2610.38977)

**Self-review bias and the value of a fresh context**
- Self-attribution bias (Mar 2026, four coding/tool-use datasets): monitors miss incorrect or risky actions more often when judging them after their own assistant turn than when the same action is shown in a new context as a user turn. Merely stating "you wrote this" does not cause the effect (abstract only) — [arXiv 2603.04582](https://arxiv.org/abs/2603.04582)
- Cross-Context Review (Mar 2026; 30 artifacts, 150 injected errors): a fresh-session review scored F1 28.6% vs 21.7% for a second same-session review (significant). It was NOT significantly better than a single same-session review (27.1%, p=0.26); the updated abstract withdraws the first version's broader claim. Absolute F1 is low in every condition — [arXiv 2603.12123](https://arxiv.org/abs/2603.12123)
- Claude/Codex cross-review (Jul 2026; 116 hard/medium LiveCodeBench-type tasks; reviewer could not run tests). Claude self-review left its 91.4% baseline unchanged; Codex reviewing Claude lowered it to 82.8%; Claude reviewing Codex raised 71.6% to 89.7%; Codex self-review raised it to 84.5% — [arXiv 2607.21656](https://arxiv.org/abs/2607.21656). A search summary identified the models as Claude Opus 4.7 and Codex GPT-5.5; not checked in the full text.
- Second-model review (Oct 2026; three reviewer models): a top-tier cross-model reviewer is not significantly different in F1 from the same model in a fresh session, but they find partly different errors (Jaccard 41.2%). One of each matches 56.7% of planted errors vs 42.7% for two same-model reviews. A lightweight second model gave no gain — [arXiv 2610.01471](https://arxiv.org/abs/2610.01471)
- Harmful self-preference: when the judge's own answer is wrong and the other is right, Llama-3.1-70B and Qwen2.5-72B still prefer their own about 50-75% of the time on MBPP+. Chain-of-thought before the verdict reduces it (2025 paper, 2024-25 models) — [arXiv 2504.03846](https://arxiv.org/html/2504.03846v3)
- Counter-evidence: a Jan 2026 paper argues that much reported self-preference is an artefact of judge uncertainty, with about half of the reported effects losing significance under its baseline (search snippet only) — [arXiv 2601.22548](https://arxiv.org/abs/2601.22548)

**Self-reported 0-1 scores**
- Spiess et al. (2024; GPT-3.5, Codex, CodeGen2): raw verbalized confidence had negative skill scores in every row extracted, i.e. worse than always predicting the base rate. GPT-3.5 ECE: 0.22 HumanEval, 0.17 MBPP, 0.60 Defects4J repair. After Platt scaling, skill was about 0: rescaling makes the score look calibrated but leaves it uninformative — [arXiv 2402.02047](https://arxiv.org/html/2402.02047v4)
- 2026 security study, verbalized confidence: ECE about 0.46-0.48 GPT-4o-mini, 0.41-0.42 Qwen3-Coder-Next, 0.25-0.26 Gemini 2.0 Flash, described as overconfidence (search snippet only) — [arXiv 2606.31159](https://arxiv.org/pdf/2606.31159)

### Inferences
- `quality_score` should not be shown as a quality measure nor used as a gate. Replace it with a checklist of facts: parsed / imported / tests passed N of N / mypy and ruff delta / mutants killed / not run. If a number must stay, label it "auto-valutazione del modello, non calibrata".
- Keep max 2 corrections, but trigger them only on concrete evidence (traceback, failing assertion, ruff/mypy diagnostic, schema failure). With no evidence, do not auto-correct: the draft may be right.
- The project's review self_check does not receive the source code. None of these studies tests a judge blind to the object under judgment; expect at best formatting value. Minimum fix: fresh call, source + findings, a per-finding verdict (confirmed / refuted / unknown) with quoted line, and deterministic verification that the quoted line exists.
- For generate/refactor, compare "2-3 candidates + deterministic ranker" with "draft + self_check + correct" at an equal number of calls. The literature favours the first; measure before removing the second.
- Adding a second vendor only for review is not a priority: benefits are asymmetric and depend on reviewer strength.

### Gaps
- No study found on Claude Sonnet 4.6 with this exact loop, nor on 0-1 self-scores by late-2026 models. Calibration evidence is mostly old models; direction is plausible, magnitude today unverified.
- An Aug 2026 controlled Self-Refine vs Self-Debug preprint (preprints.org 202608.0854) could not be opened (access protection), so it is not used.
- No evidence found on self-correction of prose review or explanation output, as opposed to code.

## 2. LLM test generation: pass rates, coverage, acceptance, mutation testing

### Takeaway
Every serious system generates, then runs, then filters: only a small share of raw tests survives even at Meta. Coverage is not enough; tests derived from buggy code tend to confirm the bug, so mutation kills and an independent specification matter.

### Cited Findings

**Industrial and academic systems**
- Meta TestGen-LLM (Feb 2024): filters are builds -> passes 5 repeated runs (flakiness) -> increases coverage. Per test class, 75% had at least one test that built, 57% one that built and passed reliably, 25% one that also increased coverage (86 Kotlin components) — [arXiv 2402.09171](https://arxiv.org/html/2402.09171)
- In deployment, success per trial was only about 4-5% (Facebook 490 of 8,996; Instagram 831 of 23,535) — [paper](https://arxiv.org/html/2402.09171). In test-a-thons it improved 11.5% of classes, and engineers accepted 73% of recommendations — [abstract](https://arxiv.org/abs/2402.09171)
- Meta ACH (Jan 2025, Llama 3.1 70B): 10,795 Kotlin classes, 9,095 mutants, 571 tests; 73% accepted — [abstract](https://arxiv.org/abs/2501.12862). 277 of 571 tests (49%) killed a mutant without adding line coverage, so a coverage-only filter would discard them. 36% were judged privacy-relevant. Equivalent-mutant detector: precision 0.79 / recall 0.47, rising to 0.95 / 0.96 with simple pre-processing — [paper](https://arxiv.org/html/2501.12862)
- CoverUp (Python; v4 May 2025; GPT-4o): median per-module line+branch coverage 80% vs 47% for CodaMosa with GPT-4o. About 40% of successful tests came from the 2nd or 3rd prompt after coverage/error feedback. Cost ~US$399 for 425 modules, ~100k lines — [arXiv 2403.16218](https://arxiv.org/html/2403.16218). Repo last pushed 5 Apr 2026, 118 stars — [GitHub](https://github.com/plasma-umass/coverup)
- ChatUniTest (FSE 2024 demo): generate-validate-repair loop; highest overall line coverage, and beats TestSpark and EvoSuite in half of the projects (abstract only) — [arXiv 2305.04764](https://arxiv.org/abs/2305.04764)
- Qodo Cover: officially unmaintained. README news dated 15 Jun 2025: "This repository is no longer maintained"; not formally archived; AGPL-3.0, 5.7k stars — [GitHub](https://github.com/qodo-ai/qodo-cover)
- Name warning: PyPI `cover-agent` 1.0.0 (29 Nov 2026) is uploaded by KhulnaSoft, not Qodo, despite the matching name; it is not evidence of renewed maintenance — [PyPI](https://pypi.org/project/cover-agent/)

**Risk: tests that enshrine bugs**
- Huang et al. (arXiv 2409.09464): on real-world bugs, tests generated from correct code detect 5.45% of bugs on average vs 0.91% when the prompt contains the incorrect code (search extract; full text not read) — [arXiv 2409.09464](https://arxiv.org/pdf/2409.09464v3)
- ISSTA 2026, 11 LLMs incl. Claude 4 Sonnet, Gemini 2.5, GPT-4.1, Grok-4; Java/Defects4J: replacing the code in the prompt with an LLM-written specification docstring cut misguided tests from 3.84% to 2.69% and raised bug-finding tests from 2.98% to 4.50% — [arXiv 2607.22883](https://arxiv.org/html/2607.22883)
- A Dec 2024 study of Copilot, Codium CoverAgent and CoverUp on buggy Python found that filtering out failing tests can validate the bug and reject the bug-revealing test (search extract) — [arXiv 2412.14137](https://arxiv.org/html/2412.14137v1)

**Python mutation tools**
- mutmut 3.10.0 (2 Dec 2026), BSD-3, Python >=3.10 — [PyPI](https://pypi.org/project/mutmut/). Native Windows support since 3.9.0, via a new process per mutant — [changelog](https://github.com/boxed/mutmut/blob/main/HISTORY.rst). Older advice that it needs WSL is outdated. Windows is slower; it can target one function (`mutmut run "my_module.my_function*"`) and only covered lines (`mutate_only_covered_lines`); 3.x mutates only code inside functions — [docs](https://mutmut.readthedocs.io/en/latest/)
- cosmic-ray 8.9.0 (10 Nov 2026), Python >=3.9 — [PyPI](https://pypi.org/project/cosmic-ray/); active, 671 stars — [GitHub](https://github.com/sixty-north/cosmic-ray)

### Inferences
- Minimum pipeline for `test`: `ast.parse` -> `pytest --collect-only` -> run (repeat 3-5x for flakiness) -> per-test outcome -> optional targeted mutation. Report "X generated, Y executed, Z passed, coverage +N, mutants killed K/M".
- A failing generated test must not be silently repaired to green or dropped. Classify it as "test error" (import, fixture, syntax: repair automatically) or "assertion disagrees with code" (show to the human as possible bug). This fits the project's existing "preserve bug and report it" protocol and is a real differentiator against coverage-filter tools.
- Label tests as "characterization" (records current behaviour) or "specification" (derived from docstring/signature); offer a mode that hides the function body.
- Mutation testing should be opt-in and function-scoped, given one process per mutant on Windows.
- Meta's percentages are per trial or per class, on Kotlin and 2023-24 models: do not present them as expected rates for a 2026 Python tool.

### Gaps
- No reliable pass/acceptance rate found for Claude 4.6-class models generating pytest tests on private repositories.
- cosmic-ray's Windows behaviour was not verified.

## 3. Verifying that a refactor preserves behaviour

### Takeaway
Behaviour change in LLM refactors is common (19-35% in a 2026 differential-fuzzing study on older models) and about one in five such changes passes the existing tests. The practical route is: existing tests on both versions, then differential property tests on the changed function; CrossHair as an optional extra. None proves equivalence.

### Cited Findings
- Differential fuzzing (Feb 2026; Python HumanEval/MBPP/APPS; 3,538 refactorings analysed). Non-equivalent: GPT-4o 18.58%, Olmo-3 21.73%, Qwen-2.5 22.01%, CodeLlama 26.23%, StarChat2 34.24%, Codestral 35.14%. 202 of 933 non-equivalent refactorings (21.65%) passed all existing tests. Fuzzer: Atheris, 1,000-2,000 inputs per case — [arXiv 2602.15761](https://arxiv.org/html/2602.15761)
- RefactorAssist (Aug 2026; 10 Java projects): failure causes were context misunderstanding/hallucination 24.3%, wrong or inconsistent renaming 15.3%, added functionality 13.7%, incompleteness 11.3%, syntax 9.7%, unhandled edge cases 9%. LLM-free static repair followed by error-log + diff feedback reached up to 70.8% repair of remaining failures and a 94.2% cumulative pass rate (abstract only) — [arXiv 2608.00924](https://arxiv.org/abs/2608.00924)
- Asking a model to judge instead: o3-mini-high detected 84.3% of behaviour-changing refactoring bugs in a 2025 Java/Python study, so about one in six was missed (search extract) — [arXiv 2502.18454](https://www.arxiv.org/pdf/2502.18454)
- Hypothesis ghostwriter: `hypothesis write --equivalent old new` generates a differential test; `--errors-equivalent` also accepts the same exception type; `--roundtrip` and `--idempotent` exist. Output is a "starting point for human authorship"; unannotated parameters may yield `st.nothing()` placeholders; it needs black — [docs](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html)
- Hypothesis 6.177.3 (22 Dec 2026) requires Python >=3.11 and ships Windows wheels — [PyPI](https://pypi.org/project/hypothesis/)
- LLM + Hypothesis (Oct 2025, Claude Opus 4.1, 100 Python packages): 56% of bug reports valid (95% CI 42.2-69.8), 32% worth reporting; ~US$5.56 per report, ~US$9.93 per valid bug. Among the 21 top-ranked reports, 86% valid — [arXiv 2510.09907](https://arxiv.org/html/2510.09907v1)
- CrossHair `diffbehavior` uses an SMT solver to search for inputs on which two functions differ. Exit 0 = none found (not proof), 1 = difference, 2 = failure. Needs type annotations, deep-copyable and comparable arguments, deterministic code; best on small logic; "will actually run your code" — [docs](https://crosshair.readthedocs.io/en/latest/diff_behavior.html)
- crosshair-tool 0.0.118 (11 Dec 2026), Python >=3.9, Windows wheels available — [PyPI](https://pypi.org/project/crosshair-tool/)

### Inferences
- Practical ladder, stopping where inputs or environment do not allow more:
  1. AST comparison: public names, signatures, decorators, raised exceptions, unchanged code outside scope. No execution; catches renaming and added-functionality classes.
  2. Existing tests on original and candidate; compare per-test outcomes. If the original is already red, say so.
  3. If coverage of the target is low, generate characterization tests on the ORIGINAL first, check they pass there, then run on the refactor.
  4. Hypothesis differential test for annotated, pure-looking functions: same inputs to old and new, compare return value, exception type and argument mutation.
  5. CrossHair optionally, with a time budget.
- Wording: "nessuna differenza trovata con N input", never "comportamento preservato".
- I/O, database, time/random and async code will mostly stop at step 2 or 3; output should state the level reached.
- Since the project supports Python 3.10 and current Hypothesis needs 3.11+, make it an optional extra and let pip resolve an older release on 3.10. Atheris is less suitable here: no Windows wheels were seen in its latest PyPI files ([PyPI](https://pypi.org/project/atheris/)).

### Gaps
- No non-equivalence rate found for current frontier models on real multi-file Python projects; the 19-35% figure uses short benchmark programs and models up to GPT-4o/Olmo-3.
- No measurement found of what share of ordinary application functions suits Hypothesis or CrossHair.

## 4. Safe local execution on Windows, macOS and Linux with a human in the loop

### Takeaway
A subprocess with timeout, or a git worktree, prevents accidents but is not a security boundary. Real isolation is Docker/VM or OS sandboxes, which are mature on macOS/Linux and still awkward on native Windows. For a solo-developer CLI: opt-in execution, preview, explicit confirmation, temporary copy, scrubbed environment, timeout, with an optional container/sandbox backend.

### Cited Findings

**What basic mechanisms do and do not give**
- `subprocess.run(timeout=)` kills and waits for the child; `Popen.communicate(timeout=)` does not kill it. With a list and no `shell=True`, metacharacters are passed safely. `start_new_session`/`process_group` are POSIX-only — [Python docs](https://docs.python.org/3/library/subprocess.html)
- Python audit hooks "are not suitable for implementing a 'sandbox'": malicious code can trivially bypass them — [Python docs](https://docs.python.org/3/library/sys.html#sys.addaudithook)
- `git worktree` provides an additional working tree attached to the same repository — [git docs](https://git-scm.com/docs/git-worktree)
- Docker containers have no CPU/memory limits by default; `--memory` and `--cpus` must be set — [Docker docs](https://docs.docker.com/engine/containers/resource_constraints/)

**OS sandboxes, 2026**
- Claude Code's Bash sandbox runs on macOS, Linux and WSL2, not native Windows, and is off by default. Its documentation warns it "isn't a security boundary", and recommends a container or VM to limit the tool itself. By default sandboxed commands can still read most files, including many credentials — [docs](https://code.claude.com/docs/en/sandboxing)
- Anthropic's `sandbox-runtime` (`srt`), beta research preview: Seatbelt on macOS, bubblewrap on Linux; Windows is alpha, using a dedicated local user, a WFP network fence, a write-restricted token and NTFS ACEs, with one elevated setup. Defaults: no network, limited writes, unrestricted reads. It is an npm package, so it adds a Node dependency — [GitHub](https://github.com/anthropic-experimental/sandbox-runtime)
- OpenAI's account of the Codex Windows sandbox (13 May 2026): AppContainer rejected as unsuited to open-ended dev tools; Windows Sandbox rejected because it is separate from the real checkout and unavailable on Home editions. The final design needs admin setup, two local users, firewall rules, ACLs and restricted tokens. The non-admin prototype could only do advisory network blocking — [OpenAI](https://openai.com/index/building-codex-windows-sandbox/)

### Inferences
- Realistic risks for this tool, most to least likely: generated test deletes/overwrites files or hits a real DB/API; hang or memory blow-up; secrets inherited from the environment (e.g. ANTHROPIC_API_KEY); prompt injection in reviewed third-party code that ends up in executed code; missing or malicious dependencies.
- "Only running the user's own tests" is also execution: pytest imports conftest and modules. `pytest --collect-only` is not a safe static check.
- Building a custom Windows sandbox is out of scope: OpenAI needed several binaries, users and firewall rules.
- Minimal safe design, consistent with "human decides":
  1. Default remains no execution; only `ast.parse`, ruff and mypy on temporary files. Caution: mypy plugins declared in project config can execute code, so treat an untrusted repo's config as untrusted.
  2. `--verify` opts in. Print the code, exact argv, directory and isolation level; ask for confirmation. In non-interactive use require an explicit flag; never infer consent.
  3. Work on a temporary copy or detached worktree, never the user's tree. Uncommitted changes are not in a worktree, so a filtered copy is often simpler. Worktrees share repo metadata, so they are not isolation.
  4. argv list, no shell; allowlisted environment without API keys/tokens; temporary HOME/TMP; closed stdin; capped output.
  5. Wall-clock timeout with kill of the whole process tree: process group on POSIX, Job Object (or psutil) on Windows, since killing the parent alone can leave children.
  6. No automatic `pip install`; a missing dependency is reported as "non eseguibile".
  7. Optional backend `--sandbox docker`: `--network none`, memory/CPU/PID limits, non-root, read-only source mount, writable temp only. `srt` as a later experiment.
  8. Result is a separate typed object: tool, command, exit code, duration, isolation level, passed/failed/not run. Never merge "not run" with "passed".
- Architecture: a dedicated Execution/Verification module behind an interface, with a fake runner for the offline suite; agents still do not touch the filesystem, in line with CLAUDE.md.

### Gaps
- No incident statistics found for LLM-generated tests run locally; the risk ranking above is judgment.
- Mypy plugin, Job Object and Docker hardening remarks come from general engineering knowledge, not from pages fetched here; check official docs before implementing.
- Nothing was run on the user's machine: Docker/WSL availability is unknown. The OS is Windows 11 Home, where Windows Sandbox is unavailable per the OpenAI post.

## 5. How to evaluate such a tool

### Takeaway
Do not chase SWE-bench: both Verified and Pro are now disputed by OpenAI, and they measure autonomous issue fixing, not this product. Build a private golden set of 20-50 real cases with seeded bugs and deterministic graders, repeat runs, and calibrate any LLM judge against human labels.

### Cited Findings

**SWE-bench status**
- 23 Feb 2026: OpenAI stopped reporting SWE-bench Verified. Of 138 audited problems that o3 did not solve consistently, 59.4% had material flaws (35.5% overly narrow tests, 18.8% overly wide). All frontier models tested could reproduce gold patches or verbatim problem details for some tasks — [OpenAI](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/). The 59.4% applies to the audited hard subset, not the whole benchmark.
- 8 Jul 2026: OpenAI estimated ~30% of SWE-bench Pro tasks are broken (pipeline flagged 27.4%, humans 34.1%) and withdrew its February recommendation to use Pro — [OpenAI](https://openai.com/index/separating-signal-from-noise-coding-evaluations/). These are OpenAI's own audits, not independently verified here.
- The top SWE-bench Verified score is reported as 97.00% at 1 Sep 2026, i.e. near saturation — [arXiv 2610.38977](https://arxiv.org/pdf/2610.38977)

**Practice**
- Anthropic (9 Jan 2026): start with "20-50 simple tasks drawn from real failures"; deterministic graders where possible, LLM graders where necessary; run multiple trials; calibrate LLM judges with human experts; one isolated judge per dimension; allow an "Unknown" answer — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- ECE alone can mislead: a predictor always giving the base rate gets near-zero ECE. Use Brier/skill score as well — [arXiv 2402.02047](https://arxiv.org/html/2402.02047v4)
- LLM-written "hard" mutants work as seeded bugs: 87.7% (HumanEval) and 79.1% (MBPP) passed the base tests yet were verified as faults by the oracle (search extract) — [ESEM 2026](https://drops.dagstuhl.de/storage/00lipics/lipics-vol394-esem2026/LIPIcs.ESEM.2026.49/LIPIcs.ESEM.2026.49.pdf)

**Tools (versions from registries, 23 Dec 2026)**
- promptfoo 0.128.0, MIT, Node — [npm](https://www.npmjs.com/package/promptfoo); 28.8k stars, active — [GitHub](https://github.com/promptfoo/promptfoo). OpenAI announced its acquisition on 9 Mar 2026 and says the open-source project continues — [OpenAI](https://openai.com/index/openai-to-acquire-promptfoo/). Whether the deal closed was not verified.
- Inspect AI 0.3.298 (16 Dec 2026), MIT, Python >=3.11 — [PyPI](https://pypi.org/project/inspect-ai/). From the UK AI Security Institute — [comparison page](https://aicoolies.com/comparisons/promptfoo-vs-inspect-ai) (secondary source)
- DeepEval 4.3.7 (1 Dec 2026), Apache-2.0, Python >=3.10 — [PyPI](https://pypi.org/project/deepeval/)

### Inferences
- Recommended first evaluation, no framework: a `pytest -m eval` suite, separate from the 139 offline tests and never run by default because it calls the API. Contents:
  - review: ~15 files with one seeded bug each + ~10 clean files; measure recall, false positives per file, and share of findings with a valid quoted line;
  - test: ~10 functions; parse/collect/pass rate, coverage delta, mutants killed, and whether a seeded bug is flagged rather than enshrined;
  - refactor: ~10 functions; existing tests pass, differential check, signature unchanged;
  - facts: cases for the static analyzers themselves (e.g. dead-code false positives), fully offline.
- Key ablation, 3 trials each: (A) single draft; (B) current loop; (C) draft + deterministic/execution feedback; (D) best-of-n + deterministic ranker at the same number of calls as B. Report cost and latency. If B does not beat A, drop the self_check call and save tokens.
- Save `quality_score` with the real outcome for each case and compute Brier skill and AUC. If skill <= 0, that is local proof the score should go.
- With 20-50 cases only large effects are visible: at n=30 one case is 3.3 points. Use paired comparisons and avoid claims on small differences.
- Of the frameworks, Inspect AI fits a Python project best if one becomes necessary; promptfoo is handy for prompt A/B but adds Node. Neither is needed now.
- Keep golden cases private and original, to limit contamination.

### Gaps
- No independent replication of OpenAI's audits found, nor confirmation of an accepted successor benchmark as of December 2026.
- No published benchmark matches a one-shot, human-in-the-loop review/test/refactor CLI.

## 6. Synthesis for the report: what the tool should do

### Takeaway
Move from "the model says it is good" to "these checks ran, with these results". The bounded loop, typed contracts and human approval are worth keeping; the change is what drives correction and what is shown to the user.

### Cited Findings
- Main evidence: execution feedback helps, mostly in two rounds — [arXiv 2604.10508](https://arxiv.org/html/2604.10508v1); self-refinement rarely beats analyzer-ranked sampling at equal budget — [arXiv 2610.38977](https://arxiv.org/pdf/2610.38977); verbalized confidence is uninformative on older models — [arXiv 2402.02047](https://arxiv.org/html/2402.02047v4); tests miss ~21% of non-equivalent refactors — [arXiv 2602.15761](https://arxiv.org/html/2602.15761)

### Inferences
Suggested order (priority is judgment, not a sourced fact):

| Step | Change | Executes code? |
|---|---|---|
| 1 | Honest output: remove or relabel `quality_score`; checks list with passed/failed/not run; syntax-check `test` output; remove hardcoded `coherent_with_task` | No |
| 2 | Give the review check the source; per-finding verdict in a fresh call; verify quoted lines deterministically | No |
| 3 | Small golden set + ablation A/B/C/D | API only |
| 4 | ruff/mypy/AST-signature diff as correction feedback | No (see mypy plugin caution) |
| 5 | `--verify` for `test`: collect, run, repeat, classify failures | Yes, opt-in |
| 6 | `--verify` for `refactor`: tests on old and new, then Hypothesis differential test | Yes, opt-in |
| 7 | Optional: Docker backend, mutmut on one function, CrossHair | Yes, opt-in |

- Possible positioning: a tool that never edits code, never calls something verified without evidence, and surfaces disagreement between test and code instead of hiding it. Whether competitors already do this is outside this note's scope.

### Gaps
- Effort per step was not estimated from sources. Expected benefit on this codebase is unknown until step 3 is done.
