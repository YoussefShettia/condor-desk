# 4. Implementation Log

How the implementation changed from one iteration to the next. Each iteration should be a git commit
(`git log --oneline`).

> **Status:** iterations 0–2 are specified below from the plan; the code that backs them is still a scaffold (see
> `README.md`). Fill in the commit hashes and screenshots as each iteration lands, and delete this note.

## Iteration 0: specs before code

- Started the repository with `.gitignore` **first** so `.env`, the journal and logs could never be committed.
- Wrote the plan, requirements, architecture, UI design, `security.md` and `CLAUDE.md` before any web code. These
  became the context for every later AI prompt (spec and context engineering): the agent was told to read them, and
  `CLAUDE.md` turns the most important decision ("the web app never trades") into a hard rule.

**Why this order:** a one-line brief plus a PDF gives the AI freedom to invent scope. Turning the brief into
reviewable specs first means every later prompt has something to be checked against.

## Iteration 1: working app

Built in dependency order so each layer could be checked before the next one used it:

1. `strategy_settings.py` + one line in `config.py`. Smoke-tested by importing `config` and validating sample input.
2. `pricing.py` → `planner.py` → `simulator.py`. Smoke-tested from the command line *before* any page existed:
   put-call parity came out at exactly 0.0, and a default plan produced 588/593P 607/612C, 10 contracts, 4.6% risk.
3. `charts.py`, `data_source.py`, the Flask app and templates. Every route hit with the test client (all 200,
   unknown route 404), then each page checked by eye in the browser.

**Change to watch for during this iteration.** The first simulator run used 5-minute steps and showed an average
loss well beyond the 2× the rules intend. Part of that is the model checking too rarely: the real bot checks every
20 seconds, so 5-minute steps let prices jump far past the stop. The gap that survives a shorter step is real —
slippage is paid on both fills, and on a $0.40 credit $0.03 of slippage each way is 15% of the credit.

**Finding about the strategy itself (to verify, not to assume).** If the simulated strategy wins about 71% of
trades — above the 66.7% break-even `STRATEGY.md` quotes — and still loses money, the explanation is that the
66.7% figure assumes every exit happens exactly at the take-profit or stop level. The app should then show a
second, *realized* break-even rate (`|avg loss| ÷ (avg win + |avg loss|)`) next to the on-paper one, on both the
dashboard and the simulator. **TODO:** reproduce this before writing it down as a result.

## Iteration 2: tests and the bugs they find

- Expect a refactor before testing: default arguments like `path=SETTINGS_PATH` are bound once when the function is
  defined, so a test cannot point the bot's `config.py` at a temporary file. Use `path=None` and resolve at call
  time.
- Expect the first suite to pass on the first run. Treat that as a warning sign and run mutation testing (see
  `05-testing.md` §5.4) before believing it.

**TODO:** record the actual bugs found here, with the failing test that found each one.

## Iteration 3: independent review by a second model

A Claude **Sonnet** sub-agent reviews the code against `bot.py` and `security.md` without seeing any of the author
model's reasoning. Rules for handling its output:

1. Reproduce every finding with a script before changing anything.
2. Accept, partly accept, or reject with a written reason — the full table belongs in `06-ai-workflow.md` §6.4.
3. Every accepted fix gets a regression test in `tests/test_review_fixes.py`.

**TODO:** paste the reviewer's findings and your triage here once the review has run.
