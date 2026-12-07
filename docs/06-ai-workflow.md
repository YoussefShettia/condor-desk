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
| Implementation and tests | Opus (Claude Code) | Can run the code, tests and server itself, so it verifies rather than guesses |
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

### P3+: Follow-up prompts
> **TODO: add your own** follow-up prompts here (and their screenshots), e.g. any request to change the design,
> rerun tests, or fix a bug, with a line on why you asked and what changed.

## 6.3 Where AI produced useful results

| Result | Evidence |
|---|---|
| Faithful reading of existing code: the planner reproduces the bot's three-step credit ladder and sizes from the *worst* credit, a detail easy to miss | `test_planner.py::test_fr7_*` |
| Specs with traceability from user stories to tests | `docs/02-requirements.md` §2.5, `docs/05-testing.md` §5.3 |
| Self-verification: smoke tests before the UI, mutation testing, coverage, browser checks | `docs/05-testing.md` |
| Cross-model review catching defects the author model missed | §6.4 |

**TODO:** replace the generic rows above with the specific results you got, each linked to a file, commit or
screenshot.

## 6.4 Independent review: accepted and rejected findings

Every finding must be **reproduced before acting on it**.

| # | Finding (Sonnet) | Reproduced? | Decision |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |

**TODO:** fill this in from the real review. Aim to include at least one *rejected* finding with a reason: showing
that you can decline a plausible-looking AI suggestion is worth more than accepting all of them.

## 6.5 Where AI made mistakes, failed or misled

| Mistake | How it was caught | Fix |
|---|---|---|
| A green test suite that still misses deliberate bugs | Mutation testing | Pinned tests where wrong code gives a different answer |
| Plausible-but-wrong finance code (e.g. sizing from the expected credit instead of the worst) | Line-by-line comparison with `bot.py` | Pinned sizing test with hand-worked arithmetic |
| A misleading headless screenshot suggesting the mobile layout was broken | Measuring `scrollWidth` in a real viewport | Kept the CSS, discarded the screenshot |
| Reviewer model overstating its own evidence | Reproducing the scenario | Finding kept, claim corrected in the log |

**TODO:** replace these with the actual incidents you hit. Keep the table even if some rows are flattering to the
AI — the assignment grades this section on evidence of critical evaluation.

## 6.6 Questioned, corrected or rejected AI output

- **Questioned:** "all tests pass" — treated as a claim to test, which led to mutation testing.
- **Questioned:** the strategy's own break-even claim in `STRATEGY.md` (also AI-written) — modelled and compared.
- **Constrained up front:** order-placing code is banned from `webapp/` by `CLAUDE.md` *and* enforced by a test, so
  the rule cannot quietly erode in a later AI session.

**TODO:** add the specific corrections and rejections from this build.

## 6.7 Prompting strategies: what worked, what didn't

| Worked | Didn't |
|---|---|
| Specs and rules files *before* code; the AI followed `CLAUDE.md` consistently | Accepting the first test suite at face value |
| Hard constraints written as rules *and* enforced by tests | Trusting a screenshot without measuring |
| A different model for review, with priorities, an evidence format and a word limit | Letting either model's numbers stand unverified |
| Asking for what could *not* be verified (see `docs/05-testing.md` §5.6) | A one-line opening brief with no constraints |
| Smoke-testing each layer from the command line before building on it | |
