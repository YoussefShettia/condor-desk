"""Simulate the bot's rules over many days and summarise what the rules would have done.

Every result this module returns is **model output, not a backtest**: free data has no historical intraday option
prices, so the day paths and prices are generated. The UI must label it that way (CLAUDE.md rule 6).

Pure functions only: no Flask, no network, no files.

The step size is deliberately in the contract because it changes the answer:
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

import random
from math import exp, sqrt

from . import planner, pricing

MAX_DAYS = 1000
SESSION_MINUTES = planner.SESSION_MINUTES
TRADING_DAYS = 252
# Overnight gaps are drawn with this share of a full day's volatility, so the move gate trips on some days.
GAP_VOL_SHARE = 0.6
# How widely each day's realized volatility scatters around its centre (lognormal sigma).
REALIZED_VOL_SPREAD = 0.25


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

    Fills: entry at one ladder step below the mid credit (never below the worst credit the bot sized from);
    every exit pays one ladder step of slippage on top of the model value. Prices use the implied volatility;
    the path uses the day's realized volatility, which is how a seller's edge or loss enters the model.
    """
    days = max(1, min(int(days), MAX_DAYS))
    step_minutes = max(1, int(step_minutes))
    rng = random.Random(seed)
    s = settings
    width = float(s["WING_WIDTH"])
    entry_from = s["ENTRY_START_MINUTES"]
    entry_to = s["ENTRY_END_MINUTES"]
    exit_at = SESSION_MINUTES - s["EXIT_MINUTES_BEFORE_CLOSE"]

    equity = float(start_equity)
    curve = [equity]
    log: list[dict] = []
    trade_pnls: list[float] = []
    trades = skips = no_entry = 0
    prev_close = 600.0

    for day in range(days):
        rv = max(0.01, vol * realized_ratio * rng.lognormvariate(0.0, REALIZED_VOL_SPREAD))
        gap_sd = vol * sqrt(1 / TRADING_DAYS) * GAP_VOL_SHARE
        spot = prev_close * exp(rng.gauss(0.0, gap_sd))
        step_sd = rv * sqrt(step_minutes / (SESSION_MINUTES * TRADING_DAYS))

        def walk(current: float) -> float:
            return current * exp(rng.gauss(-0.5 * step_sd * step_sd, step_sd))

        minute = 0
        while minute < entry_from:
            spot = walk(spot)
            minute += step_minutes

        record = {"day": day, "action": "no_entry", "reason": "", "pnl": None, "contracts": 0,
                  "strikes": "", "credit": None, "exit_cost": None, "spy_entry": None, "spy_exit": None,
                  "equity_before": equity}
        move_pct = (spot / prev_close - 1) * 100
        position = None
        if abs(move_pct) > s["MAX_MOVE_PCT"]:
            record.update(action="skip", reason=f"SPY has moved {move_pct:+.2f}%", spy_entry=spot)
        else:
            while minute <= entry_to:
                plan = planner.plan_condor(spot, prev_close, vol, SESSION_MINUTES - minute, equity, s)
                if abs(plan.move_pct) > s["MAX_MOVE_PCT"]:
                    # the gate is re-checked on every attempt, not only at the first minute of the window
                    record.update(action="skip", reason=f"SPY has moved {plan.move_pct:+.2f}%", spy_entry=spot)
                    break
                if not plan.legs:
                    record.update(action="skip", reason=plan.skip_reason or "no plan", spy_entry=spot)
                    break
                if plan.credit >= s["MIN_CREDIT"]:
                    if plan.contracts == 0:
                        record.update(action="skip", reason="account too small for one contract", spy_entry=spot)
                    else:
                        fill = max(plan.credit - planner.LADDER_STEP, plan.worst_credit)
                        position = (plan, fill, minute, spot)
                    break
                spot = walk(spot)
                minute += step_minutes
            else:
                record.update(reason="credit never reached the minimum in the entry window")

        if position is not None:
            plan, fill, opened, entry_spot = position
            legs = plan.legs
            take = s["TAKE_PROFIT"] * fill
            stop = s["STOP_LOSS"] * fill
            reason = "end of day"
            cost = fill
            while True:
                spot = walk(spot)
                minute += step_minutes
                left = max(0, SESSION_MINUTES - minute)
                value = sum((1 if l.action == "sell" else -1) * pricing.price(l.kind, spot, l.strike, vol, left)
                            for l in legs)
                cost = min(width, max(0.0, value) + planner.LADDER_STEP)
                if cost <= take:
                    reason = "take profit"
                    break
                if cost >= stop:
                    reason = "stop loss"
                    break
                if minute >= exit_at:
                    break
            pnl = (fill - cost) * 100 * plan.contracts
            equity += pnl
            trades += 1
            trade_pnls.append(pnl)
            strikes = (f"{legs[0].strike:g}/{legs[1].strike:g}P {legs[2].strike:g}/{legs[3].strike:g}C")
            record.update(action="trade", reason=reason, pnl=pnl, contracts=plan.contracts, strikes=strikes,
                          credit=fill, exit_cost=cost, spy_entry=entry_spot, spy_exit=spot,
                          minute_open=opened, minute_close=minute,
                          max_risk=plan.contracts * (width - plan.worst_credit) * 100)
        elif record["action"] == "skip":
            skips += 1
        else:
            no_entry += 1

        # finish the day so tomorrow's previous close is the real close
        while minute < SESSION_MINUTES:
            spot = walk(spot)
            minute += step_minutes
        prev_close = spot
        curve.append(equity)
        log.append(record)

    wins = [p for p in trade_pnls if p > 0]
    losses = [p for p in trade_pnls if p <= 0]
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 0.0
    realized_be = abs(avg_loss) / (avg_win + abs(avg_loss)) if (avg_win + abs(avg_loss)) > 0 else 0.0

    peak = curve[0]
    max_dd = 0.0
    max_dd_pct = 0.0
    for value in curve:
        peak = max(peak, value)
        max_dd = min(max_dd, value - peak)
        if peak > 0:
            max_dd_pct = min(max_dd_pct, (value - peak) / peak * 100)

    total = equity - start_equity
    return {
        "days": days,
        "trades": trades,
        "skips": skips,
        "no_entry": no_entry,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": len(wins) / trades if trades else 0.0,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "breakeven_win_rate": planner.breakeven_win_rate(s["TAKE_PROFIT"], s["STOP_LOSS"]),
        "realized_breakeven": realized_be,
        "total_pnl": total,
        "return_pct": total / start_equity * 100 if start_equity else 0.0,
        "final_equity": equity,
        "max_drawdown": max_dd,
        "max_drawdown_pct": max_dd_pct,
        "equity_curve": curve,
        "trade_pnls": trade_pnls,
        "pnl_histogram": histogram_bins(trade_pnls),
        "worst_days": sorted((r for r in log if r["action"] == "trade"), key=lambda r: r["pnl"])[:5],
        "log": log,
        "exit_reasons": {k: sum(1 for r in log if r["action"] == "trade" and r["reason"] == k)
                         for k in ("take profit", "stop loss", "end of day")},
    }


def histogram_bins(values: list[float], bins: int = 21) -> dict:
    """Equal-width bins over ``values``: ``{"edges": [...], "counts": [...]}``."""
    if not values:
        return {"edges": [], "counts": []}
    lo, hi = min(values), max(values)
    if hi == lo:
        hi = lo + 1.0
    width = (hi - lo) / bins
    counts = [0] * bins
    for v in values:
        idx = min(bins - 1, int((v - lo) / width))
        counts[idx] += 1
    return {"edges": [lo + i * width for i in range(bins + 1)], "counts": counts}
