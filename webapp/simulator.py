"""Simulate the bot's rules over many days and summarise what the rules would have done.

Every result this module returns is **model output, not a backtest**: free data has no historical intraday option
prices, so the day paths and prices are generated. The UI must label it that way (CLAUDE.md rule 6).

Pure functions only: no Flask, no network, no files.

SCAFFOLD: signature and contract. The step size is deliberately in the contract because it changes the answer:
the real bot checks every ``CHECK_SECONDS``, so a coarse step lets prices jump past the stop and overstates losses.

Daily loop
----------
1. Draw a realized volatility around the implied one (the ``realized_ratio`` input).
2. Walk SPY in ``step_minutes`` steps with a seeded ``random.Random``.
3. Apply the entry window, the move gate, the minimum credit and the sizing formula.
4. Manage the open position every step: take-profit, stop-loss, and an end-of-day exit.
5. Record the day as a trade, a skip, or no-entry.

Accounting identities the tests assert
--------------------------------------
* Every day is exactly one of trade / skip / no-entry.
* Final equity == starting equity + sum of trade P&L.
* No trade loses more than ``RISK_PCT`` of the equity it was sized from.
* The same seed produces the same result, bit for bit.
"""

from __future__ import annotations


def simulate(
    days: int,
    seed: int,
    vol: float,
    realized_ratio: float,
    start_equity: float,
    settings: dict,
    step_minutes: int = 1,
) -> dict:
    """Run ``days`` simulated sessions and return the summary the page renders.

    Returns a dict with at least: ``trades``, ``skips``, ``no_entry``, ``win_rate``, ``realized_breakeven``,
    ``total_pnl``, ``return_pct``, ``max_drawdown``, ``equity_curve`` (list of floats), ``pnl_histogram``
    (bins + counts) and ``worst_days``.

    ``days`` is capped at 1000 (resource exhaustion, NFR-2 adjacent; ``test_app.py::test_simulator_caps_days``).

    TODO: implement.
    """
    raise NotImplementedError
