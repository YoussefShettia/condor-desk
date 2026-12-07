# 2. Requirements

## 2.1 User personas

### Persona A: Sam, the bot owner (primary)
- **Who:** A computer science student who built the condor bot and runs it on a paper account.
- **Goals:** Know each day whether the bot traded and how it did, without reading a log file. Try rule changes
  safely before letting the bot use them.
- **Frustrations:** `bot.log` is noisy; `report.py` only runs in a terminal; editing `config.py` by hand is easy to
  get wrong (e.g. a take-profit of 5 instead of 0.5).
- **Tech level:** High. Comfortable with Python, new to options.

### Persona B: Priya, the curious reviewer (secondary)
- **Who:** An instructor, classmate or recruiter looking at the GitHub repo.
- **Goals:** Run the project in a couple of minutes, understand what the strategy does and whether it is sensible.
- **Frustrations:** Projects that need API keys before anything works; finance jargon with no explanation.
- **Tech level:** Medium. Can run `pip install` and a Python script. Has no Alpaca account.

### Persona C: Leo, the cautious learner (secondary)
- **Who:** Someone learning about options who wants to see why an iron condor wins often but loses big.
- **Goals:** Change one input (volatility, wing width) and see what happens to risk and reward.
- **Frustrations:** Calculators that give a number with no picture or explanation.
- **Tech level:** Low to medium.

## 2.2 User stories and acceptance criteria

IDs are referenced from tests (`tests/`) and the manual test script (`05-testing.md`).

| ID | Story | Acceptance criteria |
|---|---|---|
| US-1 | As Sam, I want a dashboard showing equity, today's position and headline stats so I can check the bot in seconds. | Dashboard shows mode (demo/live), equity, open position or "flat", trades closed, win rate, total P&L, max drawdown, and an equity curve. |
| US-2 | As Sam, I want to browse every journal entry with filters so I can investigate a bad day. | Journal lists rows newest first; filter by action and date range; invalid dates are ignored with a message, not a crash. |
| US-3 | As Sam, I want to download the filtered journal as CSV so I can analyse it elsewhere. | `/journal.csv` returns `text/csv` with the same filters applied and the bot's column order. |
| US-4 | As Leo, I want to enter SPY price, volatility and time left and see the condor the bot would build. | Planner shows four strikes in order, each leg's delta and price, net credit, width, max loss, contract count and the skip reason if any. |
| US-5 | As Leo, I want a payoff diagram so I can see where the trade makes and loses money. | SVG payoff chart at expiry with breakevens and current SPY marked. |
| US-6 | As Priya, I want to know the win rate the strategy needs just to break even. | Planner and simulator show the break-even win rate from the take-profit and stop-loss settings (66.7% for defaults). |
| US-7 | As Sam, I want to simulate many days under my rules so I can compare settings before using them. | Simulator takes days, seed, IV, realized/implied ratio and returns trades, win rate, return, max drawdown, an equity curve and a P&L histogram. Same seed gives the same result. |
| US-8 | As Sam, I want to edit the strategy numbers in a form so I don't break `config.py`. | Settings page shows each value with its allowed range; invalid input is rejected with a per-field message and nothing is saved. |
| US-9 | As Sam, I want the bot to use my saved settings, and to ignore them if the file is broken. | `config.py` applies valid overrides from `strategy_settings.json`; an invalid or unreadable file leaves every default in place. |
| US-10 | As Priya, I want the app to run without any API keys. | With no `.env`, every page works in demo mode and is clearly labelled as simulated data. |
| US-11 | As Sam, I want to reset settings to the defaults. | A reset button deletes the overrides file after CSRF check. |

## 2.3 Functional requirements

| ID | Requirement | Story |
|---|---|---|
| FR-1 | The system shall read trade history from the bot's journal CSV (live) or generate a deterministic simulated journal (demo). | US-1, US-10 |
| FR-2 | The system shall compute: closed trades, wins, losses, win rate, total, average win and loss, best and worst trade, profit factor, max drawdown, and days skipped. | US-1 |
| FR-3 | The system shall draw the equity curve and charts as server-rendered SVG. | US-1, US-5, US-7 |
| FR-4 | The journal page shall filter by action (`open`, `close`, `skip`) and by inclusive start and end date. | US-2 |
| FR-5 | The system shall export the filtered journal as CSV. | US-3 |
| FR-6 | The planner shall pick the put and call strikes whose \|delta\| is closest to the short delta, wings `WING_WIDTH` further out, using Black-Scholes. | US-4 |
| FR-7 | The planner shall size the trade exactly like `bot.py`: `floor(equity × RISK_PCT% ÷ ((width − worst accepted credit) × 100))`, capped at `MAX_CONTRACTS`. | US-4 |
| FR-8 | The planner shall report a skip reason when the time is outside the entry window, SPY has moved more than `MAX_MOVE_PCT`, the credit is below `MIN_CREDIT`, or the account is too small. The plan is still shown. | US-4 |
| FR-9 | The system shall compute the break-even win rate as `(SL − 1) ÷ ((1 − TP) + (SL − 1))`. | US-6 |
| FR-10 | The simulator shall apply the bot's rules day by day on simulated 1-minute SPY paths (5-minute steps let prices jump past the stop and overstate losses; see `04-implementation-log.md`) and price the condor with Black-Scholes at each step. | US-7 |
| FR-11 | The settings module shall validate type, range and cross-field rules, and shall be shared by the web app and `config.py`. | US-8, US-9 |
| FR-12 | Live mode shall be read-only: account, positions, clock and SPY snapshot only. No order endpoints are called. | Safety |

## 2.4 Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-1 | Safety | The web app shall contain no code path that submits, replaces or cancels an order. |
| NFR-2 | Security | The server binds to 127.0.0.1 by default; every POST requires a valid CSRF token; responses carry CSP, X-Frame-Options, nosniff and Referrer-Policy headers. |
| NFR-3 | Security | No API key or secret is ever rendered in a page or log line; keys only come from `.env`. |
| NFR-4 | Reliability | A missing journal, missing keys, or an Alpaca outage shall degrade to a clear message, never a 500 page. |
| NFR-5 | Performance | Every page except the simulator responds in under 300 ms locally; a 250-day simulation completes in under 3 s. |
| NFR-6 | Testability | Finance logic lives in plain functions with no Flask imports; at least 85% of it is covered by automated tests. |
| NFR-7 | Usability | Every number has a label and unit; every finance term on the planner has a one-line explanation. Works at 375 px wide. |
| NFR-8 | Accessibility | Semantic HTML, labelled form fields, colour is never the only signal (wins/losses also use +/− signs). |
| NFR-9 | Portability | Runs on Python 3.11+ with only Flask and pytest added to the bot's requirements. No JS build step, no CDN. |
| NFR-10 | Honesty | Simulated results are labelled as model output wherever they appear. |

## 2.5 Traceability

| Story | Page / module | Automated tests |
|---|---|---|
| US-1 | `/` · `analytics.py` | `test_analytics.py`, `test_app.py::test_dashboard_*` |
| US-2, US-3 | `/journal`, `/journal.csv` | `test_app.py::test_journal_*` |
| US-4, US-5, US-6 | `/planner` · `planner.py`, `pricing.py` | `test_pricing.py`, `test_planner.py` |
| US-7 | `/simulator` · `simulator.py` | `test_simulator.py` |
| US-8, US-9, US-11 | `/settings` · `strategy_settings.py`, `config.py` | `test_settings.py`, `test_app.py::test_settings_*` |
| US-10 | all pages · `data_source.py` | `test_app.py` (runs entirely in demo mode) |
