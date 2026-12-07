# Condor Desk

A web application for watching, understanding, stress-testing and tuning an automated options-trading bot.
Built with AI as the main engineering collaborator, for the *AI-Assisted Software Engineering* final project.

![The Condor Desk dashboard in demo mode](screenshots/app/01-dashboard.png)

*Dashboard in demo mode. This capture shows the scaffold: the layout, banner and navigation are real, the
KPIs and equity curve are still placeholders. More pages in [`screenshots/app/`](screenshots/app/).*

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

> **Status:** this repository is currently the **file structure and specification set**. Documents are written;
> the code modules and tests are scaffolds with their responsibilities and TODO markers in place.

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

<!-- TODO: confirm this table matches the tools you actually used, and add/remove rows. -->

| Tool / model | Role in this project | Why this tool for this job |
|---|---|---|
| **Claude Code** (desktop app) running **Claude Opus** | Lead engineer: read the assignment and the existing bot, drafted the plan, requirements, architecture and UI design, wrote the code in iterations, wrote the tests, drove the browser for manual checks, drafted the docs | Long, multi-file work that must hold the whole codebase and spec in mind; it can run tests and the server, so it verifies instead of guessing |
| **Claude Sonnet** (sub-agent launched from Claude Code) | Independent code reviewer: given the specs and `bot.py`, none of the author model's reasoning, asked to find where the planner and simulator diverge from the real bot, plus maths and security defects | A second model with no stake in the code; cheaper and faster for a read-only audit |
| **Claude's built-in browser** | Manual UI testing: clicking through pages, submitting the settings form, measuring layout at 375 px | Checks what a user actually sees |
| **`CLAUDE.md`** | Standing instructions loaded into every AI session: hard safety rules, conventions, workflow | Context engineering: rules written once instead of repeated in every prompt |
| *Earlier Claude sessions* | Designed the original condor strategy and wrote `bot.py`, `config.py`, `STRATEGY.md` | Pre-existing work this project builds on |
| *TODO: other tools* | e.g. ChatGPT for brainstorming, Copilot in the IDE | Add their role and put prompt screenshots in `screenshots/prompts/` |

The full prompt record, including the exact prompt given to the reviewer model, is in
[`docs/06-ai-workflow.md`](docs/06-ai-workflow.md).

## 4. AI engineering analysis

### What the AI did particularly well
- Turning a vague request into a spec: a plan with a scope boundary, risks, and a traceability table linking
  every user story to the tests that cover it.
- Reading existing code faithfully: the planner is specified to reproduce the bot's credit ladder and sizing
  formula exactly, including the detail that the bot sizes from the *worst* credit it would accept.
- Self-checking: smoke tests before the UI, mutation testing, coverage, browser checks.

### Where the AI struggled or failed
- Tests that pass too easily: a first suite can be green and still miss deliberate bugs.
- Plausible but wrong code that only a line-by-line comparison with `bot.py` exposes.
- Overstated evidence in review notes; every claim has to be reproduced before acting on it.

<!-- TODO: after implementation, replace the two lists above with specific incidents and links to files/commits. -->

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
| Requiring the AI to report what it could *not* verify | |

## 5. Engineering reflection

> **TODO: rewrite this section in your own words before submitting.** It is your reflection, not the AI's.

- **Without AI:** I would have built a smaller app, probably the dashboard and journal only, over a week or
  more. The planner and simulator would have been out of reach in the time available.
- **What AI made more effective:** going from idea to a full specification quickly; boilerplate (Flask routes,
  templates, CSS); writing many tests; running the verify loop without doing each step by hand.
- **What AI made harder:** it is easy to accept a lot of plausible code at once. The risky parts needed slower,
  line-by-line checking, and the first tests were weaker than they looked.
- **What I learned:** specs and rules files are the steering wheel. A second model as reviewer catches things the
  first one rationalizes. "Tests pass" means little until you have seen the tests fail for the right reasons.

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
| [`screenshots/`](screenshots/) | `app/`: the finished application · `prompts/`: AI prompt screenshots |

## Repository layout

```
bot.py, config.py, report.py   the trading bot (config.py reads strategy_settings.json)
strategy_settings.py           settings schema shared by bot and web app
run_web.py                     starts Condor Desk on 127.0.0.1:5000
webapp/                        Flask app: pricing, planner, simulator, analytics, charts, data_source, templates
tests/                         pytest suite
docs/                          SDLC documents
deploy/                        Google Cloud deployment for the bot
screenshots/                   app and prompt screenshots
```

*Not investment advice. The bot trades a paper account; the simulator is a model, not a prediction.*
