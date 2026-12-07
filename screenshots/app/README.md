# Application screenshots

Screenshots of the finished application, captured on 6 Dec 2026 from `python run_web.py` in demo mode with
headless Chrome at 1360 px wide (full-page captures). They double as evidence for the manual test script in
[`../../docs/05-testing.md`](../../docs/05-testing.md) §5.5.

| File | What it shows | Manual test |
|---|---|---|
| `01-dashboard.png` | Dashboard: demo banner, market status, KPIs (win rate against both the on-paper and the realized break-even rate), equity curve, recent journal rows | M1 |
| `02-journal-filtered.png` | Journal filtered to `close` rows from 1 Oct 2026, with the CSV link carrying the filter | M2 |
| `03-planner-trade.png` | Planner with the defaults: the bot would open 588/593P 607/612C, 10 contracts, 4.6% of equity at risk, payoff chart | M4 |
| `04-planner-skip.png` | Planner with yesterday's close at 588: "SPY has moved +2.04%", the plan still shown so you can see why | M5 |
| `05-simulator.png` | Simulator, 250 days, seed 7: labelled model output, KPIs, equity curve, P&L histogram, worst days | M6 |
| `06-settings.png` | Settings: grouped form with each allowed range, default and help text | — |
| `07-settings-error.png` | Settings after submitting risk 25% and take profit 0.05: "Nothing was saved", per-field messages | M7 |
| `08-mobile-375.png` | Planner at a 375 px viewport: single column, no horizontal scroll (measured, not eyeballed) | M10 |
| `09-dark-mode.png` | Simulator with the OS in dark mode | M11 |

The scaffold these pages grew from is in [`../intermediate/`](../intermediate/).
