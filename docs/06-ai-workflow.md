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
 Owner ── review prompt (Prompt 7) ──► Claude Sonnet, separate chat (independent reviewer):
                                            │    read-only, gets the project, none of Opus's reasoning
                                            │         │
                                            │         └── findings, pasted back by the owner (Prompt 8)
                                            │               ──► Opus reproduces each one,
                                            │                   accepts or rejects with reasons
                                            ▼
                                      git commits, one per iteration
```

| Responsibility | Tool | Why that tool |
|---|---|---|
| Planning, requirements, design | Opus (Claude Code) | Needs the whole assignment and the existing codebase in view at once |
| Scaffold (iteration 0) | Opus (Claude Code) | Turned the specs into signatures, contracts and listed-but-skipped tests |
| Implementation and tests (iterations 1–2), final audit (Prompt 9) | Claude Opus 5.5 in the Claude app, with a cloud workspace and access to the project folder on the PC | Could read the PDF and the real folder, run the tests, coverage, mutation testing and a browser itself, so it reported measured results instead of guesses |
| Screenshots and layout checks | Headless Chrome (Playwright) driven by the same session | Real renders of every page; viewport width measured with `scrollWidth`, not judged by eye |
| Independent review | Claude Sonnet, in a separate chat I ran myself | A different model with no stake in the code; cheaper for a read-only audit |
| UI verification | Built-in browser | Checks what a user actually sees, not what the HTML implies |
| Standing rules | `CLAUDE.md` | Written once and loaded into every session; enforced by `tests/test_safety.py` |

## 6.2 Prompt record

These are the prompts I sent, in order. Each has a screenshot in
[`../screenshots/prompts/`](../screenshots/prompts/). Under each one: what it was for and the prompt-engineering
choice behind it.

| # | SDLC phase | Sent to | Screenshot |
|---|---|---|---|
| 1 | Planning | Claude (Opus) | [`Prompt-1.png`](../screenshots/prompts/Prompt-1.png) |
| 2 | Requirements, design, security | Claude (Opus) | [`Prompt-2.png`](../screenshots/prompts/Prompt-2.png) |
| 3 | Context engineering | Claude (Opus) | [`Prompt-3.png`](../screenshots/prompts/Prompt-3.png) |
| 4 | Implementation | Claude (Opus) | [`Prompt-4.png`](../screenshots/prompts/Prompt-4.png) |
| 5 | Testing | Claude (Opus) | [`Prompt-5.png`](../screenshots/prompts/Prompt-5.png) |
| 6 | UI verification | Claude (Opus) | [`Prompt-6.png`](../screenshots/prompts/Prompt-6.png) |
| 7 | Independent review | Claude Sonnet (separate chat) | [`Prompt-7.png`](../screenshots/prompts/Prompt-7.png) |
| 8 | Review triage | Claude (Opus) | [`Prompt-8.png`](../screenshots/prompts/Prompt-8.png) |
| 9 | Final audit | Claude (Opus) | [`Prompt-9.png`](../screenshots/prompts/Prompt-9.png) |

### Prompt 1: Brief
> Here's my trading bot (bot.py, config.py) and my final project assignment (PDF). Read both before doing anything.
> Propose which platform to build (web, mobile or desktop) and why, list every requirement in the PDF as a
> checklist, and flag anything that's unclear. Don't write code yet.

**Why:** gives the two context sources first and forbids code, so the AI has to show it understood the job
before it builds anything. The requirement checklist became the basis for the plan.

### Prompt 2: Specs
> Write the planning docs: a project plan (scope, out of scope, constraints, risks, definition of done),
> requirements with personas, numbered user stories (US-1…) and functional requirements (FR-1…), architecture.md,
> a UI design doc with wireframes, and security.md. Hard rule: the app must never place, change or cancel orders.
> Stop after the docs so I can review them.

**Why:** spec engineering. Numbered IDs make requirements traceable to tests; the hard rule states the biggest
risk up front; "stop after the docs" keeps a review gate between design and code.
Output: [`01-project-plan.md`](01-project-plan.md), [`02-requirements.md`](02-requirements.md),
[`03-ui-design.md`](03-ui-design.md), [`../architecture.md`](../architecture.md), [`../security.md`](../security.md).

### Prompt 3: Rules file
> Create CLAUDE.md with rules every future session must follow: no order code under webapp/, don't change bot.py's
> trading logic, never read .env, every strategy number goes through one settings schema, finance math stays in pure
> modules, simulated results are always labelled. Add a test that enforces the no-trading rule.

**Why:** context engineering. Rules written once are loaded into every session instead of repeated, and the most
important one is enforced by code ([`tests/test_safety.py`](../tests/test_safety.py)), not trust.

### Prompt 4: Build in layers
> Implement in dependency order: settings → pricing → planner → simulator → analytics → data sources → routes and
> templates. After each layer, run it from the command line and show me real output before moving on. Write the
> tests for each requirement before or with the code, and name them after the requirement.

**Why:** loop engineering. Small verified steps instead of one big generation; tests named after requirements
(e.g. `test_us4_default_plan_matches_spec`) keep the traceability from Prompt 2.

### Prompt 5: Prove it
> Don't tell me something works unless you ran it. Report the actual test count, coverage, and any failures with
> their causes. Then run mutation testing: plant at least 10 deliberate bugs, one at a time, and report which ones
> the tests missed. Strengthen the tests until every one is caught.

**Why:** treats "it works" as a claim to verify. Mutation testing found a gap a green suite hid (mutation 14 in
[`05-testing.md`](05-testing.md)).

### Prompt 6: UI check
> Run the app and screenshot every page. At a 375 px width, measure scrollWidth against innerWidth instead of
> eyeballing it. Check the browser console for CSP errors.

**Why:** asks for a measurement instead of an impression. Output: [`../screenshots/app/`](../screenshots/app/),
manual test M10 in [`05-testing.md`](05-testing.md).

### Prompt 7: Independent review (sent by me to Claude Sonnet, in a separate chat)
> You're reviewing code written by another AI. Find real defects only, in this priority order: [money logic, math,
> config safety, security, routes]. For each: file:line, a reproducing scenario, severity, fix. Drop anything you
> can't substantiate. Under 700 words.

**Why:** model selection and orchestration. A second model with none of the author's reasoning has no stake in the
code. The priority order puts money-affecting code first, the evidence format makes every claim checkable, "drop
anything you can't substantiate" guards against invented findings, and the word limit forces ranking.
Result: 12 findings (§6.4).

### Prompt 8: Triage (Sonnet's findings pasted back to Opus)
> Reproduce each finding before changing anything. Fix the real ones with a regression test; reject the rest with
> a written reason.

**Why:** a reviewer can be wrong too, so each finding is reproduced before acting on it. Result: all 12
reproduced; accepted, partly accepted or rejected in §6.4, with regression tests in
[`tests/test_review_fixes.py`](../tests/test_review_fixes.py).

### Prompt 9: Final audit
> Compare the repo against every requirement in the assignment PDF. For each one: done, partly done or missing,
> with evidence (file, test or screenshot). Flag any doc that claims something the code doesn't do.

**Why:** closes the loop with Prompt 1's checklist, and explicitly targets documentation drift, a failure this
project had already seen (§6.5).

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

Reviewer: **Claude Sonnet**, in a separate chat I ran myself, with none of the author model's reasoning (Prompt 7).
Every finding was reproduced with a script before acting on it (`tests/test_review_fixes.py::test_r*` pins each fix).

| # | Finding (Sonnet) | Reproduced? | Decision and reason |
|---|---|---|---|
| 1 | Live dashboard anchored the equity curve on Alpaca's `last_equity` and added the whole journal on top (curve ended at $102,700 instead of $101,500) | ✅ 102,700 | **Accepted.** Curve now starts at `equity − sum(closed P&L)`, so it always ends at today's equity. `test_r1_*` |
| 2 | Simulator raised `ZeroDivisionError` once a high-volatility path pushed SPY near $25 (strikes ≤ 0) | ✅ crash at vol 100% | **Accepted.** Strike search never goes below $1; the planner skips with a reason if the long put would be below $1. `test_r2_*` |
| 3 | `/planner?spot=10` returned 500 | ✅ crash | **Accepted** (same fix as 2). Spot range kept at 1+: the page now explains the skip instead of crashing. `test_r3_*` |
| 4 | Strike search silently capped at ±$25: at 80% volatility the "10-delta" put was really −0.19 delta | ✅ 575P, δ −0.192 | **Accepted.** Search now walks outward until \|delta\| falls below the target (563P, δ −0.099). `test_r4_*` |
| 5 | Stale sizing example in `planner.py` and `test_planner.py` docstrings | ✅ | **Accepted.** Docstrings corrected (this was the same AI mistake already logged in §6.5; two copies of it survived the first fix) |
| 6 | FR-10 still says 5-minute paths; the code uses 1-minute | ✅ | **Accepted (docs).** FR-10 updated with the reason (5-minute steps overstate losses, `04-implementation-log.md`) |
| 7 | Move gate checked only at minute 30, not on later entry attempts | ✅ structurally; no result changed | **Accepted.** Cheap and closer to a real bot; seeded results were identical before and after, confirming the reviewer's "structural only". `test_r7_*` |
| 8 | A rejected settings file falls back to defaults silently | ✅ | **Accepted.** Every reason except "no file" is now logged as a warning with the failing fields. All-or-nothing loading (decision D6) kept. `test_r8_*` |
| 9 | `config.py` defaults are never validated (e.g. `RISK_PCT = 50` would be used) | ✅ | **Partly accepted.** Rejected the runtime check: refusing or altering defaults would change how the live bot starts (`CLAUDE.md` rule 2), and the defaults are reviewed source code, not user input. Added a test so a bad default fails CI instead. `test_r9_*` |
| 10 | A stop-loss level can sit above the wing width and never trigger (wing 1, delta 0.30, stop 2.0) | ✅ stop $1.01 > width $1.00 | **Partly accepted.** Rejected a settings rule: the credit depends on the market, so no static check can catch it, and loss is still capped by sizing. The planner now warns when the stop cannot trigger. `test_r10_*` |
| 11 | Settings saved on the laptop never reach the bot on the VM (file is git-ignored, nothing syncs it) | ✅ by reading `deploy/` | **Partly accepted (docs only).** Rejected building a sync: pushing files to a production server from a web form is a new attack surface and out of scope. `security.md` now states it as a known limitation and how to copy the file. |
| 12 | IPv6 Host `[::1]:5000` rejected; LAN hosts can never be allowed | ✅ 400 | **IPv6 part accepted** (host parsing fixed, `test_r12_ipv6_*`). **LAN part rejected:** the app has no login, so refusing non-loopback hosts is intended (`security.md`); `test_r12_lan_host_still_rejected` pins that decision. |

**Also from the reviewer, kept as evidence:** it independently confirmed put-call parity to 1e-12 and delta
against finite differences, so no pricing defects.

## 6.5 Where AI made mistakes, failed or misled

Every row below happened in this project and is backed by a file, a test or a screenshot.

| Mistake | Who / where | How it was caught | Fix |
|---|---|---|---|
| A "hand-checked" sizing example that was arithmetically wrong: `size(102_000, 5, 0.40, 5, 50) == 10` (it is 11) | AI-written scaffold docstring | Implementing the formula and checking the arithmetic by hand: 5,100 ÷ 460 = 11.09 | Test pinned with correct numbers; `test_spec_sizing_example_corrected` |
| The settings help text for `TAKE_PROFIT` said the opposite of `config.py` for every value except 0.5 | AI-written schema | Comparing the help text with `config.py` and the break-even formula | Help text rewritten to match `config.py` |
| The manual test script expected take profit 0.4 to be rejected, but 0.4 is inside the allowed 0.1–0.95 range | AI-written `05-testing.md` M7 | Running the test: 0.4 saved successfully, which is correct | Script changed to use 0.05 |
| The implementation log described smoke-test results for code that did not exist yet | AI-written docs in the scaffold | An audit of the real test run (0 tests run, 34 stubs) | Log rewritten from measured results only |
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
- **Rejected:** recreating the trading bot (`bot.py`) inside this project. `CLAUDE.md` rule 2 treats the bot as
  production code; writing a second, untested order path to make the repository look complete would have broken the
  project's most important safety decision. `bot.py` stays a documented stub and the planner documents which detail
  (the ladder step) could not be checked against it.
- **Constrained up front:** order-placing code is banned from `webapp/` by `CLAUDE.md` *and* enforced by
  `tests/test_safety.py`, whose scanner is itself tested against a planted `submit_order` call.

- **Rejected (from the review):** a runtime check on `config.py` defaults (finding 9), a static stop-vs-width
  settings rule (finding 10), a laptop-to-VM settings sync (finding 11) and allowing LAN hosts (finding 12). Each
  has its reason in §6.4; the rejected LAN behaviour is pinned by a test so it cannot change by accident.
- **Caught my own wrong test during triage:** the first regression test for finding 3 assumed SPY at $10 would be
  "too low"; it is not (the long put lands at $4). The test was corrected to check both cases.

## 6.7 Prompting strategies: what worked, what didn't

| Worked | Didn't |
|---|---|
| Specs and rules files *before* code; the AI followed `CLAUDE.md` consistently | Accepting the first test suite at face value (mutation 14) |
| Hard constraints written as rules *and* enforced by tests | AI-written "expected" numbers in specs without checking the arithmetic (sizing example) |
| A requirements checklist before any code (Prompt 1) and an audit against the PDF at the end (Prompt 9) | Letting a log describe results before they existed |
| Asking for what could *not* be verified (`05-testing.md` §5.6) | |
| Smoke-testing each layer from the command line before building on it | |
| A different model for review, with priorities, an evidence format and a word limit (Prompt 7): 12 real findings | |
| Reproducing every review finding before touching code (Prompt 8) | |
