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
| Independent review | A second AI model reviews the code against `bot.py` and `security.md` | Claude Sonnet (separate chat) | `docs/06-ai-workflow.md`; regression tests in `tests/test_review_fixes.py` |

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

Target: **≥ 85%** on `webapp/` and `strategy_settings.py` (NFR-6). Measured (`--source=webapp,strategy_settings,report`):

| Module | Statements | Missed | Coverage |
|---|---|---|---|
| `report.py` | 38 | 1 | 97% |
| `strategy_settings.py` | 131 | 9 | 93% |
| `webapp/__init__.py` | 227 | 13 | 94% |
| `webapp/analytics.py` | 91 | 3 | 97% |
| `webapp/charts.py` | 104 | 9 | 91% |
| `webapp/data_source.py` | 140 | 19 | 86% |
| `webapp/planner.py` | 94 | 1 | 99% |
| `webapp/pricing.py` | 55 | 3 | 95% |
| `webapp/simulator.py` | 120 | 4 | 97% |
| **Total** | **1000** | **62** | **94%** |

(Measured after the independent review fixes; before them it was 93% of 970 statements.)

Most of the misses in `data_source.py` are the real Alpaca client construction, which tests deliberately never
reach (§5.6). The suite has **502 tests** and runs in about 3 s.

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
| NFR-2 security | `test_app.py::test_security_headers`, `test_settings_rejects_*`, `test_us11_reset`, `test_untrusted_host_rejected` |
| NFR-3 no secrets | `test_app.py::test_no_secrets_in_pages` |
| NFR-4 degrade gracefully | `test_app.py::test_live_mode_without_keys_shows_banner`, `test_journal_escapes_html_and_csv_formulas` |

## 5.4 Mutation testing: testing the tests

All tests passing on the first run is a warning sign rather than a success: it can mean the tests are too weak to
fail. So deliberately break the code and check whether the suite notices.

Re-run after the review fixes with the same result (14/14). Each mutation was applied to a fresh copy of the repository and the full suite run with `-x`. The script lives
outside the repository; each row is one `str.replace` on one line.

| # | Mutation | Caught? | First test to fail |
|---|---|---|---|
| 1 | Sizing uses the best credit instead of the worst | ✅ | `test_planner.py::test_fr7_plan_uses_worst_credit_not_mid` |
| 2 | Break-even win rate formula inverted | ✅ | `test_app.py::test_dashboard_kpis` (also `test_fr9_*`) |
| 3 | Put delta sign flipped | ✅ | `test_planner.py::test_us4_legs_in_order` (also `test_delta_difference_is_one`) |
| 4 | Stop loss loosened to 3× its level | ✅ | `test_simulator.py::test_exits_trigger_at_the_configured_levels` |
| 5 | Settings range check removed | ✅ | `test_app.py::test_us8_settings_rejects_invalid` |
| 6 | CSRF check removed | ✅ | `test_app.py::test_settings_rejects_missing_csrf` |
| 7 | `X-Frame-Options` header removed | ✅ | `test_app.py::test_security_headers` |
| 8 | Take profit loosened 1.5× | ✅ | `test_simulator.py::test_exits_trigger_at_the_configured_levels` |
| 9 | Move gate removed from the planner | ✅ | `test_app.py::test_us4_planner_shows_skip_reason` |
| 10 | CSV formula guard disabled | ✅ | `test_analytics.py::test_csv_safe` |
| 11 | Host allowlist removed | ✅ | `test_app.py::test_untrusted_host_rejected` |
| 12 | Invalid settings file half-applied | ✅ | `test_settings.py::test_invalid_file_applies_nothing` |
| 13 | Wing width ignored (fixed $5 wings) | ✅ | `test_app.py::test_planner_uses_saved_settings` |
| 14 | Simulator ignores the minimum-credit rule | ❌ first run → ✅ | `test_simulator.py::test_low_volatility_days_never_enter` (added) |

**Mutation 14 was missed at first.** `test_entry_never_below_min_credit` stayed green because the entry fill is
floored at the minimum credit, which hid the violation, and at 15% volatility no day ever offers less than the
minimum. The fix was a new test at 2% volatility, where every day must end with no entry. That is the lesson the
assignment asks for: the first green suite could not tell right code from wrong code on that rule.

## 5.5 Manual test script

Run with `python run_web.py` in demo mode, browser at `http://127.0.0.1:5000`.

Run on 6 Dec 2026 against `python run_web.py` in demo mode, driven by headless Chrome (Playwright) plus HTTP
requests for the round-trip rows. Screenshots are in `screenshots/app/`.

| # | Steps | Expected | Result |
|---|---|---|---|
| M1 | Open `/` with no `.env` present | Dashboard with demo banner, KPIs, equity curve, recent trades | ✅ `01-dashboard.png` |
| M2 | Journal → Action "Close" → Filter | Only close rows; CSV link carries the filter | ✅ `02-journal-filtered.png`; CSV link is `/journal.csv?action=close&start=…` |
| M3 | Journal with start date `yesterday` in URL | Message "Ignored the start date", page still renders | ✅ 200 with the message (also `test_journal_bad_date_message`) |
| M4 | Planner, defaults | "Bot would open", 588/593P 607/612C, 10 contracts, max loss ≤ 5% equity | ✅ `03-planner-trade.png`: 10 contracts, $4,644 at risk (4.6%) |
| M5 | Planner, yesterday's close 588 | Skip reason "SPY has moved +2.04%"; plan still shown | ✅ `04-planner-skip.png` |
| M6 | Simulator, Run (250 days, seed 7) | Results < 1 s; same numbers on re-run | ✅ 0.17 s; identical on re-run (`05-simulator.png`) |
| M7 | Settings: risk 25, take profit 0.05 → Save | "Nothing was saved", "Must be between 0.5 and 10.", file not written | ✅ `07-settings-error.png`; no file written. (0.4 from the original script is a *valid* take profit, so 0.05 was used.) |
| M8 | Settings: risk 4, take profit 0.4 → Save | "Saved. 2 setting(s) differ"; file = `{"RISK_PCT": 4.0, "TAKE_PROFIT": 0.4}`; `import config` gives 4.0 | ✅ all three; `config` imported from **another directory** (`/tmp`) also gave `4.0 0.4` |
| M9 | Settings → Reset to defaults | File deleted; `config.RISK_PCT` back to 5.0 | ✅ |
| M10 | Browser at 375 × 812 (mobile) | Single column, no horizontal scroll | ✅ `scrollWidth == innerWidth == 375` on all five pages (`08-mobile-375.png`) |
| M11 | OS in dark mode | Dark palette, charts readable | ✅ `09-dark-mode.png` |

Response times measured locally: dashboard 3 ms, journal 5 ms, planner 2 ms, settings 2 ms (NFR-5: < 300 ms).
The only browser console message was the expected `400` for the deliberately invalid settings submission in M7;
there were no Content-Security-Policy violations.

## 5.6 What is not tested

- **Live mode against the real Alpaca API.** Tests use fake clients; the real API is not called during
  development, so the paper account is never touched. The attribute names used on Alpaca's response objects
  (`equity`, `account_number`, `latest_trade.price`, …) follow alpaca-py's documented models but have not been run
  against a real account.
- **The planner against the real `bot.py`.** `bot.py` is not in this repository (see its docstring), so the credit
  ladder step (`planner.LADDER_STEP = 0.02`) follows the spec, not a line-by-line comparison with the bot.
- **Model accuracy.** No test can show that Black-Scholes without a volatility smile prices real 0DTE options
  well; it does not, especially for far out-of-the-money puts. The simulator is labelled accordingly.
- **Browser compatibility** beyond Chrome (desktop and mobile emulation).
