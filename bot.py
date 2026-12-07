"""The 0DTE SPY iron condor bot. The only component in this repository allowed to send orders.

SCAFFOLD: this file is deliberately not written out here. Per CLAUDE.md rule 2 the trading logic is pre-existing,
reviewed code and is treated as production; recreating it inside a UI project would be a second, untested order
path. The functions the rest of the repository refers to are listed below with their contracts, so the planner
can reproduce them and the tests can compare against them.

    make_clients()              -> (trading client, data client), refusing anything but ALPACA_PAPER=true
    enter(clients, equity, now)  -> open the day's condor, or journal why it skipped
    manage(clients, position)    -> apply take-profit, stop-loss, end-of-day exit
    journal(**row)               -> append one row to journal/trades.csv
    describe(position)           -> "9 x 590/595P 612/617C" (puts before calls, sorted by strike)
    log_settings()               -> log which strategy overrides are active (added by this project)
    main()                       -> one run: enter, manage, close

JOURNAL_FIELDS = ("time", "action", "reason", "contracts", "strikes", "price", "spy", "pnl", "deltas", "iv",
                  "order_ids")
"""

from __future__ import annotations

JOURNAL_FIELDS = (
    "time",
    "action",
    "reason",
    "contracts",
    "strikes",
    "price",
    "spy",
    "pnl",
    "deltas",
    "iv",
    "order_ids",
)

def make_clients():
    """Return (trading, data) Alpaca clients. Refuse to run against a non-paper account."""
    raise NotImplementedError("trading bot implementation not included in this scaffold")


def enter(clients, equity, now):
    """Open the day's iron condor, or journal the reason for skipping."""
    raise NotImplementedError


def manage(clients, position):
    """Apply take-profit, stop-loss and end-of-day exit to an open position."""
    raise NotImplementedError


def close(clients, position, reason):
    """Close every leg and journal the realised P&L."""
    raise NotImplementedError


def journal(**row):
    """Append one row to journal/trades.csv using JOURNAL_FIELDS."""
    raise NotImplementedError


def describe(position):
    """Human-readable summary of a position, e.g. '9 x 590/595P 612/617C'."""
    raise NotImplementedError


def log_settings():
    """Log the strategy overrides in force. Logging only: no trading logic."""
    raise NotImplementedError


def main():
    """One run: enter, manage, close."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
