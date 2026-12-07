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
| Audit against the rubric, implementation and tests (iterations 1–2) | Claude Opus 5.5 in the Claude app, with a cloud workspace and access to the project folder on the PC | Could read the PDF and the real folder, run the tests, coverage, mutation testing and a browser itself, so it reported measured results instead of guesses |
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

### P4: Independent review (owner → Claude Sonnet, new chat, project zip attached)
> *Screenshots: `screenshots/prompts/06-sonnet-review-prompt.png`, `07-review-findings.png`*

The P2 prompt, adapted because `bot.py` is a stub: Sonnet was told to check the planner and simulator against
`config.py`, `STRATEGY.md` and the specs instead. It ran the 491 tests itself, then reported 12 findings, each
reproduced numerically, under 700 words.

### P5: Triage (owner → Claude Opus 5.5, same chat as P3)
> *Screenshot: `screenshots/prompts/08-review-triage.png`*

The owner pasted the findings back. Every one was reproduced with a script **before** any change (all 12
reproduced), then accepted, partly accepted or rejected (§6.4). Each accepted fix got a regression test in
`tests/test_review_fixes.py`, and mutation testing was re-run afterwards (14/14 still caught).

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

Reviewer: **Claude Sonnet**, in a separate chat with only the project zip, none of the author model's reasoning.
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
| Asking for an audit against the rubric before asking for the work | Letting a log describe results before they existed |
| Asking for what could *not* be verified (`05-testing.md` §5.6) | A one-line opening brief with no constraints (P1) |
| Smoke-testing each layer from the command line before building on it | |
| A different model for review, with priorities, an evidence format and a word limit (P2/P4): 12 real findings | |
| Reproducing every review finding before touching code (P5) | |

## 6.8 In hindsight: the prompt sequence I would use next time

Written **after** the project, as a lesson. These prompts were *not* sent while building Condor Desk; the real
prompts are P1–P5 above. They fix the two gaps this project exposed: no "prove it" rule (so the scaffold looked
finished while the code was 34 stubs) and no audit against the rubric until the end.

1. **Brief:** "Read the bot and the assignment PDF before doing anything. Propose a platform and why, list every
   requirement as a checklist, and flag anything unclear. Don't write code yet."
2. **Specs:** "Write the plan (scope, out of scope, constraints, risks, definition of done), requirements with
   personas and numbered US-/FR- IDs, architecture.md, UI design and security.md. Hard rule: the app never places,
   changes or cancels orders. Stop after the docs so I can review them."
3. **Rules file:** "Create CLAUDE.md with rules every session must follow [...] and a test that enforces the
   no-trading rule."
4. **Build in layers:** "Implement in dependency order. After each layer, run it and show me real output before
   moving on. Write each requirement's tests with the code and name them after the requirement."
5. **Prove it:** "Don't tell me something works unless you ran it. Report the real test count, coverage and
   failures, then run mutation testing and strengthen the tests until every planted bug is caught."
6. **UI check:** "Screenshot every page; at 375 px measure scrollWidth against innerWidth; check the console."
7. **Independent review (second model):** "Find real defects only, in priority order; file:line, reproducing
   scenario, severity, fix; under 700 words." Then: "Reproduce each finding before changing anything."
8. **Audit before submitting:** "Compare the repo against every requirement in the PDF: done, partly done or
   missing, with evidence. Flag any doc that claims something the code doesn't do."
