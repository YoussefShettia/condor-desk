"""Plan a condor for hypothetical market conditions, exactly as the bot would.

This module is the one place that must agree with ``bot.enter()``: the move gate, the strike selection, the credit
ladder, and the sizing formula. If the bot changes, this changes with it, and the test that compares them changes
too (``tests/test_planner.py::test_fr7_*``).

Pure functions only: no Flask, no network, no files.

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
from math import floor

from . import pricing

# The bot's three-step credit ladder: the mid credit, then two prices this much less favourable each.
# bot.py is not in this repository (see its docstring), so this step could not be checked against it line by line;
# it is a named constant so a single edit brings it in line once it is.
LADDER_STEP = 0.02
LADDER_STEPS = 3
SESSION_MINUTES = 390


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
    warnings: list[str] = field(default_factory=list)
    worst_credit: float = 0.0
    risk_pct: float = 0.0
    move_pct: float = 0.0
    payoff: list[tuple[float, float]] = field(default_factory=list)


def size(equity: float, risk_pct: float, worst_credit: float, width: float, max_contracts: int) -> int:
    """Contracts such that the worst case loses at most ``risk_pct`` of equity.

    ``floor(equity * risk_pct/100 / ((width - worst_credit) * 100))``, capped, and 0 when the budget doesn't
    cover even one contract.

    Hand-checked case for the tests: ``size(102_000, 5, 0.30, 5, 50) == 10`` (5,100 / 470 = 10.85).
    Sizing from a better credit of 0.40 instead would give 11 (5,100 / 460 = 11.09): that is the mutation the
    tests pin. (An earlier version of this docstring wrongly said ``size(102_000, 5, 0.40, 5, 50) == 10``.)

    """
    per_contract = (width - worst_credit) * 100
    if per_contract <= 0 or equity <= 0:
        return 0
    contracts = floor(equity * risk_pct / 100 / per_contract + 1e-9)
    return max(0, min(int(contracts), int(max_contracts)))


def breakeven_win_rate(take_profit: float, stop_loss: float) -> float:
    """Win rate needed just to break even: ``(SL - 1) / ((1 - TP) + (SL - 1))``.

    Defaults (TP 0.5, SL 2.0) give 0.667. This is the *on-paper* figure: it assumes every exit happens exactly at
    the take-profit or the stop, so the app also shows a realized rate computed from actual trades.

    """
    win = 1 - take_profit
    loss = stop_loss - 1
    if win + loss <= 0:
        return 0.0
    return loss / (win + loss)


def ladder(mid_credit: float, min_credit: float) -> list[float]:
    """The credits the bot would try in order: the mid, then less favourable, never below ``min_credit``."""
    steps = [round(mid_credit - i * LADDER_STEP, 4) for i in range(LADDER_STEPS)]
    return [max(c, min_credit) for c in steps]


def payoff_at_expiry(legs: list[Leg], credit: float, spy: float) -> float:
    """P&L of one contract at expiry if SPY finishes at ``spy`` (dollars, 100 shares)."""
    value = 0.0
    for leg in legs:
        intrinsic = max(0.0, spy - leg.strike) if leg.kind == "C" else max(0.0, leg.strike - spy)
        value += intrinsic if leg.action == "buy" else -intrinsic
    return (credit + value) * 100


def in_entry_window(minutes_to_close: float, settings: dict) -> bool:
    after_open = SESSION_MINUTES - minutes_to_close
    return settings["ENTRY_START_MINUTES"] <= after_open <= settings["ENTRY_END_MINUTES"]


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

    Rule 0 (entry window) is reported but does not hide the plan: a learner can still see what the bot *would*
    build at that time of day.
    """
    s = settings
    reasons: list[str] = []

    move_pct = (spot / prev_close - 1) * 100 if prev_close > 0 else 0.0
    if not in_entry_window(minutes, s):
        reasons.append(
            f"Outside the entry window ({s['ENTRY_START_MINUTES']}–{s['ENTRY_END_MINUTES']} minutes after the open)."
        )
    if abs(move_pct) > s["MAX_MOVE_PCT"]:
        reasons.append(f"SPY has moved {move_pct:+.2f}% from yesterday's close (limit {s['MAX_MOVE_PCT']}%).")

    width = float(s["WING_WIDTH"])
    short_put = pricing.strike_for_delta("P", spot, s["SHORT_DELTA"], vol, minutes)
    short_call = pricing.strike_for_delta("C", spot, s["SHORT_DELTA"], vol, minutes)
    long_put = short_put - width
    long_call = short_call + width
    if long_put < 1:
        reasons.append(f"SPY at ${spot:,.2f} is too low for ${width:g} wings: the long put would be below $1.")
        return Plan(would_trade=False, skip_reason=" ".join(reasons), width=width, move_pct=move_pct,
                    breakeven_win_rate=breakeven_win_rate(s["TAKE_PROFIT"], s["STOP_LOSS"]))

    def leg(action: str, kind: str, strike: float) -> Leg:
        return Leg(action, kind, strike,
                   pricing.delta(kind, spot, strike, vol, minutes),
                   pricing.price(kind, spot, strike, vol, minutes))

    legs = [leg("buy", "P", long_put), leg("sell", "P", short_put),
            leg("sell", "C", short_call), leg("buy", "C", long_call)]
    credit = sum(l.price for l in legs if l.action == "sell") - sum(l.price for l in legs if l.action == "buy")

    tries = ladder(credit, s["MIN_CREDIT"])
    worst = tries[-1]
    contracts = 0
    if credit < s["MIN_CREDIT"]:
        reasons.append(f"Credit ${credit:.2f} is below the ${s['MIN_CREDIT']:.2f} minimum.")
    else:
        contracts = size(equity, s["RISK_PCT"], worst, width, s["MAX_CONTRACTS"])
        if contracts == 0:
            reasons.append(
                f"Account too small: one contract risks ${(width - worst) * 100:,.0f}, more than "
                f"{s['RISK_PCT']}% of ${equity:,.0f}."
            )

    max_loss = (width - credit) * 100
    risk = contracts * (width - worst) * 100
    lo, hi = long_put - 2 * width, long_call + 2 * width
    points = 80
    payoff = [(lo + (hi - lo) * i / points, 0.0) for i in range(points + 1)]
    payoff = [(x, payoff_at_expiry(legs, credit, x)) for x, _ in payoff]

    warnings = []
    if s["STOP_LOSS"] * credit >= width:
        warnings.append(
            f"The stop-loss level (${s['STOP_LOSS'] * credit:.2f}) is at or above the ${width:g} wing width, so it can "
            "never trigger: the trade would be held to the end-of-day exit."
        )

    return Plan(
        would_trade=not reasons,
        warnings=warnings,
        skip_reason=" ".join(reasons) or None,
        legs=legs,
        credit=credit,
        width=width,
        max_loss_per_contract=max_loss,
        contracts=contracts,
        risk_dollars=risk,
        breakevens=(short_put - credit, short_call + credit),
        prob_inside=max(0.0, pricing.prob_above(spot, short_put, vol, minutes)
                        - pricing.prob_above(spot, short_call, vol, minutes)),
        breakeven_win_rate=breakeven_win_rate(s["TAKE_PROFIT"], s["STOP_LOSS"]),
        worst_credit=worst,
        risk_pct=(risk / equity * 100) if equity > 0 else 0.0,
        move_pct=move_pct,
        payoff=payoff,
    )
