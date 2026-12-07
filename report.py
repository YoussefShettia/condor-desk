"""Print the bot's track record from journal/trades.csv and compare it with simply holding SPY.

Condor Desk supersedes this for daily use (dashboard + analytics), but the CLI stays because it is the quickest
check when SSH'd into the server.

It shares its statistics with ``webapp.analytics.summary`` so there is one definition of win rate and drawdown in
the project. The buy-and-hold comparison uses the SPY prices already in the journal (first and last rows), so it
needs no network access.

    python report.py [path/to/trades.csv] [starting equity]
"""

from __future__ import annotations

import os
import sys
from collections import defaultdict

from webapp.analytics import row_date, summary, to_float
from webapp.data_source import read_journal

DEFAULT_JOURNAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "journal", "trades.csv")


def build_report(rows: list[dict], start_equity: float = 100_000.0) -> str:
    """The report as text. Separate from ``main`` so it can be tested without a terminal."""
    s = summary(rows, start_equity=start_equity)
    if not rows:
        return "No journal rows yet."
    by_day: dict = defaultdict(float)
    for row in rows:
        if str(row.get("action")).lower() == "close":
            pnl = to_float(row.get("pnl"))
            day = row_date(row)
            if pnl is not None and day is not None:
                by_day[day] += pnl
    spy = [(row_date(r), to_float(r.get("spy"))) for r in rows]
    spy = [(d, p) for d, p in spy if d is not None and p is not None]
    spy.sort(key=lambda item: item[0])

    lines = [
        f"Closed trades : {s['closed']}  ({s['wins']} won, {s['losses']} lost, {s['skipped_days']} days skipped)",
        f"Win rate      : {s['win_rate'] * 100:.1f}%  (realized break-even {s['realized_breakeven'] * 100:.1f}%)",
        f"Total P&L     : ${s['total_pnl']:+,.2f}  ({s['total_pnl'] / start_equity * 100:+.2f}% of ${start_equity:,.0f})",
        f"Max drawdown  : ${s['max_drawdown']:,.2f}",
    ]
    if by_day:
        best = max(by_day.items(), key=lambda kv: kv[1])
        worst = min(by_day.items(), key=lambda kv: kv[1])
        lines.append(f"Best day      : {best[0]}  ${best[1]:+,.2f}")
        lines.append(f"Worst day     : {worst[0]}  ${worst[1]:+,.2f}")
    if len(spy) >= 2 and spy[0][1] > 0:
        hold = (spy[-1][1] / spy[0][1] - 1) * 100
        lines.append(f"Holding SPY   : {hold:+.2f}% from {spy[0][0]} to {spy[-1][0]} (price only, no dividends)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    path = argv[0] if argv else DEFAULT_JOURNAL
    start = float(argv[1]) if len(argv) > 1 else 100_000.0
    print(build_report(read_journal(path), start))


if __name__ == "__main__":
    main()
