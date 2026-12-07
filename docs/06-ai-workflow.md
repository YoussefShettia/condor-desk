# 6. AI-Assisted Workflow

This is a record of *how* the project is built with AI: which tools do what, the prompts used, what went right,
what went wrong, and where AI output was questioned, corrected or rejected. Screenshots of the prompts go in
[`../screenshots/prompts/`](../screenshots/prompts/).

## 6.1 Orchestration: who does what

```
 Owner (me) ── brief + assignment PDF ──► Claude Code · Opus (lead engineer)
                                            │  reads bot.py, writes specs (docs/, architecture.md,
                                            │  security.md, CLAUDE.md), then code and tests in iterations
                                            │
                                            ├──► Claude's built-in browser: clicks through the UI,
                                            │    submits forms, measures layout at 375 px
                                            │
                                            ├──► Claude Sonnet sub-agent (independent reviewer):
                                            │    read-only, gets the specs and bot.py, none of Opus's reasoning
                                            │         │
                                            │         └── findings ──► Opus reproduces each one,
                                            │                          accepts or rejects with reasons
                                            ▼
                                      git commits, one per iteration
```

| Responsibility | Tool | Why that tool |
|---|---|---|
| Planning, requirements, design | Opus (Claude Code) | Needs the whole assignment and the existing codebase in view at once |
| Scaffold (iteration 0) | Opus (Claude Code) | Turned the specs into signatures, contracts and listed-but-skipped tests |
| Audit against the rubric, implementation and tests (iterations 1–2) | Claude Opus 5.5 in the Claude app, with a cloud workspace and access to the project folder on the PC | Could read the PDF and the real folder, run the 491 tests, coverage, mutation testing and a browser itself, so it reported measured results instead of guesses |
| Screenshots and layout checks | Headless Chrome (Playwright) driven by the same session | Real renders of every page; viewport width measured with `scrollWidth`, not judged by eye |
| Independent review | Sonnet (sub-agent) | A different model with no stake in the code; cheaper for a read-only audit |
| UI verification | Built-in browser | Checks what a user actually sees, not what the HTML implies |
| Standing rules | `CLAUDE.md` | Written once and loaded into every session; enforced by `tests/test_safety.py` |

## 6.2 Prompt record

### P1: Project brief (owner → Claude Code, Opus)
> *Screenshot: `screenshots/prompts/01-initial-brief.png`*

> "hey claude this is going off of my trade bot but I want you to you know do everything listed in this
> requirement yea if you got to convert it to one of the three obviously Develop a functional software system in
> one of these formats: Web application, Mobile application, Desktop application. do the one you think would be the
> easiest, now get to worK!" *(with the assignment PDF attached)*

**What made it work:** it pointed at two strong context sources, the assignment PDF and an existing codebase, and
delegated the platform choice explicitly.
**What it lacked (and how the gap was filled):** no scope limits, no safety constraints, no definition of done.
Rather than guessing, the plan was written down *first* as reviewable specs (§1.2 scope, §1.8 definition of done)
and as hard rules in `CLAUDE.md`. **Lesson:** a short prompt can work if the AI is made to turn it into an
explicit spec before coding. A better first prompt would have stated the "never trade from the web" constraint.

### P2: Independent review (Opus → Sonnet sub-agent)
> *Screenshot: `screenshots/prompts/06-sonnet-review-prompt.png`*

The prompt given to the reviewer model:

> You are an independent code reviewer. A different AI model (Claude Opus) wrote a Flask web app called Condor
> Desk. Your job is to find real defects it missed. Do NOT edit any files. Do NOT read .env (it holds API keys).
>
> Context: bot.py + config.py: a live 0DTE SPY iron condor bot … (production code, the source of truth for the
> trading rules). webapp/: … planner.py claims to reproduce bot.enter()'s strike selection, credit ladder and
> position sizing. simulator.py claims to apply the bot's rules … Specs: architecture.md, security.md,
> docs/02-requirements.md, CLAUDE.md.
>
> Review for, in priority order: 1. Places where planner.py or simulator.py does NOT match bot.py's actual
> behaviour (compare line by line…) 2. Finance/maths errors in pricing.py 3. Ways strategy_settings.py / config.py
> could let the live bot start with a dangerous or broken configuration 4. Security issues against security.md
> 5. Bugs in Flask routes or templates.
>
> For each finding give: file:line, what is wrong, a concrete input or scenario that shows it, severity, and a
> suggested fix. Verify each finding … before reporting it; drop anything you can't substantiate. Also list 2-3
> things that are done well. Keep the report under 700 words.

**Prompt-engineering choices:** a role and adversarial framing ("find real defects it missed"); safety limits
(read-only, no `.env`); a priority order so the scarce attention goes to money-affecting code first; a required
evidence format so each claim can be checked; "drop anything you can't substantiate" against hallucinated
findings; a word limit to force ranking.

### P3: Checking the project against the rubric (owner → Claude, Opus 5.5, in the Claude app)
> *Screenshots: `screenshots/prompts/10-check-against-rubric.png`, `11-complete-the-rest.png`*

The owner uploaded the scaffold and the assignment PDF and asked, in order:

> "I need to get a 100/100 on this project and need your help. does this cover everything"
> "okay this is what to crossreference ot check it with did I do the project right"
> "really check it one more time sorry" *(after connecting the project folder on the PC)*
> "alright check the updated one" *(after adding scaffold screenshots)*
> "okay based on the final requirements can you complete the rest or everything im missing so I can get 100"

**What the AI did with it:** before building anything it audited the repository against the PDF and reported
plainly that the app was not functional (34 `NotImplementedError` stubs, 0 tests run, no prompt screenshots, no
git history), and that the implementation log stated results for code that did not exist yet. It re-checked the
folder on the PC byte for byte when asked, rather than repeating the first answer. Only then did it implement.
**What the owner kept for themselves:** the engineering reflection (README §5), the prompt screenshots, the
independent review run, and every git commit (the AI is never a committer on the repository).
**Lesson:** asking "does this cover everything?" *before* "finish it" produced a gap list that became the work
plan, so nothing was built that the rubric does not ask for.

### P4+: Follow-up prompts
> **TODO (owner): add your own** follow-up prompts here (and their screenshots), e.g. the independent review run,
> any request to change the design, rerun tests, or fix a bug, with a line on why you asked and what changed.

## 6.3 Where AI produced useful results

| Result | Evidence |
|---|---|
| Matched a spec written before the code: the default plan came out as exactly the 588/593P 607/612C, 10 contracts, 4.6% risk the spec predicted | `test_planner.py::test_us4_default_plan_matches_spec`, `screenshots/app/03-planner-trade.png` |
| Found a real deployment bug while implementing: a cwd-relative settings path would have made the bot on the VM silently ignore saved settings | `04-implementation-log.md` iteration 1, `test_review_fixes.py::test_settings_path_independent_of_cwd`, manual test M8 run from `/tmp` |
| Turned a TODO in the log ("reproduce this before writing it down") into a measured result: losses overshoot the stop (2.15× the average win at 1-minute steps, 2.4× at 5-minute steps), so the realized break-even is 68.2%, not 66.7% | `04-implementation-log.md` iteration 1 table; dashboard and simulator now show both rates |
| Tests written against independent oracles (put-call parity, delta difference = 1, a textbook price of 7.9656, payoff identities) rather than the code's own formulas | `tests/test_pricing.py`, `tests/test_planner.py` |
| Mutation testing that found a weak test, then a fix that made it strong | `05-testing.md` §5.4, mutation 14 |
| Fast, honest UI verification: real screenshots and a measured 375 px viewport instead of "looks fine" | `05-testing.md` §5.5, M10 |

## 6.4 Independent review: accepted and rejected findings

Run the P2 prompt with a **different model** from the one that wrote the code (for example Claude Sonnet as a
Claude Code sub-agent, or ChatGPT given the same files), screenshot the prompt and the reply, then reproduce each
finding before acting on it.

| # | Finding (reviewer model) | Reproduced? | Decision and reason |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |

**TODO (owner):** fill this in from the real review. Aim to include at least one *rejected* finding with a reason:
showing that you can decline a plausible-looking AI suggestion is worth more than accepting all of them.

## 6.5 Where AI made mistakes, failed or misled

Every row below happened in this project and is backed by a file, a test or a screenshot.

| Mistake | Who / where | How it was caught | Fix |
|---|---|---|---|
| A "hand-checked" sizing example that was arithmetically wrong: `size(102_000, 5, 0.40, 5, 50) == 10` (it is 11) | AI-written scaffold docstring | Implementing the formula and checking the arithmetic by hand: 5,100 ÷ 460 = 11.09 | Test pinned with correct numbers; `test_spec_sizing_example_corrected` |
| The settings help text for `TAKE_PROFIT` said the opposite of `config.py` for every value except 0.5 | AI-written schema | Comparing the help text with `config.py` and the break-even formula | Help text rewritten to match `config.py` |
| The manual test script expected take profit 0.4 to be rejected, but 0.4 is inside the allowed 0.1–0.95 range | AI-written `05-testing.md` M7 | Running the test: 0.4 saved successfully, which is correct | Script changed to use 0.05 |
| The implementation log described smoke-test results for code that did not exist yet | AI-written docs in the scaffold | The audit in P3 (0 tests run, 34 stubs) | Log rewritten from measured results only |
| A test built on a wrong assumption ("low volatility → low credit") | AI-written test | It failed; exploring credit vs. volatility showed strikes chosen by delta move inward, so the credit holds | Test fixed and the reason recorded in its docstring |
| A first green test suite that missed a deliberate bug (min-credit rule removed) | AI-written tests | Mutation testing | New pinned test at 2% volatility |
| Option prices of −1.2e-14 from floating-point cancellation | AI-written pricing code | An invariant test (`price >= 0`) | Clamp at zero, regression test |
| A client method looked up outside the `try`, turning a broken connection into a 500 page | AI-written data source | HTTP test in live mode with no client | Lookup moved inside the error handler, regression test |
| An over-confident code comment claiming a non-ASCII CSRF token "used to be a 500" | AI, mid-session | Checking it: the scaffold already compared bytes, so it never crashed | Comment corrected to state only what is true |
| An axis label that said "108 days" when the chart counts closed trades | AI-written chart | Looking at the screenshot | Chart takes a unit label |

## 6.6 Questioned, corrected or rejected AI output

- **Questioned:** "all tests pass". Treated as a claim to test, which led to mutation testing and one new test.
- **Questioned:** the strategy's own break-even claim in `STRATEGY.md` (also AI-written). Modelled, measured
  (68.2% realized vs. 66.7% on paper), and both are now shown in the app.
- **Questioned:** the AI's first "does this cover everything?" answer. The owner asked for the check to be repeated
  against the folder on the PC; it was re-done file by file rather than restated.
- **Rejected:** recreating the trading bot (`bot.py`) inside this project. `CLAUDE.md` rule 2 treats the bot as
  production code; writing a second, untested order path to make the repository look complete would have broken the
  project's most important safety decision. `bot.py` stays a documented stub and the planner documents which detail
  (the ladder step) could not be checked against it.
- **Constrained up front:** order-placing code is banned from `webapp/` by `CLAUDE.md` *and* enforced by
  `tests/test_safety.py`, whose scanner is itself tested against a planted `submit_order` call.

**TODO (owner):** add your own corrections and rejections, especially from the independent review.

## 6.7 Prompting strategies: what worked, what didn't

| Worked | Didn't |
|---|---|
| Specs and rules files *before* code; the AI followed `CLAUDE.md` consistently | Accepting the first test suite at face value (mutation 14) |
| Hard constraints written as rules *and* enforced by tests | AI-written "expected" numbers in specs without checking the arithmetic (sizing example) |
| Asking for an audit against the rubric before asking for the work | Letting a log describe results before they existed |
| Asking for what could *not* be verified (`05-testing.md` §5.6) | A one-line opening brief with no constraints (P1) |
| Smoke-testing each layer from the command line before building on it | |
| A different model for review, with priorities, an evidence format and a word limit (P2) | |
