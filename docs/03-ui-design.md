# 3. UI and UX Design

## Principles

1. **Answer the owner's first question first.** The dashboard opens on "Is the bot in a trade, and how is it
   doing?" Everything else is one click away.
2. **Every number explains itself.** Labels carry units ($, %, contracts). Finance terms on the planner have a
   one-line plain-English hint underneath.
3. **Never hide that data is simulated.** Demo mode shows a yellow banner on every page; simulator results carry a
   "model, not a backtest" note.
4. **Signal with more than colour.** P&L is green/red *and* signed (+/−); the skip reason is written out.
5. **No surprises from forms.** The settings form shows the allowed range next to each input and the default value,
   and says plainly that the bot uses the change on its next start.

## Information architecture

```
Condor Desk
├── Dashboard   /            status · KPIs · equity curve · recent trades
├── Journal     /journal     filter bar · table · CSV download
├── Planner     /planner     inputs │ result: legs table, risk box, payoff chart
├── Simulator   /simulator   inputs │ result: KPIs, equity curve, P&L histogram
└── Settings    /settings    grouped form (Entry · Strikes · Risk · Exits) · save · reset
```

## Wireframes

### Dashboard
```
┌──────────────────────────────────────────────────────────────────────┐
│ ◆ Condor Desk   Dashboard  Journal  Planner  Simulator  Settings      │
├──────────────────────────────────────────────────────────────────────┤
│ ▲ DEMO MODE — simulated trades, not real results                     │
├──────────────┬──────────────┬──────────────┬─────────────────────────┤
│ Equity       │ Total P&L    │ Win rate     │ Max drawdown            │
│ $101,842     │ +$1,842      │ 71% (needs   │ −$2,310                 │
│              │              │ 66.7%)       │                         │
├──────────────┴──────────────┴──────────────┴─────────────────────────┤
│ Today: Market open · In entry window · Holding 9 × 590/595P 612/617C  │
├──────────────────────────────────────────────────────────────────────┤
│ Equity curve (SVG line chart)                                        │
├──────────────────────────────────────────────────────────────────────┤
│ Recent trades table (last 8)                          View journal → │
└──────────────────────────────────────────────────────────────────────┘
```

### Planner
```
┌─────────────── inputs ───────────────┐┌──────────── result ────────────────┐
│ SPY price        [600.00]            ││ ✔ Bot would trade  / ✖ Skip: reason │
│ Prev close       [598.50]            ││ Legs: buy 590P · sell 595P ·        │
│ Implied vol %    [15]                ││       sell 606C · buy 611C          │
│ Minutes to close [330]               ││ Credit $0.42 · Max loss $458/ct     │
│ Equity $         [100000]            ││ Contracts 10 · Risk $4,580 (4.6%)   │
│ (strategy numbers come from Settings)││ Breakevens 594.58 / 606.42          │
│ [Plan trade]                         ││ Payoff chart (SVG)                  │
└──────────────────────────────────────┘└─────────────────────────────────────┘
```

### Simulator
Same two-column layout as the planner: inputs on the left (days, seed, IV, realized/implied ratio, starting
equity); KPIs, equity curve and P&L histogram on the right.

## Visual design

- **Palette:** neutral slate background, one accent (teal) for links and primary buttons, green `#15803d` / red
  `#b91c1c` for P&L, amber banner for demo mode. Dark mode via `prefers-color-scheme` with the same CSS variables.
- **Type:** system font stack; tabular numbers (`font-variant-numeric: tabular-nums`) so columns of prices line up.
- **Layout:** CSS grid of cards; two-column forms collapse to one column under 760 px.
- **Charts:** hand-built SVG, 1.5 px lines, light grid, zero line emphasised on P&L charts, labels in the axis
  gutter.

## Key UX decisions

| Decision | Reason |
|---|---|
| Planner reads strategy numbers from Settings instead of repeating them as inputs | One source of truth; the planner shows what the *bot* would do. The inputs are only market conditions. |
| Planner still shows the plan when the bot would skip | Learners want to see *why*; the skip reason sits above the plan instead of replacing it. |
| Simulator defaults to 250 days and a fixed seed | Fast enough to feel interactive and repeatable; changing the seed shows luck vs. rules. |
| Settings grouped by the order the bot uses them | Mirrors the rules table in `STRATEGY.md`, which the owner already knows. |
| Reset requires its own POST with CSRF | Destructive action should not be a GET link. |
