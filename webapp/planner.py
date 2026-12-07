"""Plan a condor for hypothetical market conditions, exactly as the bot would.

This module is the one place that must agree with ``bot.enter()``: the move gate, the strike selection, the credit
ladder, and the sizing formula. If the bot changes, this changes with it, and the test that compares them changes
too (``tests/test_planner.py::test_fr7_*``).

Pure functions only: no Flask, no network, no files.

SCAFFOLD: signatures, contracts and the sizing formula to reproduce.

Bot rules being reproduced (see ``config.py`` and ``STRATEGY.md``)
---------------------------------------------------------------
1. Skip if SPY has moved more than ``MAX_MOVE_PCT`` from yesterday's close.
2. Short put / short call at the strikes whose delta is closest to ``SHORT_DELTA``.
3. Long protection ``WING_WIDTH`` dollars further out on each side.
4. Try the mid credit, then two less favourable prices (the bot's three-step ladder).
5. Size from the *worst* credit it would accept:
   ``contracts = floor(equity * RISK_PCT/100 / ((width - worst_credit) * 100))``, capped at ``MAX_CONTRACTS``.
6. Skip if the credit is below ``MIN_CREDIT`` or if even one contract does not fit the risk budget.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Leg:
    """One option leg: buy or sell, call or put, strike, delta and price."""

    action: str      # "buy" | "sell"
    kind: str        # "C" | "P"
    strike: float
    delta: float
    price: float


@dataclass
class Plan:
    """Everything the planner page renders for one set of market conditions."""

    would_trade: bool
    skip_reason: str | None = None
    legs: list[Leg] = field(default_factory=list)
    credit: float = 0.0            # per share
    width: float = 0.0             # dollars between a short strike and its long protection
    max_loss_per_contract: float = 0.0
    contracts: int = 0
    risk_dollars: float = 0.0
    breakevens: tuple[float, float] = (0.0, 0.0)
    prob_inside: float = 0.0       # probability SPY finishes between the short strikes
    breakeven_win_rate: float = 0.0


def size(equity: float, risk_pct: float, worst_credit: float, width: float, max_contracts: int) -> int:
    """Contracts such that the worst case loses at most ``risk_pct`` of equity.

    ``floor(equity * risk_pct/100 / ((width - worst_credit) * 100))``, capped, and 0 when the budget doesn't
    cover even one contract.

    Hand-checked case for the tests: ``size(102_000, 5, 0.40, 5, 50) == 10``.
    Sizing from the best credit instead of the worst would give 11 — that is the mutation the tests pin.

    TODO: implement.
    """
    raise NotImplementedError


def breakeven_win_rate(take_profit: float, stop_loss: float) -> float:
    """Win rate needed just to break even: ``(SL - 1) / ((1 - TP) + (SL - 1))``.

    Defaults (TP 0.5, SL 2.0) give 0.667. This is the *on-paper* figure: it assumes every exit happens exactly at
    the take-profit or the stop, so the app also shows a realized rate computed from actual trades.

    TODO: implement.
    """
    raise NotImplementedError


def plan_condor(
    spot: float,
    prev_close: float,
    vol: float,
    minutes: float,
    equity: float,
    settings: dict,
) -> Plan:
    """Build the condor the bot would open, or explain why it would sit out.

    Returns a ``Plan`` in both cases: the page shows the plan *and* the skip reason, because seeing why a trade is
    refused is the point for a learner.

    TODO: implement the six rules in the module docstring, in order.
    """
    raise NotImplementedError
