# CLAUDE.md: instructions for AI coding agents

This file is loaded by Claude Code at the start of every session in this repository. Other agents (Copilot,
Cursor, ChatGPT) should be given it as context too.

## What this repo is

- `bot.py`, `config.py`, `report.py`: a live 0DTE SPY iron condor bot on an Alpaca **paper** account, deployed to
  a Google Cloud VM (`deploy/`). Treat this code as production.
- `webapp/`: Condor Desk, a Flask web app that observes, explains, simulates and configures the bot.
- `strategy_settings.py`: the settings schema shared by both. `config.py` imports it.
- Specs live in `docs/` and `architecture.md`. Read them before changing behaviour.

## Hard rules

1. **The web app must never place, replace or cancel orders.** Do not import `alpaca.trading.requests` order
   classes or call `submit_order`, `cancel_order*`, `replace_order*`, `close_position*` anywhere under `webapp/`.
   A test (`tests/test_safety.py`) enforces this.
2. **Do not change trading logic in `bot.py`** unless the task explicitly says so. If a change is needed,
   describe it and stop.
3. **Never read, print or commit `.env`.** Never put a key in code, a test, a log line or a page.
4. **Every strategy number must go through `strategy_settings.SCHEMA`.** Adding a setting means adding its type,
   range, group and help text there, plus a test for the range.
5. **Finance maths lives in pure modules** (`pricing.py`, `planner.py`, `simulator.py`, `analytics.py`). No Flask,
   no network, no file I/O in them.
6. **Simulated results must be labelled as model output** wherever they are shown.

## Conventions

- Python 3.11+, standard library first. Only Flask and pytest are added dependencies; ask before adding another.
- Money in dollars as `float`, rounded only for display. Option prices are per share; multiply by 100 per contract.
- Time to expiry is in trading years: `minutes / (390 * 252)`.
- Templates: Jinja2 autoescaping stays on. Only SVG from `webapp/charts.py` is marked `|safe`, and that module
  escapes every string it embeds.
- No inline `<script>` or `style=""` attributes: the CSP forbids them. Put CSS in `webapp/static/app.css`.
- Name tests after the requirement they cover where possible (`test_us4_...`, `test_fr7_...`).

## Workflow expected from an agent

1. Restate the task and list the files you will touch.
2. For behaviour changes, update the relevant spec in `docs/` first.
3. Write or update tests, then code, then run the tests.
4. Report what you changed, what you verified, and anything you could not verify. Do not claim a page works
   unless you rendered it.

## Commands

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_web.py                          # http://127.0.0.1:5000 (demo mode)
CONDOR_DESK_MODE=live .venv/bin/python run_web.py    # read-only against the paper account
.venv/bin/python -m pytest -q
```

On Windows the interpreter lives in `.venv/Scripts/`.
