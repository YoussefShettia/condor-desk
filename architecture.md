# Architecture

Condor Desk is a small Flask web application that sits beside the existing trading bot. The bot trades; the web
app observes, explains, simulates and configures. They share two things only: the trade journal CSV and the
strategy settings file.

## System context

```
                          ┌──────────────────────────────┐
     Browser (localhost)  │        Condor Desk (Flask)    │
   ─────────────────────► │  routes ─► services ─► SVG    │
                          └───────┬───────────────┬──────┘
                    reads journal │               │ writes validated
                                  ▼               ▼ overrides
                         journal/trades.csv   strategy_settings.json
                                  ▲               │ read at start-up
                   appends trades │               ▼
                          ┌───────┴───────────────────────┐
                          │  bot.py + config.py (unchanged │
                          │  trading logic)                │
                          └───────────────┬───────────────┘
                                          │ orders (bot only)
                                          ▼
                                Alpaca paper account
                                          ▲
                   read-only: account,    │
                   positions, clock, SPY  │
                          Condor Desk (live mode only)
```

## Layers

| Layer | Files | Rule |
|---|---|---|
| Web | `webapp/__init__.py` (app factory, routes, security), `webapp/templates/`, `webapp/static/` | Thin: parse the request, call a service, render. No finance maths. |
| Presentation helpers | `webapp/charts.py` | Turns numbers into SVG strings. Escapes every label. |
| Services (pure) | `webapp/pricing.py`, `webapp/planner.py`, `webapp/simulator.py`, `webapp/analytics.py` | No Flask, no network, no file I/O. Plain inputs, plain dict/dataclass outputs. Fully unit tested. |
| Data sources | `webapp/data_source.py` | `DemoSource` (deterministic simulated data) and `AlpacaSource` (read-only). Same interface. |
| Shared config | `strategy_settings.py` (repo root) | The schema, validation, load/save and `apply_overrides`. Imported by both the web app and `config.py`. |
| Existing bot | `bot.py`, `config.py`, `report.py` | Only change: `config.py` calls `apply_overrides(globals())` on its last line. |

## Module responsibilities

- **`pricing.py`**: Black-Scholes price and delta for calls and puts with no external libraries (`math.erf`), the
  time-to-expiry convention (`minutes / (390 × 252)` of a trading year) and `strike_for_delta`, which searches $1
  strikes for the delta closest to a target.
- **`planner.py`**: `plan_condor()` reproduces `bot.enter()` for hypothetical inputs: move gate, strike selection,
  mid credit, the same three-step credit ladder, the same sizing formula, plus breakevens, probability of
  finishing inside the short strikes (lognormal), break-even win rate, and payoff points for the chart.
- **`simulator.py`**: `simulate()` runs N trading days. Each day draws a realized volatility around the implied
  one, walks SPY in short steps, applies the entry window, move gate, minimum credit and sizing, then manages the
  position with take-profit, stop-loss and end-of-day exit. A seeded `random.Random` keeps results reproducible.
- **`analytics.py`**: Parses journal rows into stats and an equity curve. Tolerates blank or malformed P&L cells.
- **`data_source.py`**: Chooses demo or live from `CONDOR_DESK_MODE`. Live mode lazily imports `alpaca-py`, so
  demo mode works without it. Any live error becomes a `SourceError` that pages show as a banner.

## Key design decisions

| # | Decision | Alternatives considered | Why |
|---|---|---|---|
| D1 | The web app never places orders | Start/stop bot and close-position buttons | Removes the highest-risk feature entirely. The bot already has careful order code; a second order path doubles the ways to lose money. |
| D2 | Flask + server-rendered Jinja templates | FastAPI + React SPA | Same language as the bot, no JS build, every page testable with Flask's test client. The app has five pages and one user. |
| D3 | Charts drawn as SVG on the server | Chart.js / Plotly from a CDN | No third-party script, so a strict CSP (`script-src 'self'`) holds; no network needed in demo mode; charts are testable as strings. |
| D4 | Pure service modules with no Flask imports | Logic inside route functions | Unit tests run in milliseconds; the planner and simulator could be reused by `report.py` or a CLI. |
| D5 | One shared settings module for web and bot | Web app edits `config.py` text; separate validation in each | A single schema means the bot can never accept a value the web would reject. Editing Python source from a web form would be a code-injection risk. |
| D6 | Bot ignores an invalid settings file entirely | Apply the valid subset | Partial application could produce combinations nobody reviewed (e.g. new wing width with old risk %). |
| D7 | Demo mode is the default | Live mode when keys exist | Reviewers have no keys; showing account data should be an explicit choice. |
| D8 | Model-based simulator, labelled as such | Historical backtest | Free data has no intraday option history. A model lets settings be compared on equal terms. |
| D9 | Standard library `random` and `math`, not NumPy | NumPy vectorised paths | Fewer dependencies for graders; the simulation is fast enough. |

## Data formats

- **Journal** (`journal/trades.csv`, written by `bot.journal()`):
  `time, action, reason, contracts, strikes, price, spy, pnl, deltas, iv, order_ids`.
  `action` is `open`, `close` or `skip`; `pnl` is only set on `close` rows.
- **Settings** (`strategy_settings.json`, git-ignored): a flat JSON object of overrides, e.g.
  `{"SHORT_DELTA": 0.12, "WING_WIDTH": 4}`. Keys not in the schema are rejected.

## Request flow example: saving settings

1. `GET /settings` renders the form with current values and a CSRF token stored in the session.
2. `POST /settings` checks the token (400 if missing or wrong).
3. `strategy_settings.validate(form)` coerces types, checks ranges and cross-field rules.
4. On errors: re-render with messages, nothing written. On success: `save()` writes JSON atomically
   (temp file + `os.replace`) and the page confirms. The bot picks the values up next time it starts.

## Testing hooks

`create_app(test_config)` accepts `SETTINGS_PATH`, `JOURNAL_PATH` and `MODE`, so tests point at temporary files
and never touch the real journal or settings.
