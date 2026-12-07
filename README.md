# Condor Desk

A web application for watching, understanding, stress-testing and tuning an automated options-trading bot.
Built with AI as the main engineering collaborator, for the *AI-Assisted Software Engineering* final project.

![The Condor Desk dashboard in demo mode](screenshots/app/01-dashboard.png)

*Dashboard in demo mode: 120 simulated trading days generated with the bot's own rules. Every page is in
[`screenshots/app/`](screenshots/app/); the scaffold it grew from is in
[`screenshots/intermediate/`](screenshots/intermediate/).*

## Quick start

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt     # Windows
# .venv/bin/pip install -r requirements.txt       # macOS / Linux
.venv/Scripts/python run_web.py                   # open http://127.0.0.1:5000
.venv/Scripts/python -m pytest -q
```

No API keys are needed: the app is designed to start in **demo mode** with simulated data. To view a real
Alpaca *paper* account (read-only), put `ALPACA_API_KEY`, `ALPACA_SECRET_KEY` and `ALPACA_PAPER=true` in
`.env` and run `CONDOR_DESK_MODE=live .venv/Scripts/python run_web.py`.

> **Status:** all five pages work in demo mode; **502 automated tests pass** (94% coverage, 14/14 deliberate bugs
> caught by mutation testing, 12 independent-review findings triaged). `bot.py` is intentionally a documented stub here: the live bot is production code
> kept out of this UI project (see its docstring and `CLAUDE.md` rule 2).

---

## 1. Project overview

**Project name:** Condor Desk

**Purpose.** The repository starts from a working trading bot (`bot.py`) that sells a same-day (0DTE) SPY iron
condor on an Alpaca paper account. The bot has no interface: checking on it means reading `bot.log`, and changing
a rule means editing Python. Condor Desk is a web app that sits beside the bot and closes those gaps. It never
places a trade itself.

**Main features**

| Page | What it does |
|---|---|
| **Dashboard** | Account equity, today's position, win rate vs. the win rate needed to break even, max drawdown, equity curve, recent trades |
| **Journal** | Every trade the bot logged, filterable by action and date, exportable as CSV |
| **Planner** | Enter SPY price, volatility and time left; see the condor the bot would build, its size, max loss, and a payoff diagram, or the reason the bot would sit out |
| **Simulator** | Runs the bot's rules over hundreds of simulated trading days; shows return, drawdown and P&L distribution |
| **Settings** | Edits the strategy numbers with range validation; the bot reads them on start-up and ignores the whole file if anything is invalid |

## 2. Architecture summary

```
Browser ──► Flask routes ──► pure services (pricing · planner · simulator · analytics) ──► SVG charts
                 │
                 ├── data_source: DemoSource (simulated) | AlpacaSource (read-only paper account)
                 │
                 └── strategy_settings.py ◄── also imported by the bot's config.py
                          │ writes validated JSON
                          ▼
                 strategy_settings.json ──► read by bot.py at start-up ──► Alpaca (orders: bot only)
```

**Technologies:** Python 3.11+, Flask 3 with server-rendered Jinja templates, hand-built SVG charts, plain CSS
with light and dark themes, pytest. The only libraries added to the bot's own are Flask and pytest. No
JavaScript, no CDN, no build step.

**Important design decisions** (full reasoning in [`architecture.md`](architecture.md)):

1. **The web app never trades.** No order code exists under `webapp/`, and a test scans for it.
2. **One settings schema shared by the web app and the bot.** The bot cannot accept a value the form would
   reject, and an invalid file is ignored entirely.
3. **Finance logic in pure modules** with no Flask, network or file access, so it is fast to unit test.
4. **Server-rendered SVG instead of a chart library**, which keeps a strict Content-Security-Policy and works
   offline in demo mode.
5. **Demo mode by default**, so a reviewer with no API keys sees a working app.
6. **A model-based simulator, clearly labelled.** Free data has no historical intraday option prices, so a true
   backtest is not possible.

## 3. AI models and tools used

| Tool / model | Role in this project | Why this tool for this job |
|---|---|---|
| **Claude Code** (desktop app) running **Claude Opus** | Lead engineer: read the assignment and the existing bot, drafted the plan, requirements, architecture and UI design, wrote the code in iterations, wrote the tests, drove the browser for manual checks, drafted the docs | Long, multi-file work that must hold the whole codebase and spec in mind; it can run tests and the server, so it verifies instead of guessing |
| **Claude Opus 5.5** in the Claude app (cloud workspace + access to the project folder on my PC) | Audited the scaffold against the assignment PDF and listed the gaps; then implemented every module, route and template, wrote and ran the tests, coverage and mutation testing, took the app screenshots, and rewrote the implementation log from measured results | It could read the rubric and the real folder and run everything itself, so its report was "measured", not "should work" |
| **Headless Chrome (Playwright)** | Screenshots of every page, the settings form submitted through the real UI, viewport width measured at 375 px | Checks what a user actually sees, with a number instead of an impression |
| **Claude Sonnet** as independent reviewer | In a separate chat I ran myself, with none of the author model's reasoning: found 12 defects (all reproduced), including a wrong live equity curve and two crashes; I accepted 8, partly accepted 3 and rejected one part with reasons (prompts 7–8, [`docs/06-ai-workflow.md`](docs/06-ai-workflow.md) §6.4) | A second model with no stake in the code; cheaper and faster for a read-only audit |
| **`CLAUDE.md`** | Standing instructions loaded into every AI session: hard safety rules, conventions, workflow | Context engineering: rules written once instead of repeated in every prompt |
| *Earlier Claude sessions* | Designed the original condor strategy and wrote `bot.py`, `config.py`, `STRATEGY.md` | Pre-existing work this project builds on |

The full prompt record, including the exact prompt given to the reviewer model, is in
[`docs/06-ai-workflow.md`](docs/06-ai-workflow.md).

## 4. AI engineering analysis

### What the AI did particularly well
- **Spec first, then code that matched it.** The specs predicted the default trade (588/593P 607/612C,
  10 contracts, 4.6% of equity at risk) before any code existed; the implemented planner produced exactly that.
- **Finding a real deployment bug.** The scaffold's settings path was relative to the current directory, so the bot
  on the VM (started from another directory) would have silently ignored every saved setting. Fixed and verified by
  importing `config` from `/tmp` after saving from the browser.
- **Turning a claim into a measurement.** The log said "reproduce this before writing it down". The simulator now
  shows losses overshoot the stop (average loss 2.15× the average win at 1-minute checks, 2.4× at 5-minute), so the
  strategy needs a 68.2% win rate, not the 66.7% in `STRATEGY.md`. Both numbers are now on the dashboard.
- **Self-checking:** independent oracles in tests (put-call parity, a textbook price), mutation testing, coverage,
  and real screenshots with a measured mobile viewport.

### Where the AI struggled or failed
- **Wrong arithmetic in its own spec:** a "hand-checked" sizing example said 10 contracts; the right answer is 11.
- **Contradicting itself:** the settings help text described `TAKE_PROFIT` the opposite way from `config.py`.
- **Describing results before they existed:** the scaffold's implementation log stated smoke-test numbers for code
  that was still `NotImplementedError`. Caught by an audit (0 tests ran), rewritten from measured results.
- **A test suite that looked stronger than it was:** green, yet it missed a deliberately removed min-credit rule
  until mutation testing exposed it (mutation 14 in [`docs/05-testing.md`](docs/05-testing.md)).
- **A test built on a wrong assumption** (low volatility → low credit) and a numerically negative option price.

Full list with evidence: [`docs/06-ai-workflow.md`](docs/06-ai-workflow.md) §6.5.

### Trade-offs and challenges
- **Model vs. backtest:** a historical 0DTE backtest needs paid data. The Black-Scholes model has no volatility
  smile, so it probably flatters the strategy. Accepted for comparing settings, and labelled on the page.
- **Letting the web change the live bot:** useful and also the biggest risk. Mitigated with hard caps, cross-field
  checks, all-or-nothing loading, CSRF, and changes applying only on the bot's next start.
- **No login:** kept localhost-only instead of building authentication. Documented in `security.md`.

### Prompting strategies
| Worked | Didn't work / changed |
|---|---|
| Giving the AI the specs and `CLAUDE.md` *before* asking for code | Asking for tests with no stated oracle: the first tests reused the code's own formulas |
| Stating hard constraints as rules and enforcing them with a test | Trusting "all tests pass" without mutation testing |
| Asking a *different* model to review with priorities, an evidence format and a word limit | Screenshots from headless tools without measuring |
| Requiring the AI to report what it could *not* verify | Letting AI-written "expected values" in a spec stand without checking the arithmetic |
| A requirements checklist before any code, and an audit against the PDF at the end | |

## 5. Engineering reflection

### Without AI: how I'd build it, what I'd cut, and the timeline

- **How I'd build it:** I'd start with the bot as the core loop—basic data ingestion, core strategy logic, and a
  simple dashboard or journal view—before building extra web pages or polish around it.
- **What I'd cut first:**
  - Extra web pages compared with a dashboard-only version—such as separate planner, simulator, journal, and
    settings views—along with dark mode and intermediate UI capture scripts
  - Heavy multi-file test suites and extensive documentation beyond a basic `README.md` and a few targeted checks
- **Estimated timeline:** Roughly 3 to 6 weeks of focused solo work to get a reliable core bot and basic web view
  running without AI assistance.

### What AI made faster or better for me

- **Web and UI scaffolding:** AI helped me stand up routes and templates across `webapp` without getting stuck on
  repetitive boilerplate.
- **Drafting tests and docs:** It sped up writing initial test cases and organizing design notes into structured
  project docs so I wasn't starting every section from a blank page.
- **Layout verification:** Taking screenshots let me visually check layout behavior—such as verifying that the mobile
  view didn't scroll sideways—rather than guessing how pages rendered.

### What AI made harder or riskier

- **Looking done when it wasn't:** At one point I thought the project was close to finished, until an audit showed the
  code had 34 stubs and 0 tests actually running.
- **Spec and log drift:** AI introduced subtle mismatches that I had to catch—like a spec claiming a sizing example
  gave 10 contracts when the real answer was 11, or a settings file path that would have caused the bot on the
  server to silently ignore my saved settings.
- **Tests that looked fine but missed bugs:** My first test suite passed even after a rule was deliberately removed,
  until mutation testing caught the gap.
- **Scope creep:** Because generating new pages and features felt cheap, it was easy to expand into extra web pages
  before every underlying assumption was proven.

### What I learned about engineering with AI

- I learned to treat execution, audits, and mutation testing—not docs or passing-looking tests—as ground truth: I
  can't trust a summary, log, or green test run until I verify the real behavior and edge cases myself.
- I learned to lock down exact math, paths, and invariants early: Catching sizing mistakes, path mismatches, or
  stubbed logic early saves huge rework later.
- I learned to keep changes small and reviewable: Working in focused slices and checking real outputs (including
  layout measurements and audit checks) makes it much easier to spot where AI guessed wrong.
- I learned to keep ownership of judgment: AI is great leverage for drafting code, tests, and docs, but I stay
  responsible for architecture choices, correctness, and deciding what is actually ready.

## 6. Supporting documentation and context files

| File | Contents |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | Instructions and hard rules given to AI coding agents |
| [`architecture.md`](architecture.md) | System architecture, module responsibilities, design decisions |
| [`security.md`](security.md) | Assets, threats, controls and the pre-push checklist |
| [`docs/01-project-plan.md`](docs/01-project-plan.md) | Purpose, scope, platform choice, constraints, assumptions, risks, schedule |
| [`docs/02-requirements.md`](docs/02-requirements.md) | Personas, user stories with acceptance criteria, functional and non-functional requirements, traceability |
| [`docs/03-ui-design.md`](docs/03-ui-design.md) | UX principles, information architecture, wireframes, visual design |
| [`docs/04-implementation-log.md`](docs/04-implementation-log.md) | How the implementation evolved, iteration by iteration |
| [`docs/05-testing.md`](docs/05-testing.md) | Test strategy, coverage targets, mutation testing, manual test script |
| [`docs/06-ai-workflow.md`](docs/06-ai-workflow.md) | Prompt record, AI successes, mistakes, and rejected suggestions |
| [`STRATEGY.md`](STRATEGY.md) | The trading strategy the bot follows |
| [`screenshots/`](screenshots/) | `app/`: the finished application · `intermediate/`: the scaffold (iteration 0) · `prompts/`: AI prompt screenshots |

## Repository layout

```
bot.py, config.py, report.py   the trading bot (config.py reads strategy_settings.json)
strategy_settings.py           settings schema shared by bot and web app
run_web.py                     starts Condor Desk on 127.0.0.1:5000
webapp/                        Flask app: pricing, planner, simulator, analytics, charts, data_source, templates
tests/                         pytest suite (502 tests; pytest.ini puts the repo root on the path)
docs/                          SDLC documents
deploy/                        Google Cloud deployment for the bot
screenshots/                   app and prompt screenshots
```

*Not investment advice. The bot trades a paper account; the simulator is a model, not a prediction.*
