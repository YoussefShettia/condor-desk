# Application screenshots

Screenshots of the running application, one per page, captured from the scaffold build
(`CONDOR_DESK_MODE=demo python run_web.py`, headless Chrome at 1360×980).

| File | What it shows |
|---|---|
| `01-dashboard.png` | Dashboard: navigation, demo-mode banner, and the placeholder card listing what the page will show |
| `02-journal.png` | Journal: the action/date filter bar and the "no rows yet" state |
| `03-planner.png` | Planner: the market-conditions form next to the empty result panel |
| `04-simulator.png` | Simulator: the run form, the model-output warning, and the empty results panel |
| `05-settings.png` | Settings: the "applies on next start" note and the empty schema-driven form |

**These capture the scaffold state, not finished results.** The pages render their real layout and
placeholders, which is honest about where the code is. Once `pricing.py`, `planner.py`,
`simulator.py`, `analytics.py` and the settings form are implemented, recapture the same filenames
with real data and rename them to match what they show (`03-planner-trade.png`, `04-planner-skip.png`,
…). Optional extras: `06-settings-error.png` (a rejected value with its message), `07-mobile-375.png`
(a 375 px viewport), `08-dark-mode.png` (the stylesheet already ships both themes).

Name files so the page is obvious from the filename alone; the root README links to them by name.
