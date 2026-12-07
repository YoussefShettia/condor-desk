"""Turn journal rows into the stats the dashboard and simulator show.

Pure functions only: no Flask, no network, no file I/O. The caller reads the CSV (``data_source``) and passes rows
in, so this module is trivially testable.

Be forgiving about input
------------------------
The journal is written by the bot under time pressure. Expect blank P&L cells, malformed numbers, missing columns
and unknown actions; a bad row is skipped, never an exception. Everything here returns a plain dict of numbers so
templates stay dumb.
"""

from __future__ import annotations

from datetime import date

ACTIONS = ("open", "close", "skip")
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def to_float(value) -> float | None:
    """Parse a journal cell as a number; blank, malformed or non-finite cells give None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(str(value).strip().replace(",", ""))
    except (TypeError, ValueError):
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return number


def row_date(row: dict) -> date | None:
    """The calendar date of a journal row (first 10 characters of ``time``), or None."""
    text = str(row.get("time") or "")[:10]
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def summary(rows: list[dict], start_equity: float = 100_000.0) -> dict:
    """Headline stats for the dashboard.

    Returns at least: ``closed``, ``wins``, ``losses``, ``win_rate``, ``total_pnl``, ``avg_win``, ``avg_loss``,
    ``best``, ``worst``, ``profit_factor``, ``max_drawdown``, ``skipped_days``, ``equity_curve``.

    Definitions to keep honest:
      * a *closed* trade is a row with action ``close`` and a parseable ``pnl``;
      * ``win_rate`` divides by closed trades, not by all rows;
      * ``max_drawdown`` is the largest peak-to-trough fall of the equity curve, reported as a negative number.

    """
    closed = []
    skipped = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        action = str(row.get("action") or "").strip().lower()
        if action == "skip":
            skipped += 1
        elif action == "close":
            pnl = to_float(row.get("pnl"))
            if pnl is not None:
                closed.append((str(row.get("time") or ""), pnl))
    closed.sort(key=lambda item: item[0])
    pnls = [p for _t, p in closed]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    gross_win = sum(wins)
    gross_loss = -sum(losses)

    curve = [float(start_equity)]
    for p in pnls:
        curve.append(curve[-1] + p)
    peak = curve[0]
    max_dd = 0.0
    for value in curve:
        peak = max(peak, value)
        max_dd = min(max_dd, value - peak)

    avg_win = gross_win / len(wins) if wins else 0.0
    avg_loss = -gross_loss / len(losses) if losses else 0.0
    denom = avg_win + abs(avg_loss)
    return {
        "closed": len(pnls),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": len(wins) / len(pnls) if pnls else 0.0,
        "total_pnl": sum(pnls),
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "best": max(pnls) if pnls else 0.0,
        "worst": min(pnls) if pnls else 0.0,
        "profit_factor": (gross_win / gross_loss) if gross_loss > 0 else None,
        "max_drawdown": max_dd,
        "skipped_days": skipped,
        "equity_curve": curve,
        "realized_breakeven": abs(avg_loss) / denom if denom > 0 else 0.0,
    }


def filter_rows(rows: list[dict], action: str | None = None, start: str | None = None, end: str | None = None):
    """Filter by action and an inclusive date range.

    Returns ``(rows, warnings)``: an unparseable date is ignored with a warning the page can show, never an error.

    """
    warnings: list[str] = []

    def parse(label: str, text: str | None) -> date | None:
        if not text:
            return None
        try:
            return date.fromisoformat(str(text).strip())
        except ValueError:
            warnings.append(f"Ignored the {label} date {str(text)[:20]!r}: use YYYY-MM-DD.")
            return None

    start_d = parse("start", start)
    end_d = parse("end", end)
    if action and action not in ACTIONS:
        warnings.append(f"Ignored the action filter {str(action)[:20]!r}.")
        action = None
    out = []
    for row in rows:
        if action and str(row.get("action") or "").lower() != action:
            continue
        if start_d or end_d:
            d = row_date(row)
            if d is None:
                continue
            if start_d and d < start_d:
                continue
            if end_d and d > end_d:
                continue
        out.append(row)
    return out, warnings


def csv_safe(value: str) -> str:
    """Neutralise spreadsheet formula injection.

    Prefix any *non-numeric* cell that starts with ``=``, ``+``, ``-``, ``@``, a tab or a carriage return with an
    apostrophe, and leave plain numbers alone. Empty cells must stay empty (``"" in "=+-@"`` is True, a classic
    bug this function exists to avoid).

    """
    if value is None:
        return ""
    text = str(value)
    if text == "":
        return ""
    if to_float(text) is not None and text.strip() == text and "," not in text:
        return text
    if text[0] in FORMULA_PREFIXES:
        return "'" + text
    return text
