"""Turn journal rows into the stats the dashboard and simulator show.

Pure functions only: no Flask, no network, no file I/O. The caller reads the CSV (``data_source``) and passes rows
in, so this module is trivially testable.

SCAFFOLD: signatures and contracts.

Be forgiving about input
------------------------
The journal is written by the bot under time pressure. Expect blank P&L cells, malformed numbers, missing columns
and unknown actions; a bad row is skipped, never an exception. Everything here returns a plain dict of numbers so
templates stay dumb.
"""

from __future__ import annotations


def summary(rows: list[dict]) -> dict:
    """Headline stats for the dashboard.

    Returns at least: ``closed``, ``wins``, ``losses``, ``win_rate``, ``total_pnl``, ``avg_win``, ``avg_loss``,
    ``best``, ``worst``, ``profit_factor``, ``max_drawdown``, ``skipped_days``, ``equity_curve``.

    Definitions to keep honest:
      * a *closed* trade is a row with action ``close`` and a parseable ``pnl``;
      * ``win_rate`` divides by closed trades, not by all rows;
      * ``max_drawdown`` is the largest peak-to-trough fall of the equity curve, reported as a negative number.

    TODO: implement.
    """
    raise NotImplementedError


def filter_rows(rows: list[dict], action: str | None = None, start: str | None = None, end: str | None = None):
    """Filter by action and an inclusive date range.

    Returns ``(rows, warnings)``: an unparseable date is ignored with a warning the page can show, never an error.

    TODO: implement.
    """
    raise NotImplementedError


def csv_safe(value: str) -> str:
    """Neutralise spreadsheet formula injection.

    Prefix any *non-numeric* cell that starts with ``=``, ``+``, ``-``, ``@``, a tab or a carriage return with an
    apostrophe, and leave plain numbers alone. Empty cells must stay empty (``"" in "=+-@"`` is True, a classic
    bug this function exists to avoid).

    TODO: implement.
    """
    raise NotImplementedError
