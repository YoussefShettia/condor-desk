# 1. Project Plan: Condor Desk

## 1.1 Purpose

The repository already has a working trading bot (`bot.py`). It trades a same-day (0DTE) SPY iron condor on an
Alpaca **paper** account and runs unattended on a small cloud VM. The bot has no user interface: to see what it
is doing you read `bot.log`, or run `report.py` in a terminal. Its rules are numbers in `config.py`, and
`STRATEGY.md` admits that the strategy "hasn't been backtested".

**Condor Desk** is a web application that sits next to the bot and fixes those gaps:

1. **See it.** A dashboard of the account, the day's position and the bot's track record, built from the bot's
   own trade journal.
2. **Understand it.** A trade planner that rebuilds the bot's entry decision for any market conditions, shows the
   strikes, credit, position size, maximum loss and a payoff diagram, and explains why the trade would be skipped.
3. **Test it.** A simulator that runs the bot's exact rules (entry gate, minimum credit, sizing, take-profit,
   stop-loss, end-of-day exit) over hundreds of simulated trading days, so a rule change can be judged before the
   bot trades it.
4. **Tune it.** A settings page that edits the strategy numbers with validation, written to a file the bot reads.

## 1.2 Scope

| In scope (v1) | Out of scope (v1) |
|---|---|
| Dashboard, journal, planner, simulator, settings pages | Placing, changing or cancelling orders from the web |
| Demo mode with simulated data (works with no API keys) | Multi-user accounts, sign-up, roles |
| Read-only live mode against the Alpaca paper account | Live (real-money) trading of any kind |
| Settings file the bot reads at start-up, with validation | Historical intraday option backtests (no free data) |
| Automated tests (unit + HTTP) and a manual test script | Hosting the web app on the public internet |
| Full SDLC documentation and AI workflow record | Mobile app build |

The deliberate boundary is **the web app never trades**. The bot stays the only thing that sends orders. A bug in
the web app therefore cannot lose money.

## 1.3 Platform choice: web application

Three platforms were allowed. Web was chosen because:

- The bot is Python. A Python web framework (Flask) can read the bot's own config and journal format directly, so
  there is one language and one virtual environment. A mobile app would need a second language plus an API layer;
  a desktop app is harder to screenshot, test over HTTP, and share.
- A browser page is the easiest thing for a grader to run: `python run_web.py`, open `localhost:5000`.
- Flask's test client allows every page to be tested automatically without a browser.

## 1.4 Constraints

- **Money safety.** The account is paper, but the bot must never be put in a worse state by this project. The web
  app is read-only against Alpaca; the only thing it writes is the settings file, and every value in it is
  range-checked by the same code the bot uses to read it.
- **No secrets in the repository.** The Alpaca keys live in `.env`, which is git-ignored. The repository is public.
- **Free data only.** The free feed gives approximate option quotes and no historical intraday option prices. That
  is why the simulator is model-based (Black-Scholes on simulated SPY paths) rather than a historical backtest.
- **Graders have no API keys.** Every page must work in demo mode with no network access.
- **Time.** One focused build session plus documentation, before the 8 Dec 2026 deadline.
- **Small dependency footprint.** Flask and pytest only. No JavaScript build step, no chart library from a CDN.

## 1.5 Assumptions

- SPY options have $1 strikes near the money, expire every trading day, and a regular session is 390 minutes.
- Black-Scholes with a single implied volatility (no smile) is a fair enough model to compare rule settings
  against each other. It is not good enough to predict real profits, and the app says so wherever results appear.
- The web app runs on the owner's machine (localhost) for a single user.
- The bot's journal format (`journal/trades.csv`, columns in `bot.JOURNAL_FIELDS`) is stable.

## 1.6 Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A bad settings value makes the bot take oversized risk | Medium | High | Schema with hard min/max per field, cross-field checks, bot ignores an invalid file and falls back to defaults |
| Simulator results are mistaken for real expected returns | High | Medium | Labelled "model, not a backtest" on the page and in docs; realized-vs-implied volatility is an explicit input |
| AI-generated finance maths is subtly wrong | Medium | High | Independent checks in tests: put-call parity, intrinsic value at expiry, delta bounds, sizing formula checked against the bot line for line |
| Keys leak into the public repo | Low | High | `.gitignore` for `.env`; demo mode default; `security.md` checklist; grep before every push |
| Web page exposes account data to the network | Low | Medium | Binds to 127.0.0.1 only; CSRF on the one form that writes; strict security headers |

## 1.7 Work breakdown and schedule

| Phase | Output | AI role |
|---|---|---|
| Plan | This document | Claude Code drafts from the assignment PDF and the existing bot, including the scope boundary (no trading from the web); owner reviews |
| Requirements | `02-requirements.md` | Claude drafts requirements, personas and stories, plus a traceability table so each story maps to a page and a test |
| Design | `architecture.md`, `03-ui-design.md` | Claude proposes the structure: pure logic kept out of Flask for testability |
| Implement | `webapp/`, `strategy_settings.py` | Claude Code writes code in iterations, each followed by tests |
| Test | `tests/`, `05-testing.md` | Opus writes tests; Claude Sonnet, in a separate chat, does an independent review |
| Document | `README.md`, `06-ai-workflow.md`, `security.md` | Claude drafts; owner reviews and writes the personal reflection |

## 1.8 Definition of done

- Every page renders in demo mode with no `.env` file.
- The test suite passes.
- Settings saved from the web are read back by `config.py`, and an invalid file is ignored by the bot.
- README contains all six required sections; `/screenshots` holds app and prompt screenshots.
- `git grep` finds no API keys.
