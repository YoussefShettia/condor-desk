# 5. Testing

## 5.1 Strategy

The riskiest parts of Condor Desk are the ones that touch money decisions: position sizing, the settings the live
bot reads, and the claim that the planner and simulator follow the bot's rules. Testing effort follows that risk.

| Level | What | Tool | Where |
|---|---|---|---|
| Unit | Pricing maths, planner, simulator, analytics, settings validation | pytest | `tests/test_pricing.py`, `test_planner.py`, `test_simulator.py`, `test_analytics.py`, `test_settings.py` |
| Integration | `config.py` really applies (and refuses) overrides; data sources against fake Alpaca clients | pytest + `importlib.reload`, fake client objects | `test_settings.py::test_config_module_applies_overrides`, `test_data_source.py` |
| HTTP / system | Every page, CSRF, headers, escaping, bad input, error pages | Flask test client | `tests/test_app.py` |
| Safety | No order-placing code anywhere in the web app | Source scan | `tests/test_safety.py` |
| Test quality | Do the tests catch real bugs? | Hand-run mutation testing | §5.4 below |
| Manual | Visual check, responsive layout, end-to-end settings round-trip into the bot | Browser | §5.5 below |
| Independent review | A second AI model reviews the code against `bot.py` and `security.md` | Claude Sonnet sub-agent | `docs/06-ai-workflow.md`; regression tests in `tests/test_review_fixes.py` |

### Oracles: how a test knows the right answer

AI-written finance code can look right while being wrong, so tests avoid re-using the code's own formulas where
possible and check *independent* facts instead:

- **Put-call parity** (`C − P = S − K` at zero rate) and **call delta − put delta = 1**: identities that any
  correct Black-Scholes implementation satisfies, whatever the inputs.
- **Intrinsic value at expiry** and **lognormal median → 50%**: closed-form values.
- **Hand-worked sizing case**: `size(102_000, 5, 0.40)` must give 10 contracts; the working goes in the test's
  docstring. Sizing from the best credit instead of the worst would give 11.
- **Payoff at known prices**: at SPY = 500 or 700 the loss must be exactly `width − credit`; at the breakevens the
  P&L must be exactly zero.
- **Accounting identities in the simulator**: every day is a trade, a skip or a no-entry; final equity equals start
  plus the sum of trade P&L; no trade ever loses more than `RISK_PCT` of the equity it was sized from.

## 5.2 Running the tests

```bash
.venv/bin/python -m pytest -q          # Windows: .venv/Scripts/python -m pytest -q
```

Coverage (measured with `coverage`, a dev-only tool not in `requirements.txt`):

```bash
.venv/bin/pip install coverage
.venv/bin/python -m coverage run --source=webapp,strategy_settings -m pytest -q
.venv/bin/python -m coverage report
```

Target: **≥ 85%** on `webapp/` and `strategy_settings.py` (NFR-6). **TODO:** record the actual figures here.

## 5.3 Requirement coverage

| Requirement | Tests |
|---|---|
| US-1 dashboard | `test_analytics.py::test_us1_summary`, `test_app.py::test_dashboard_kpis` |
| US-2/3 journal + CSV | `test_app.py::test_journal_*`, `test_us3_csv_export`, `test_analytics.py::test_us2_*` |
| US-4/5/6 planner | `test_planner.py` (all), `test_app.py::test_us4_*` |
| US-7 simulator | `test_simulator.py` (all), `test_app.py::test_simulator_*` |
| US-8/9/11 settings | `test_settings.py` (all), `test_app.py::test_us8_*`, `test_us11_reset` |
| US-10 no keys needed | `test_app.py::test_us10_*` (whole suite runs in demo mode) |
| FR-7 sizing = bot | `test_planner.py::test_fr7_*` |
| FR-12 / NFR-1 read-only | `test_safety.py`, `test_data_source.py::test_live_source_only_reads` |
| NFR-2 security | `test_app.py::test_security_headers`, `test_settings_rejects_*`, `test_reset_needs_post_and_csrf` |
| NFR-3 no secrets | `test_app.py::test_no_secrets_in_pages` |
| NFR-4 degrade gracefully | `test_app.py::test_journal_escapes_html_and_csv_formulas` (live mode, no keys) |

## 5.4 Mutation testing: testing the tests

All tests passing on the first run is a warning sign rather than a success: it can mean the tests are too weak to
fail. So deliberately break the code and check whether the suite notices.

| Mutation | Caught? |
|---|---|
| Sizing uses the best credit instead of the worst | |
| Break-even win rate formula inverted | |
| Put delta sign flipped | |
| Stop loss loosened to 3× its level | |
| Settings range check removed | |
| CSRF check removed | |
| `X-Frame-Options` header removed | |
| Take profit loosened 1.5× | |

**TODO:** fill in the result column and add a pinned test for every mutation that is missed. A missed mutation
means the test cannot tell right code from wrong code — fix the test, not the mutation.

## 5.5 Manual test script

Run with `python run_web.py` in demo mode, browser at `http://127.0.0.1:5000`.

| # | Steps | Expected | Result |
|---|---|---|---|
| M1 | Open `/` with no `.env` present | Dashboard with demo banner, KPIs, equity curve, recent trades | |
| M2 | Journal → Action "Close" → Filter | Only close rows; CSV link carries the filter | |
| M3 | Journal with start date `yesterday` in URL | Message "Ignored the start date", page still renders | |
| M4 | Planner, defaults | "Bot would open", 588/593P 607/612C, 10 contracts, max loss ≤ 5% equity | |
| M5 | Planner, yesterday's close 588 | Skip reason "SPY has moved +2.04%"; plan still shown | |
| M6 | Simulator, Run (250 days, seed 7) | Results < 1 s; same numbers on re-run | |
| M7 | Settings: risk 25, take profit 0.4 → Save | "Nothing was saved", "Must be between 0.5 and 10.", file not written | |
| M8 | Settings: risk 4, take profit 0.4 → Save | "Saved. 2 setting(s) differ"; `strategy_settings.json` = `{"RISK_PCT": 4.0, "TAKE_PROFIT": 0.4}`; `python -c "import config; print(config.RISK_PCT)"` prints 4.0 | |
| M9 | Settings → Reset to defaults | File deleted; `config.RISK_PCT` back to 5.0 | |
| M10 | Browser at 375 × 812 (mobile) | Single column, no horizontal scroll (`scrollWidth == innerWidth`) | |
| M11 | OS in dark mode | Dark palette, charts readable | |

**TODO:** run each row and fill in the result. Do not mark a row pass without doing it — and note that a
headless-Chrome screenshot at a narrow width is not a viewport measurement (headless Chrome has a minimum window
width of about 500 px).

## 5.6 What is not tested

- **Live mode against the real Alpaca API.** Tests use fake clients; the real API is not called during
  development, so the paper account is never touched.
- **Model accuracy.** No test can show that Black-Scholes without a volatility smile prices real 0DTE options
  well; it does not, especially for far out-of-the-money puts. The simulator is labelled accordingly.
- **Browser compatibility** beyond Chrome (desktop and mobile emulation).
